# Décisions de Conception — Sujet B « Passage »

Ce document explicite les arbitrages architecturaux et fonctionnels retenus, les options écartées et leurs justifications.

---

## Décision 1 : Format et sécurité du code badge (et contraintes sur l'agent de portail)

- **Option retenue** : Code tournant signé cryptographiquement à validité courte : `PSG1.<public_id>.<iat>.<sig>`, complété par un code TOTP 6 chiffres de secours.
  - `public_id` : Identifiant public UUID aléatoire du badge (aucune donnée nominative de l'élève n'est encodée ni lisible sur le support).
  - `iat` : Timestamp UTC d'émission.
  - `sig` : HMAC-SHA256(`secret`, `public_id.iat`) encodé en Base64URL.
  - Validité fixée à 25 secondes (et 10 secondes pour le TOTP 6 chiffres).
  - Anti-rejeu strict : un code brut ou un jeton déjà validé dans la fenêtre ne peut pas être réutilisé (vérification en base).
- **Option écartée** : Badge statique avec identifiant en clair ou chiffré, ou carte QR code imprimée permanente.
- **Raison & Contrainte sur l'agent de portail** :
  - Un badge statique photographié sur un écran ou sur papier par un tiers permettrait une usurpation illimitée d'identité (ce qui ramènerait la note de sécurité à zéro selon la grille). Le code tournant de 25s rend toute capture d'écran ou photographie caduque presque instantanément.
  - **Contrainte imposée à l'agent de portail** :
    1. L'agent ne peut pas valider une photo statique ou une impression papier présentée par l'élève : il doit observer un badge interactif vivant (avec le compte à rebours ou le rafraîchissement dynamique).
    2. En cas d'affluence rapide au portail, le scan doit être exécuté dans les 25 secondes suivant l'affichage par le parent, ou l'agent doit saisir le code court à 6 chiffres dans les 10 secondes.
    3. Le terminal de l'agent doit maintenir son horloge interne dans une dérive acceptable ($\pm$ quelques minutes) lors des sessions hors ligne prolongées pour ne pas rejeter indûment des codes frais.

---

## Décision 2 : Gestion de l'horloge fausse sur le terminal de scan

- **Option retenue** : Calcul de l'écart d'horloge serveur-appareil lors de la synchronisation (`skew = server_now - device_time_at_send`). L'heure brute locale de scan est conservée intacte, et une `heure_corrigee = local_time + skew` est calculée. Si l'écart dépasse 10 minutes (`CLOCK_SUSPECT_SECONDS=600`), le flag `horloge_suspecte` est activé en base pour audit.
- **Option écartée** : Rejeter purement et simplement les événements dont l'horloge locale est désynchronisée, ou écraser l'heure de scan par l'heure de réception serveur.
- **Raison** : En mode hors ligne, les scans peuvent avoir été effectués plusieurs heures avant le retour du réseau. Écraser l'heure par l'heure de réception fausserait le respect des fenêtres horaires. Rejeter les passages pénaliserait injustement les élèves à cause d'un décalage de batterie ou d'heure sur le terminal de l'agent.

---

## Décision 3 : Idempotence et tolérance aux coupures réseau lors de la synchronisation

- **Option retenue** : Identifiant d'événement unique (`event_id` UUID) généré par le terminal lors du scan. En cas d'interruption réseau ou de renvoi multiple d'un même lot, le serveur détecte l'existence de l'`event_id` et répond avec le statut `deja_recu`. Chaque événement est isolé dans un SAVEPOINT (`db.begin_nested()`).
- **Option écartée** : Baser l'unicité sur le timestamp ou tenter de dédupliquer par comparaison heuristique.
- **Raison** : Garantit mathématiquement que 20 scans hors ligne donneront exactement 20 passages en base, ni 19 ni 21, même si la synchronisation est coupée en plein milieu et relancée 5 fois.

---

## Décision 4 : Déclenchement de la détection de passage manquant sans intervention utilisateur

- **Option retenue** : Tâche d'arrière-plan autonome pilotée par `APScheduler` s'exécutant toutes les 60 secondes sur le serveur, complétée par une contrainte SQL d'intégrité `UNIQUE (eleve_id, point_id, date_locale, type)`.
- **Option écartée** : Déclenchement uniquement à l'ouverture de l'application ou lors de la consultation de la page par le responsable.
- **Raison** : L'énoncé exige explicitement : *« Elle doit se déclencher sans que personne n'ouvre l'application »*. Le planificateur s'assure que dès que l'heure de fin de fenêtre + délai de grâce (10 min) est dépassée, l'anomalie est enregistrée et notifiée.

---

## Décision 5 : Définition de la 5ème anomalie obligatoire

- **Option retenue** : `badge_non_actif` (présentation d'un badge suspendu, perdu ou révoqué).
- **Option écartée** : Vitesse de déplacement anormale entre deux points.
- **Raison** : En milieu scolaire, un élève ayant déclaré son badge perdu ou dont le badge a été révoqué peut tenter de l'utiliser frauduleusement, ou un tiers ayant trouvé le badge peut tenter de pénétrer dans l'établissement. Il est crucial d'alerter immédiatement l'administration et les parents.

---

## Décision 6 : Garde-fous stricts sur l'IA et maîtrise du budget

- **Option retenue** :
  1. Comptage pur : Le modèle de langage ne fait aucun calcul. Tous les chiffres sont calculés par `compute_numbers()`.
  2. Validation regex : Tout nombre cité dans la réponse du modèle doit appartenir à la liste des chiffres autorisés.
  3. Sortie contrainte JSON (`SyntheseAISchema`).
  4. Cache par empreinte SHA-256 (deux demandes identiques = 0 coût).
  5. Fallback immédiat sur un gabarit déterministe en cas de problème (sans clé API, erreur, ou dépassement de quota).
- **Option écartée** : Laisser le modèle de langage compter les présents et retards directement à partir des logs bruts.
- **Raison** : Les modèles de langage sont susceptibles d'halluciner des totaux. Dans une application scolaire d'émargement, l'exactitude des chiffres doit être absolue et vérifiable.

---

## Décision 7 : Double modalité d'acquisition du scan (Caméra QR + Saisie manuelle du code)

- **Option retenue** : Le terminal de scan de l'agent supporte simultanément et de manière équivalente deux modes de saisie :
  1. **Scan automatique par caméra** : flux vidéo analysé par `html5-qrcode` qui lit le QR code dynamique généré sur l'appareil du parent.
  2. **Saisie manuelle ou douchette USB** : champ texte direct acceptant le code cryptographique textuel `PSG1.<public_id>.<iat>.<sig>`. Ce code texte est affiché en clair sous le QR code sur l'écran du parent en cas de panne.
- **Option écartée** : Imposer obligatoirement la caméra, ou imposer exclusivement un lecteur physique externe.
- **Raison** :
  - L'accès matériel à la caméra dans un navigateur nécessite un contexte sécurisé HTTPS. Sur réseau local ou banc de test hors ligne, le protocole peut être HTTP simple, ce qui bloque la caméra par sécurité de navigateur.
  - En milieu réel, l'objectif d'un smartphone d'agent peut être rayé, sale ou défectueux.
  - L'agent peut utiliser une douchette code-barres USB ou saisir rapidement le code de secours. Le backend traite les deux entrées de façon strictement identique avec les mêmes garanties cryptographiques (HMAC-SHA256, anti-rejeu et contrôle de fraîcheur).

---

## Décision 8 : Cadrage du public cible — Maternelle & Primaire (vs Secondaire & Université)

- **Option retenue** : Pour le périmètre opérationnel et la démonstration du système, la solution se concentre sur les **écoles maternelles et primaires** (enfants de 3 à 11 ans).
  - Dans cette tranche d'âge, les élèves ne détiennent pas légalement ni matériellement de téléphone portable dans l'enceinte de l'établissement scolaire.
  - Ce sont les **parents ou tuteurs légaux** qui détiennent le smartphone, affichent le badge sécurisé à l'entrée lors de la dépose ou de la récupération de l'enfant, et reçoivent directement les notifications d'émargement et les alertes d'anomalies.
- **Extension modélisée mais différée (Perspective)** :
  - **Étudiants de l'enseignement supérieur / universités** : possèdent leurs propres smartphones et disposeraient d'une vue « Étudiant » dédiée avec leur badge personnel autonome.
  - **Collégiens et lycéens** : support via badge carton/carte plastique pré-imprimé ou application dédiée selon le règlement intérieur de l'établissement.
- **Raison du choix** :
  - Assurer la cohérence légale et ergonomique de l'application : un élève de 6 ans n'interagit pas avec un smartphone à la grille de l'école.
  - Optimiser le flux pour une démonstration réaliste et fluide sur un seul ou deux appareils.

---

## Décision 9 : Perspectives et évolutions futures de la solution SchoolLogs

Pour enrichir la vision produit et préparer le passage à l'échelle supérieure, plusieurs perspectives majeures ont été formellement arbitrées et intégrées dans la feuille de route :

1. **Justification dématérialisée des absences et retards (Espace Parents)** :
   - *Fonctionnalité* : Permettre au parent d'élève de soumettre un motif d'absence avec pièce justificative (certificat médical, attestation) directement depuis son espace dès réception d'une notification d'anomalie `passage_manquant` ou `hors_fenetre`.
   - *Traitement administratif* : L'anomalie bascule automatiquement du statut `ouverte` à `en_attente_justification`. Le responsable d'établissement peut valider la pièce justificative en un clic, ce qui archive l'anomalie comme `resolue_justifiee` sans sanction pour l'assiduité de l'élève.
   - *Ergonomie visuelle* : Remplacement des libellés flous (« En attente » sur une date passée) par un statut intelligent et intelligible (« Absence non justifiée » avec bouton direct de justification).

2. **Interface dédiée Enseignement Supérieur & Universités (Auto-émargement)** :
   - *Cadrage cible* : Contrairement au cycle primaire/maternelle où les parents encadrent les trajets, les étudiants de licence et master sont majeurs et autonomes.
   - *Garanties anti-fraude* : Application étudiante avec génération du badge dynamique personnel, combinée à une restriction par borne Bluetooth Low Energy (BLE) ou géofencing réseau (IP du réseau Wi-Fi universitaire) pour interdire tout émargement à distance par procuration.

3. **Notifications Push instantanées (Web Push PWA & WebSockets)** :
   - *Architecture actuelle* : Notifications paginées servies par API REST (`/api/notifications`), auto-marquage à la lecture, et badge de notification temps réel avec navigation contextuelle.
   - *Perspective* : Implémentation d'un Service Worker PWA avec Web Push Protocol (norme VAPID). Dès l'enregistrement d'un scan ou d'une anomalie par le backend, un push silencieux alerte le parent sur l'écran verrouillé de son smartphone, même si le navigateur est fermé.

4. **Architecture Multi-Établissements (SaaS / Multi-Tenant)** :
   - *Cloisonnement* : Isolation stricte des données scolaires par schéma de base de données ou partitionnement multi-tenant avec clés d'établissements distinctes.
   - *Agrégation rectorale* : Vue consolidée multi-sites pour les délégués régionaux de l'éducation nationale ou inspecteurs de bassin d'éducation.

5. **Génération de registres officiels certifiés (PDF/A & CSV)** :
   - *Conformité réglementaire* : Export en un clic du registre journalier ou mensuel d'appel, signé cryptographiquement avec horodatage certifié, prêt pour l'archivage légal ou l'inspection académique.

---

## Décision 10 : Ordre chronologique FIFO de synchronisation et résolution automatique des conflits hors-ligne

- **Option retenue** :
  1. **Ordre d'envoi et de traitement FIFO strict (du plus ancien au plus récent)** : Le terminal agent trie les événements en file d'attente par `heure_locale` croissante avant l'envoi, et le serveur `process_sync_batch` re-trie systématiquement le lot par ordre chronologique croissant avant traitement. Cela garantit la cohérence causale (ex: l'entrée est toujours évaluée avant la sortie).
  2. **Évaluation de la fraîcheur à l'instant réel du scan** : Un code scanné hors-ligne alors qu'il était frais (`|heure_corrigee - iat| <= validite_code_secondes`) est accepté même s'il est synchronisé des heures plus tard. En revanche, un code déjà expiré au moment du scan est rejeté avec le motif `code_expire`.
  3. **Résolution automatique des conflits courants** :
     - *Double scan technique en perte réseau (< 15 secondes sur le même point)* : L'anomalie `double_scan` est automatiquement classée `resolue` avec le motif technique de fusion et **aucune notification parentale** n'est émise pour éviter de paniquer ou spammer les familles. Entre 15s et 60s, une seule alerte est émise par jour et par point.
     - *Régularisation automatique d'une absence par synchronisation différée* : Si la tâche d'arrière-plan a ouvert une anomalie `passage_manquant` pendant que l'agent était hors-ligne, l'arrivée ultérieure du scan réel clôture automatiquement l'anomalie (`etat = "resolue"`) et y rattache le passage.
     - *Déduplication des anomalies répétitives* : Un badge `suspendu`/`perdu`/`révoqué` scanné plusieurs fois de suite hors-ligne ne génère qu'une seule anomalie et une seule notification `badge_non_actif` par élève, point et jour.
- **Option écartée** : Traiter les lots en ordre LIFO (plus récent d'abord) ou émettre une notification brute à chaque événement d'erreur en rafale.
- **Raison** : En conditions de réseau instable au Cameroun, les agents appuient parfois plusieurs fois ou subissent des latences d'affichage. Le tri FIFO et l'auto-résolution des conflits protègent la fiabilité des données tout en préservant les parents des fausses alertes.

---

## Décision 11 : Calendrier scolaire strict, réinitialisation quotidienne et bascule automatique du terminal Agent

- **Option retenue** :
  1. **Filtrage strict par date et remise à zéro quotidienne** : La vue « Aujourd'hui » et l'API `/responsable/passages?date=YYYY-MM-DD` filtrent strictement sur la date locale de l'établissement (`Africa/Douala`). Chaque nouvelle journée démarre automatiquement avec une liste vierge prête pour les nouveaux enregistrements, tout en permettant de consulter l'historique via le sélecteur de calendrier.
  2. **Calendrier des exceptions** : Les jours fériés (`ferie`), absences justifiées (`absence_justifiee`) et sorties anticipées (`sortie_anticipee`) suspendent la génération d'anomalies aussi bien dans le scheduler que lors de la synchronisation en direct, et respectent `jours` (`1..5`).
  3. **Bascule automatique du point de contrôle de l'agent** : Le responsable configure dans les paramètres persistés `heure_bascule_entree` (ex: `06:00`) et `heure_bascule_sortie` (ex: `12:00`). Le terminal agent télécharge et met en cache ces horaires pour basculer automatiquement de « Portail Entrée » à « Portail Sortie » (et inversement) même hors-ligne.
- **Option écartée** : Laisser les passages de la veille s'accumuler sur l'écran d'accueil ou obliger l'agent à changer manuellement de portail à midi.
- **Raison** : Réduit drastiquement les erreurs humaines au portail aux heures de pointe (matin vs sortie des classes) et offre une lecture claire et quotidienne au chef d'établissement.




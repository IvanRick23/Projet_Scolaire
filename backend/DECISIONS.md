# Décisions de Conception — Sujet B « Passage »

Ce document explicite les arbitrages architecturaux et fonctionnels retenus, les options écartées et leurs justifications.

---

## Décision 1 : Format et sécurité du code badge

- **Option retenue** : Code tournant signé à durée de vie courte : `PSG1.<public_id>.<iat>.<sig>`.
  - `public_id` : UUID aléatoire du badge (aucune donnée nominative).
  - `iat` : Timestamp UTC d'émission.
  - `sig` : HMAC-SHA256(`secret`, `public_id.iat`) encodé en Base64URL.
  - Validité fixée à 60 secondes.
  - Anti-rejeu strict : un code brut déjà accepté ne peut plus être réutilisé.
- **Option écartée** : Badge statique avec identifiant chiffré ou carte RFID simple.
- **Raison** : Un badge statique photographié sur un écran ou sur papier peut être copié et réutilisé indéfiniment. Le code tournant de 60 secondes empêche toute réutilisation ultérieure d'une photo.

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

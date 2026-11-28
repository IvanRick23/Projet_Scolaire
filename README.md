# SchoolLogs — Module « Passage » (Sujet B)

Solution complète de suivi des passages d'élèves par badge, conçue pour opérer de façon robuste en conditions de réseau dégradé, avec synchronisation idempotente par lot, détection d'anomalies en temps réel et synthèse assistée par intelligence artificielle encadrée par des garde-fous stricts.

---

## 1. Présentation

Afric’Éduc est une maison d’édition camerounaise développant **SchoolLogs**, une plateforme de vie scolaire déployée auprès des établissements partenaires. Le module **« Passage »** dote chaque élève d'un badge sécurisé et enregistre ses passages aux points de contrôle stratégiques (portail d’entrée, portail de sortie, montée dans l'autobus scolaire). 

Le système répond à trois défis opérationnels majeurs en milieu scolaire camerounais :
1. **Tolérance aux pannes réseau** : Les terminaux de scan des agents fonctionnent de manière autonome hors connexion et synchronisent leurs données de façon fiable et sans perte dès le retour du réseau.
2. **Invariabilité face aux horloges déréglées** : Une horloge locale d'agent erronée ou décalée ne corrompt jamais l'ordre chronologique ni le respect des fenêtres horaires grâce à un calcul d'écart (*clock skew*).
3. **Résistance absolue à la fraude par photographie** : Les badges exploitent un code tournant dynamique à validité courte (25s) et un code TOTP à 6 chiffres (10s), éliminant tout risque de réutilisation par photo ou capture d'écran.

Les documents d'arbitrage et de traçabilité demandés par l'énoncé sont situés à la racine du dépôt :
- **[DECISIONS.md](file:///home/tarick/Bureau/projet scolaire /DECISIONS.md)** : Les 9 décisions d'architecture et de conception avec les options retenues et écartées justifiées (couvrant les 4 questions obligatoires de la section 3.6).
- **[JOURNAL-IA.md](file:///home/tarick/Bureau/projet scolaire /JOURNAL-IA.md)** : Traçabilité des outils IA et 6 cas de refus/corrections critiques motivés.
- **[GUIDE-VIDEO-ET-OUTILS.md](file:///home/tarick/Bureau/projet scolaire /GUIDE-VIDEO-ET-OUTILS.md)** : Guide de tournage, outils IA gratuits et scripts des 2 vidéos exigées.
- **[RAPPORT_TECHNIQUE_PASSAGE.tex](file:///home/tarick/Bureau/projet scolaire /RAPPORT_TECHNIQUE_PASSAGE.tex)** : Rapport technique complet au format LaTeX pour la restitution officielle.

---

## 2. Technologies et Justification

Conformément à la section 2.1 du sujet, le choix de la pile technologique est motivé par la cohérence, la maîtrise et la robustesse :

| Composant | Technologie | Justification du Choix |
|---|---|---|
| **Serveur Backend** | **Python 3.12 / FastAPI** | Choisi face à Node.js/Express et PHP/Laravel pour sa performance asynchrone native, son typage statique rigoureux avec Pydantic v2 garantissant l'intégrité des entrées, et la facilité d'orchestration des garde-fous IA et des calculs cryptographiques HMAC. |
| **Persistance & Données** | **SQLite + SQLAlchemy 2.0 + Alembic** | Base relationnelle légère, portable et sans dépendance externe lourde, recréable entièrement depuis le dépôt via migrations. Support des contraintes SQL strictes (`CHECK`, `UNIQUE`, clés étrangères activées). |
| **Tâches Autonomes** | **APScheduler** | Planificateur de tâches en arrière-plan permettant de détecter les absences de passage dès la clôture des fenêtres horaires sans nécessiter d'intervention ou d'ouverture de l'application. |
| **Interface Frontend** | **React 19 + TypeScript + Vite** | Choisi face à Flutter ou des pages HTML classiques pour sa réactivité sur mobile, son écosystème de typage strict éliminant les bugs à l'exécution, et son support optimal des API de scan caméra (`html5-qrcode`) et du stockage hors-ligne (`localStorage`). |
| **Styling & Ergonomie** | **Tailwind CSS v4** | Design sobre, moderne et ultra-léger (27 Ko gzippé), responsive sur smartphones et postes de bureau, avec tiroir de navigation mobile (drawer) et modale de déconnexion sécurisée. |
| **Moteur d'IA & LLM** | **Google Gemini (SDK `google-genai`)** | Modèle multimodale rapide et économique, encadré par un schéma de sortie JSON contraint, un cache d'empreinte SHA-256 et un gabarit déterministe de repli en mode dégradé. |

---

## 3. Installation et Lancement

### Prérequis
- Python 3.12+
- Node.js 18+ et npm

### Lancement du Backend (FastAPI)
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Le backend est actif sur `http://localhost:8000` (Documentation Swagger interactive sur `http://localhost:8000/docs`).

### Lancement du Frontend (React 19 Vite)
```bash
cd frontend
npm install
npm run dev
```
L'interface est accessible sur `http://localhost:5173`. Le proxy inverse configuré dans `vite.config.ts` redirige automatiquement les appels `/api/*` vers le backend `http://localhost:8000`.

---

## 4. Comptes de Test

La base de données est automatiquement peuplée par le script `scripts/seed.py` avec des données camerounaises réalistes (Lycée Leclerc, Yaoundé).
Tous les comptes partagent le même mot de passe : **`MotDePasse123!`**

| Rôle | Identifiant | Description et Droits d'Accès |
|---|---|---|
| **Responsable** | `responsable1` | Vue d'ensemble de l'établissement, consultation des synthèses du jour, gestion des badges et élèves, journal des anomalies. |
| **Agent de portail** | `agent1` | Borne mobile de scan utilisable 100% hors connexion. Ne voit aucune statistique globale, ni les anomalies, ni les parents. |
| **Parent (A)** | `parentA` | Consultation strictement limitée à ses 2 enfants (`Kenfack Samuel` et `Kenfack Marie`). Affichage du badge tournant et code de secours. |
| **Parent (B)** | `parentB` | Consultation de son enfant unique (`Ngo Mbock Jeanne`). Toute tentative de lecture d'un autre élève produit un rejet HTTP 404. |

---

## 5. Commande des Tests

Les tests automatisés couvrent l'intégralité des points critiques désignés par le sujet :

```bash
cd backend
python -m pytest tests/ -v
```

### Matrice des 15 Fragments de Tests Validés (Entrées / Sorties)

#### A. Fragment Cryptographie et Domaine (`tests/test_domain.py`)
1. **`test_badge_code_generation_and_verification`** :
   - *Entrée* : Identifiant public UUID, clé secrète HMAC, timestamp UTC `iat`.
   - *Sortie* : Format normalisé `PSG1.<uuid>.<iat>.<sig>`, validation booléenne `True` si le secret correspond, `False` si la signature est altérée.
2. **`test_totp_6digits_generation_and_verification`** :
   - *Entrée* : Secret HMAC, dérivation par tranche de 10s.
   - *Sortie* : Code numérique à 6 chiffres, tolérance de $\pm 1$ fenêtre temporelle (10s).
3. **`test_badge_code_freshness`** :
   - *Entrée* : Timestamp d'émission, timestamp de présentation, fenêtre de validité de 25s.
   - *Sortie* : `True` dans la fenêtre, `False` si expiré ou antidaté.
4. **`test_clock_skew_and_correction`** :
   - *Entrée* : Heure serveur UTC, heure locale terminal (décalage de 2 heures).
   - *Sortie* : Skew calculé de 7200s, activation du flag `horloge_suspecte`, heure locale corrigée fidèlement.
5. **`test_windows`** :
   - *Entrée* : Heure de passage UTC, fuseau `Africa/Douala`, fenêtre autorisée `07:00-07:45`.
   - *Sortie* : Validation booléenne de conformité de l'horaire au créneau.
6. **`test_summary_numbers_pure_calculation`** :
   - *Entrée* : Liste brute des élèves, passages enregistrés et anomalies.
   - *Sortie* : Comptages mathématiques exacts (total, présents, retards, anomalies) sans recours au LLM.

#### B. Fragment Sécurité et Cloisonnement (`tests/test_api_and_security.py`)
7. **`test_security_auth_and_session`** :
   - *Entrée* : Identifiant valide et mot de passe brut.
   - *Sortie* : Cookie `session_id` HttpOnly opaque, validation Argon2id et accès aux routes protégées.
8. **`test_security_cloisonnement_parent` (IDOR)** :
   - *Entrée* : Requête du Parent A ciblant l'identifiant de l'élève du Parent B.
   - *Sortie* : **HTTP 404 Not Found** (cloisonnement strict sans révélation de l'existence de la ressource).
9. **`test_sync_batch_idempotence_and_clock_correction`** :
   - *Entrée* : Lot de scans d'agent avec `event_id` unique envoyé deux fois.
   - *Sortie* : `accepte` au premier envoi, `deja_recu` au second (zéro doublon en base de données).

#### C. Fragment Notifications et Pagination (`tests/test_notifications.py`)
10. **`test_notifications_parent_liste_paginee`** :
    - *Entrée* : Session parent, appel `GET /notifications?page=1&limit=20`.
    - *Sortie* : `HTTP 200`, objet JSON paginé `{ total: int, items: [...] }` filtré sur ses seuls enfants.
11. **`test_notifications_parent_compteur_non_lues`** :
    - *Entrée* : Session parent, appel `GET /notifications/non-lues/count`.
    - *Sortie* : `HTTP 200`, `{ non_lues: int }` comptant les alertes non encore consultées.
12. **`test_notifications_responsable_voit_anomalies`** :
    - *Entrée* : Session responsable, appel `GET /notifications?page=1&limit=20`.
    - *Sortie* : `HTTP 200`, liste des anomalies de l'établissement avec état de traitement.
13. **`test_marquer_notification_lue`** :
    - *Entrée* : Appel `POST /notifications/{id}/marquer-lu`.
    - *Sortie* : `HTTP 200`, `{ success: true }`, décrémentation automatique du compteur d'alertes.

#### D. Fragment Garde-fous IA et Mode Dégradé (`tests/test_ai_guardrails.py`)
14. **`test_ai_cost_and_strict_number_validation`** :
    - *Entrée* : Texte produit par un modèle de langage contenant des chiffres erronés ou inventés.
    - *Sortie* : Rejet immédiat par le validateur regex anti-hallucination.
15. **`test_template_summary_fallback`** :
    - *Entrée* : Demande de synthèse du jour sans clé API configurée.
    - *Sortie* : Production instantanée d'un résumé exact par le gabarit déterministe avec mention `origine: 'gabarit'`.

---

## 6. Section « Sécurité »

Conformément à la section 2.2 de l'énoncé, la sécurité a été traitée avec la plus haute rigueur :

1. **Hachage des mots de passe** : Utilisation de l'algorithme de pointe **Argon2id** (`argon2-cffi`) avec sel cryptographique aléatoire par utilisateur et coût mémoire conforme à la RFC 9106. Longueur minimale de 8 caractères imposée à la validation.
2. **Protection contre les attaques par force brute et par analyse temporelle (*timing attacks*)** : Limiteur de débit (*rate-limiting*) bloquant les tentatives au-delà de 5 échecs par tranche de 15 minutes. Lorsqu'un identifiant inconnu est soumis, le serveur effectue une vérification factice de hash pour renvoyer une réponse d'erreur strictly identique en temps d'exécution (« Identifiants invalides »).
3. **Gestion des sessions** : Jeton UUID opaque stocké côté serveur avec date d'expiration (TTL de 8 heures), transmis par cookie sécurisé `HttpOnly` et `SameSite=Lax`. La déconnexion supprime immédiatement la session en base de données.
4. **Contrôle d'accès basé sur les rôles (RBAC) côté serveur** : Chaque route de l'API est protégée par une dépendance FastAPI `require_role(...)`. Un utilisateur ne peut exécuter une action interdite, même en forgeant manuellement des requêtes HTTP.
5. **Cloisonnement strict des données (Prévention IDOR)** : Lorsqu'un parent tente de consulter les données d'un élève qui ne lui est pas rattaché dans la table `parents_eleves`, le serveur répond systématiquement par un statut **HTTP 404 Not Found** (et non 403 Forbidden). Cela évite de confirmer à un attaquant qu'un élève existe avec cet identifiant.
6. **Validation des entrées et requêtes paramétrées** : Toutes les entrées sont validées par des schémas Pydantic. Les accès à la base de données s'effectuent exclusivement via l'ORM SQLAlchemy 2.0 sous forme de requêtes préparées et paramétrées (zéro risque d'injection SQL).
7. **Protection contre les injections XSS** : React applique par défaut un échappement HTML systématique de toutes les chaînes affichées dans le DOM.
8. **Gestion étanche des secrets** : Aucune clé d'API, mot de passe de base de données ou secret de signature n'est présent dans le dépôt. Le fichier `.env.example` sert de modèle sans valeur réelle et `.env` est ignoré par `.gitignore`.

---

## 7. Section « Mode dégradé »

Conformément à la section 2.4 de l'énoncé, l'application est conçue pour maintenir son fonctionnement même en cas de panne externe :

1. **Absence ou indisponibilité du modèle d'IA** :
   - Si la clé `AI_API_KEY` est absente, si le quota du service externe est épuisé ou si le réseau vers Google Gemini est interrompu, l'application **ne plante jamais**.
   - Elle bascule automatiquement et de manière transparente sur un **gabarit déterministe en Python**. Ce gabarit assemble une phrase claire, sobre et mathématiquement exacte à partir des chiffres calculés par `compute_numbers()`.
   - L'origine (`gabarit`) est tracée dans la base de données.
2. **Garde-fous stricts sur le modèle de langage** :
   - *Aucune donnée inventée* : Le modèle ne réalise aucun calcul arithmétique. Il reçoit les totaux certifiés et un parseur regex vérifie que chaque nombre contenu dans le texte rédigé fait partie des chiffres autorisés.
   - *Sortie contrainte* : La réponse est validée contre le schéma JSON strict `SyntheseAISchema`. Une réponse invalide entraîne une unique seconde tentative avant repli sur le gabarit.
   - *Coût tracé et plafonné* : Chaque appel est tracé (horodatage, volume de jetons, coût estimé). Un plafond configurable bloque les appels au-delà avec un message d'alerte. Un cache par empreinte SHA-256 évite de refacturer deux demandes identiques.
3. **Fonctionnement hors-ligne du terminal de scan** :
   - L'agent de portail peut enregistrer des scans en continu sans aucune connexion internet. Les passages sont conservés localement dans le stockage du navigateur (`localStorage`).
   - Au retour du réseau, le lot est transmis et traité sous transaction atomique avec un point de sauvegarde (`SAVEPOINT` / `begin_nested()`) par passage, garantissant qu'aucun événement n'est perdu ni dupliqué.
4. **Secours en cas de caméra défectueuse** :
   - Si l'objectif du terminal de l'agent est inutilisable ou si le contexte HTTPS n'est pas disponible, l'agent peut saisir directement le code TOTP dynamique à 6 chiffres affiché sous le badge du parent.

---

## 8. Ce que vous n'avez pas terminé (et ce que nous aurions fait avec plus de temps)

Conformément aux consignes du test (*« un travail partiel, propre, sécurisé et honnête sur ce qui manque vaut mieux qu’un travail complet et fragile »*), voici les choix d'arbitrage délibérés et les perspectives d'approfondissement :

1. **Intégration d'un fournisseur réel de SMS / WhatsApp** :
   - *État actuel* : La table `messages_sortants` consigne l'ensemble des notifications générées avec leur statut (`en_attente`, `envoye`, `rejete_plafond`). L'interface d'envoi est isolée conformément à la section 3.3.
   - *Avec plus de temps* : Raccordement effectif d'un adaptateur HTTP vers l'API SMS d'un opérateur télécom camerounais (Orange Cameroun API / MTN SMS Gateway) avec gestion asynchrone des accusés de réception (DLR) et basculement automatique sur un opérateur de secours.
2. **Notifications Web Push natives (PWA / VAPID)** :
   - *État actuel* : Système de notification paginé avec rafraîchissement au clic, badge de compteur et auto-marquage à la consultation.
   - *Avec plus de temps* : Mise en œuvre complète d'un Service Worker PWA avec le protocole Web Push VAPID, permettant de réveiller le smartphone du parent et d'afficher une notification système sur l'écran verrouillé même lorsque le navigateur est fermé.
3. **Interface de justification dématérialisée d'absences** :
   - *État actuel* : Les anomalies `passage_manquant` et `hors_fenetre` sont détectées et archivées avec les statuts `ouverte` ou `resolue`.
   - *Avec plus de temps* : Formulaire permettant au parent de téléverser un certificat médical ou une lettre d'excuse depuis son tableau de bord, avec workflow de validation en un clic par l'administration pour clore l'anomalie sans sanction.
4. **Architecture multi-établissements (Multi-tenant SaaS)** :
   - *État actuel* : L'application gère de façon robuste un établissement de référence avec ses points de contrôle et itinéraires.
   - *Avec plus de temps* : Cloisonnement strict multi-tenant par schéma de base de données ou clé d'isolation `tenant_id`, et console de supervision mutualisée pour les inspections académiques régionales.

---

## 9. Guide Pratique pour la Démonstration (1 seul appareil)

Pour dérouler les scénarios de vérification de la section 3.4 lors de la restitution sur un unique ordinateur :

1. **Onglet 1 (Responsable)** : Ouvrez `http://localhost:5173` et connectez-vous avec `responsable1`. Vous visualisez le tableau de bord, les passages et la synthèse du jour.
2. **Onglet 2 (Parent - Fenêtre de navigation privée)** : Connectez-vous avec `parentA`. Cliquez sur **« Badge de passage »**. Observez le QR code tournant (25s) et le code TOTP à 6 chiffres (10s).
3. **Onglet 3 (Agent de portail)** : Connectez-vous avec `agent1`. 
   - *Mode nominal* : Scannez le QR code ou saisissez le code court à 6 chiffres de l'enfant dans le terminal de scan.
   - *Mode hors-ligne* : Désactivez le réseau (ou coupez le serveur backend). Enregistrez plusieurs scans : ils s'accumulent dans la file d'attente locale du terminal.
   - *Synchronisation* : Rétablissez la connexion et cliquez sur **« Synchroniser »**. Tous les passages sont intégrés instantanément sans aucun doublon.
4. **Vérification croisée** : Retournez sur l'onglet 1 et l'onglet 2 pour constater l'actualisation instantanée des passages et des notifications.

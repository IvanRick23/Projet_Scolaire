# SchoolLogs — Module « Passage » (Sujet B)

Solution complète de suivi des passages d'élèves par badge, conçue pour opérer de façon robuste en conditions de réseau dégradé, avec synchronisation idempotente par lot, détection d'anomalies en temps réel et synthèse assistée par intelligence artificielle encadrée par des garde-fous stricts.

---

## 1. Vue d'ensemble du Projet

Le projet est structuré en deux parties autonomes et découplées :
- **`backend/`** : API REST FastAPI (Python 3.12), base de données relationnelle SQLite avec clés étrangères strictes, moteur SQLAlchemy 2.0, migrations Alembic, planification d'arrière-plan APScheduler, et garde-fous IA Gemini.
- **`frontend/`** : Interface React 19 + TypeScript + Tailwind CSS v4, sobre, responsive et adaptée aussi bien aux écrans de smartphones (portails, parents) qu'aux ordinateurs de bureau (administration).

Les documents d'arbitrage et de traçabilité demandés par l'énoncé sont situés à la racine du dépôt :
- **[DECISIONS.md](file:///home/tarick/Bureau/projet scolaire /DECISIONS.md)** : Les 6 décisions d'architecture et de conception avec les options retenues et écartées justifiées.
- **[JOURNAL-IA.md](file:///home/tarick/Bureau/projet scolaire /JOURNAL-IA.md)** : Traçabilité des outils IA et 3 cas de refus/corrections motivés.

---

## 2. Installation et Lancement Rapide

### Backend (FastAPI)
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
Le backend est actif sur `http://localhost:8000`.

### Frontend (React 19 Vite)
```bash
cd frontend
npm install
npm run dev
```
Le frontend est actif sur `http://localhost:5173`. Toutes les requêtes `/api/*` sont automatiquement redirigées vers le serveur backend via le reverse-proxy Vite.

---

## 3. Rôles et Comptes Disponibles

Tous les comptes créés lors de l'initialisation partagent le mot de passe : `MotDePasse123!`

| Rôle | Identifiant | Description et droits |
|---|---|---|
| **Responsable** | `responsable1` | Vue d'ensemble de l'établissement, consultation de la synthèse IA du jour, émission et réémission de badges, journal des anomalies. |
| **Agent de portail** | `agent1` | Borne mobile de scan fonctionnant 100% hors-ligne avec mise en file d'attente locale et synchronisation par lot. Ne voit aucune statistique globale. |
| **Parent (A)** | `parentA` | Consultation strictement cloisonnée des passages de ses 2 enfants (`Kenfack Samuel` et `Kenfack Marie`), affichage du QR Code tournant dynamique 30s. |
| **Parent (B)** | `parentB` | Consultation de son enfant unique (`Ngo Mbock Jeanne`). Toute tentative d'accéder aux données d'un autre élève produit un rejet 404. |

---

## 4. Architecture et Points Forts Techniques

### Sécurité (Section 2.2 du sujet)
1. **Hachage Argon2id** : Mots de passe chiffrés avec sel individuel et coût mémoire (RFC 9106), longueur minimale de 8 caractères exigée.
2. **Anti force-brute & Anti timing attack** : Rate-limiting de 5 essais max par 15 min. L'API compare un hash factice pour un identifiant inconnu pour un temps de réponse identique à la milliseconde près.
3. **Cloisonnement strict (IDOR)** : Le serveur renvoie un statut **HTTP 404** (et non 403) lorsqu'un parent tente d'accéder à l'élève d'un autre parent pour ne révéler aucune information sur l'existence de la ressource.
4. **Badges non photographiables** : Codes tournants signés cryptographiquement `PSG1.<public_id>.<iat>.<sig>` par HMAC-SHA256, expirant au bout de 60 secondes avec détection d'anti-rejeu.

### Tolérance aux pannes réseau & Synchronisation
- Chaque scan enregistré sur le terminal de l'agent possède un `event_id` unique (UUID).
- Le backend traite chaque scan dans un sous-point de sauvegarde transactionnel (`SAVEPOINT` / `begin_nested()`).
- Si une coupure réseau survient et que le lot est renvoyé, le serveur répond `deja_recu` sans créer aucun doublon. Vingt scans hors-ligne donneront exactement vingt passages en base.
- L'écart d'horloge entre l'appareil et le serveur est calculé et corrigé (`skew`) sans écraser l'heure locale brute.

### Garde-fous IA & Mode Dégradé
1. **Aucune donnée inventée** : Le modèle de langage ne fait aucun calcul mathématique. Tous les comptages sont calculés par le code (`compute_numbers()`). Un validateur regex vérifie que chaque nombre présent dans la phrase appartient aux chiffres réels.
2. **Sortie contrainte** : Schéma JSON strict (`SyntheseAISchema`).
3. **Coût tracé & Cache** : Traçabilité dans la table `appels_ia`, calcul des coûts par million de tokens, cache par empreinte SHA-256 (0 coût pour 2 requêtes identiques), et plafond journalier configurable.
4. **Mode dégradé** : Sans clé API (`AI_API_KEY`), ou en cas de quota dépassé ou d'erreur réseau, le système bascule automatiquement sur un gabarit déterministe exact sans jamais interrompre le service.

---

## 5. Exécution des Tests et Description des Fragments

Les tests automatisés sont exécutés localement et validés par GitHub Actions CI à chaque commit :

```bash
cd backend
python -m pytest tests/ -v
```

### Détail des fragments testés (Entrées / Sorties) :

#### 1. Fragment Domaine Cryptographique (`tests/test_domain.py`)
- **`test_badge_code_generation_and_verification`** :
  - *Entrée* : Identifiant public UUID, clé secrète HMAC, timestamp UTC `iat`.
  - *Sortie* : Format textuel normalisé `PSG1.<uuid>.<iat>.<sig>`, validation booléenne `True` avec le bon secret, `False` en cas de signature altérée.
- **`test_badge_code_freshness`** :
  - *Entrée* : Timestamp d'émission, timestamp de présentation, fenêtre de validité de 60s.
  - *Sortie* : `True` si dans les 60s, `False` si dépassé ou émis dans le futur.
- **`test_clock_skew_and_correction`** :
  - *Entrée* : Heure serveur UTC, heure locale appareil lors de l'envoi (écart 2h).
  - *Sortie* : Skew calculé de 7200s, flag `horloge_suspecte` activé, heure de scan locale corrigée avec précision.
- **`test_windows`** :
  - *Entrée* : Heure de passage UTC, fuseau horaire de l'établissement (`Africa/Douala`), plage autorisée `07:00-07:45`.
  - *Sortie* : Validation booléenne de conformité à la fenêtre horaire.
- **`test_summary_numbers_pure_calculation`** :
  - *Entrée* : Liste des élèves, des passages enregistrés et des fenêtres.
  - *Sortie* : Dictionnaire exact des agrégats mathématiques (présents, retards, anomalies).

#### 2. Fragment Notifications et Pagination (`tests/test_notifications.py`)
- **`test_notifications_parent_liste_paginee`** :
  - *Entrée* : Session authentifiée d'un parent, `GET /notifications?page=1&limit=20`.
  - *Sortie* : `HTTP 200`, objet JSON `{ total: int, page: 1, limit: 20, items: [...] }` contenant uniquement les messages sortants du parent.
- **`test_notifications_parent_compteur_non_lues`** :
  - *Entrée* : Session parent, `GET /notifications/non-lues/count`.
  - *Sortie* : `HTTP 200`, `{ non_lues: int }` comptant les alertes non lues.
- **`test_notifications_responsable_voit_anomalies`** :
  - *Entrée* : Session responsable, `GET /notifications?page=1&limit=20`.
  - *Sortie* : `HTTP 200`, liste des anomalies de l'établissement avec état de traitement.
- **`test_marquer_notification_lue`** :
  - *Entrée* : `POST /notifications/{id}/marquer-lu`.
  - *Sortie* : `HTTP 200`, `{ success: true }`, décrémentation du compteur de non-lues.

#### 3. Fragment Sécurité & Sessions (`tests/test_api_and_security.py`)
- **`test_security_auth_and_session`** :
  - *Entrée* : Identifiant et mot de passe brut.
  - *Sortie* : Cookie HttpOnly `session_id`, validation Argon2id et accès aux routes protégées.
- **`test_security_cloisonnement_parent` (IDOR)** :
  - *Entrée* : Tentative d'un parent d'accéder aux passages de l'enfant d'un autre parent.
  - *Sortie* : **HTTP 404** (cloisonnement strict sans fuite d'information).
- **`test_sync_batch_idempotence_and_clock_correction`** :
  - *Entrée* : Lot de scans d'agent avec `event_id` unique.
  - *Sortie* : `accepte` au premier envoi, `deja_recu` aux renvois ultérieurs (zéro doublon en base).

#### 4. Fragment Garde-fous IA & Mode Dégradé (`tests/test_ai_guardrails.py`)
- **`test_ai_cost_and_strict_number_validation`** :
  - *Entrée* : Texte généré par l'IA contenant des chiffres non autorisés.
  - *Sortie* : Rejet immédiat par le validateur regex anti-hallucination.
- **`test_template_summary_fallback`** :
  - *Entrée* : Appel de synthèse sans clé API IA configurée.
  - *Sortie* : Génération du résumé exact par le gabarit déterministe avec `origine: 'gabarit'`.

---

## 6. Guide Pratique pour la Démonstration (1 seul appareil)

Pour réaliser une démonstration complète sur votre ordinateur ou téléphone unique :

1. **Onglet 1 (Responsable)** : Connectez-vous avec `responsable1` sur `http://localhost:5173`. Ouvrez le panneau d'administration pour observer le tableau de bord et la synthèse IA.
2. **Onglet 2 (Parent - Navigation privée)** : Connectez-vous avec `parentA`. Cliquez sur **« Badge de passage »**. Le QR code tournant ainsi que le **code textuel de secours** s'affichent.
3. **Onglet 3 (Agent de portail)** : Connectez-vous avec `agent1`. 
   - *Mode nominal* : Scannez le QR code ou saisissez le code textuel de l'onglet 2 dans le champ de saisie du terminal.
   - *Mode hors-ligne* : Coupez votre connexion internet (ou coupez le serveur backend). Enregistrez plusieurs scans : ils s'accumulent dans la file d'attente locale du terminal.
   - *Synchronisation* : Rétablissez la connexion et cliquez sur **« Synchroniser »**. Tous les passages sont injectés avec succès sans aucun doublon.
4. **Vérification** : Retournez sur l'onglet 1 et 2 pour constater l'actualisation instantanée des passages et des notifications.

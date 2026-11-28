# SchoolLogs — Module « Passage » (Sujet B)

Solution complète de suivi des passages d'élèves par badge, conçue pour opérer de façon robuste en conditions de réseau dégradé, avec synchronisation idempotente par lot, détection d'anomalies en temps réel et synthèse assistée par intelligence artificielle encadrée par des garde-fous stricts.

---

## 1. Vue d'ensemble du Projet

Le projet est structuré en deux parties autonomes et découplées :
- **`backend/`** : API REST FastAPI (Python 3.12), base de données relationnelle SQLite avec clés étrangères strictes, moteur SQLAlchemy 2.0, migrations Alembic, planification d'arrière-plan APScheduler, et garde-fous IA Gemini.
- **`frontend/`** : Interface React 19 + TypeScript + Tailwind CSS v4, sobre, responsive et adaptée aussi bien aux écrans de smartphones (portails, parents) qu'aux ordinateurs de bureau (administration).

Les documents d'arbitrage et de traçabilité demandés par l'énoncé sont situés à la racine du dépôt :
- **[DECISIONS.md](file:///home/tarick/Bureau/projet scolaire /DECISIONS.md)** : Les 9 décisions d'architecture et de conception avec les options retenues et écartées justifiées (couvrant les 4 questions obligatoires de la section 3.6).
- **[JOURNAL-IA.md](file:///home/tarick/Bureau/projet scolaire /JOURNAL-IA.md)** : Traçabilité des outils IA et 6 cas de refus/corrections critiques motivés.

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

### Section Sécurité (Exigences de la section 2.2)
1. **Mots de passe** : Hachage Argon2id avec sel aléatoire et coût mémoire (RFC 9106), longueur minimale de 8 caractères vérifiée côté serveur.
2. **Anti force-brute & Anti timing attack** : Rate-limiting de 5 essais max par 15 min par IP. En cas d'identifiant inconnu, l'API simule une vérification de hash factice pour renvoyer une réponse strictement identique à la milliseconde près (« Identifiants invalides »).
3. **Sessions sécurisées** : Jeton UUID opaque avec TTL de 8h, stocké en cookie HttpOnly / SameSite, invalidé immédiatement et de façon irréversible lors de la déconnexion.
4. **Contrôle des rôles côté serveur** : Dépendance FastAPI `require_role('responsable'|'agent'|'parent')` validant chaque requête API indépendamment de l'interface graphique.
5. **Cloisonnement strict des données (IDOR)** : Le serveur renvoie un statut **HTTP 404 Not Found** (et non 403) lorsqu'un parent tente d'accéder à l'élève d'un autre parent, évitant ainsi toute fuite d'information.
6. **Validation et assainissement** : Schémas Pydantic stricts, requêtes entièrement paramétrées via SQLAlchemy 2.0 (zéro injection SQL), échappement automatique React (protection XSS native).
7. **Badges cryptographiques non réutilisables** : Format `PSG1.<public_id>.<iat>.<sig>` par HMAC-SHA256 (25s) et code TOTP à 6 chiffres (10s) interdisant toute attaque par photographie ou rejeu.
8. **Gestion des secrets** : Aucun secret en dur. Fichier `.env.example` fourni sans valeurs réelles et `.env` exclu par `.gitignore`.

### Section Mode Dégradé (Exigences de la section 2.4)
L'application a été conçue pour maintenir une disponibilité maximale même en cas de rupture de service ou d'infrastructure :
1. **Absence ou révocation de clé API IA** :
   - Si la variable `AI_API_KEY` est absente, vide ou invalide, ou si l'API externe (Google Gemini) est indisponible ou renvoie une erreur (quota, timeout réseau), l'application **ne plante jamais**.
   - Elle bascule instantanément et de façon transparente sur un **gabarit déterministe en Python** qui génère une phrase sèche mais mathématiquement exacte basée sur les chiffres certifiés de `compute_numbers()`.
   - L'origine (`gabarit`) est tracée en base de données dans la table `syntheses`.
2. **Garde-fous sur le modèle de langage** :
   - *Aucune donnée inventée* : Le modèle ne compte jamais ; il reçoit les totaux pré-calculés et un filtre regex valide que chaque nombre du texte fait partie de la liste autorisée.
   - *Sortie contrainte* : Validation Pydantic stricte (`SyntheseAISchema`). En cas de format non conforme, une seule tentative de retry est tentée avant repli sur le gabarit.
   - *Coût tracé & Plafonné* : Chaque appel est enregistré (tokens, coût estimé). Un plafond configurable bloque les appels au-delà, et un cache SHA-256 évite de refacturer deux requêtes identiques.
3. **Fonctionnement hors-ligne du terminal de scan** :
   - L'agent de portail peut continuer à enregistrer les passages en continu sans connexion réseau grâce au stockage local. Dès le retour du réseau, la synchronisation idempotente par sous-transactions (`SAVEPOINT`) garantit l'absence de perte ou de doublon.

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

---

## 7. Ce que nous n'avons pas terminé (et ce que nous aurions fait avec plus de temps)

Conformément à la philosophie du test technique (*« un travail partiel, propre, sécurisé et honnête sur ce qui manque vaut mieux qu’un travail complet et fragile »*), voici les éléments délibérément différés et ce que nous aurions implémenté avec davantage de temps :

1. **Service d'envoi réel de SMS / WhatsApp (Infobip / Twilio / Orange Cameroun)** :
   - *État actuel* : La table `messages_sortants` enregistre fidèlement chaque notification générée, son statut (`en_attente`), son motif d'anomalie et respecte le plafond journalier paramétrable par élève. L'interface d'envoi est isolée conformément au sujet.
   - *Avec plus de temps* : Connexion effective d'un adaptateur HTTP vers l'API SMS d'un opérateur local (ex: Orange Cameroun / MTN SMS API) avec gestion des accusés de réception (DLR) et basculement automatique sur un second opérateur en cas d'échec de délivrance.
2. **Web Push PWA & WebSockets temps réel** :
   - *État actuel* : Système de notifications paginées avec point de terminaison REST `/api/notifications`, compteur de non-lues et auto-marquage à la consultation.
   - *Avec plus de temps* : Intégration d'un Service Worker complet avec la norme VAPID pour réveiller le téléphone du parent et lui afficher une notification Push native sur écran verrouillé sans nécessiter de rafraîchissement d'onglet.
3. **Module de justification d'absences en ligne** :
   - *État actuel* : Les anomalies `passage_manquant` et `hors_fenetre` sont levées et visibles sur le tableau de bord avec les statuts `ouverte` ou `resolue`.
   - *Avec plus de temps* : Formulaire de dépôt de justificatif médical (upload PDF/photo) par le parent avec workflow de validation en un clic par le responsable d'établissement pour clore l'anomalie.
4. **Cloisonnement multi-établissements (Architecture SaaS Multi-tenant)** :
   - *État actuel* : La base de données gère un établissement de référence avec ses points de contrôle et ses itinéraires.
   - *Avec plus de temps* : Partitionnement multi-tenant avec isolation stricte des données par établissement (`tenant_id`) et portail d'administration mutualisé pour les délégations régionales.

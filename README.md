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

## 5. Exécution des Tests

```bash
cd backend
PYTHONPATH=. ./venv/bin/pytest tests/ -v
```
Les tests couvrent la logique métier pure du domaine, l'authentification et le cloisonnement de sécurité, la synchronisation et l'idempotence, ainsi que les garde-fous de l'IA.

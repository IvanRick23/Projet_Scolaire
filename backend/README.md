# SchoolLogs — Sujet B « Passage » (Backend)

Backend de suivi des passages d'élèves par badge, conçu pour fonctionner en conditions de réseau dégradé, avec synchronisation idempotente, détection d'anomalies en temps réel / différé, et synthèse assistée par intelligence artificielle dotée de garde-fous stricts.

---

## 1. Technologies et architecture

- **Langage & Framework** : Python 3.12, FastAPI, Uvicorn.
- **Base de données & ORM** : SQLite (avec `PRAGMA foreign_keys = ON`), SQLAlchemy 2.0, migrations Alembic.
- **Sécurité & Hash** : Argon2id (RFC 9106), jetons de session cryptographiques avec hachage SHA-256 en base, codes badges HMAC-SHA256 dynamiques.
- **Tâches d'arrière-plan** : APScheduler pour la détection proactive des passages manquants.
- **IA** : SDK officiel Google GenAI (`gemini-2.5-flash`), validation Pydantic stricte, contrôle d'intégrité anti-hallucination des chiffres, mode dégradé automatique (gabarit).

### Séparation des responsabilités
```
backend/
├── app/
│   ├── api/             # Contrôleurs HTTP et schémas d'entrée/sortie Pydantic
│   ├── domain/          # Fonctions pures métier (badge, horloge, fenêtres, anomalies, synthèse)
│   ├── models/          # Entités SQLAlchemy avec contraintes d'intégrité strictes
│   ├── security/        # Argon2id, gestion des sessions, rate-limiting, dépendances d'autorisation
│   ├── services/        # Logique applicative (sync par lot avec sous-transactions, badges, IA)
│   ├── notifications/   # Fournisseur abstrait et implémentation simulée
│   ├── jobs/            # Tâche planifiée de détection d'absence
│   ├── ai/              # Client IA, schéma JSON contraint, gabarit de repli, calcul des coûts
│   ├── db.py            # Moteur DB et Session
│   ├── config.py        # Chargement sécurisé des variables d'environnement
│   └── main.py          # Point d'entrée FastAPI avec en-têtes de sécurité
├── migrations/          # Migrations Alembic rejouables
├── scripts/             # Script de seed idempotent
└── tests/               # Suite de tests unitaires et d'intégration
```

---

## 2. Installation et Lancement

### Prérequis
- Python 3.12+

### Étapes

1. **Création et activation de l'environnement virtuel** :
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. **Configuration** :
```bash
cp .env.example .env
```

3. **Exécution des migrations de base de données** :
```bash
alembic upgrade head
```

4. **Initialisation des données de test (Seed)** :
```bash
python -m scripts.seed
```

5. **Lancement du serveur backend** :
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

L'API est accessible sur `http://localhost:8000` (documentation interactive : `http://localhost:8000/docs`).

---

## 3. Comptes de test

Tous les comptes créés par le script de seed partagent le mot de passe : `MotDePasse123!`

| Rôle | Identifiant | Description |
|---|---|---|
| **Responsable** | `responsable1` | Gestion élèves, badges, points, consultation globale & synthèse IA |
| **Agent** | `agent1` | Borne / téléphone de scan hors ligne (`/agent/sync`, `/agent/points`) |
| **Parent A** | `parentA` | Parent de deux enfants (Kenfack Samuel et Kenfack Marie) |
| **Parent B** | `parentB` | Parent d'un enfant (Ngo Mbock Jeanne) |

---

## 4. Exécution des tests automatisés

```bash
cd backend
PYTHONPATH=. ./venv/bin/pytest tests/ -v
```

---

## 5. Sécurité

1. **Mots de passe** : Hachage Argon2id avec longueur minimale obligatoire de 8 caractères.
2. **Protection contre les attaques par force brute** : Rate-limiting basé sur la table `tentatives_connexion` (5 échecs consécutifs par IP ou identifiant sur 15 min bloquent avec HTTP 429). Temps de réponse constant grâce à un hash factice pour empêcher le timing attack / énumération d'identifiants.
3. **Cloisonnement strict (IDOR)** : Le parent ne peut consulter que ses propres enfants via `get_owned_student`. Toute tentative d'accéder à l'enfant d'un autre parent renvoie **HTTP 404** (et non 403) pour ne révéler aucune existence de ressource.
4. **Badges non rejouables et non photographiables** : Format `PSG1.<public_id>.<iat>.<sig>` avec signature HMAC-SHA256, expiration après 60 secondes, et rejet immédiat si un code est présenté deux fois.
5. **En-têtes HTTP de sécurité** : `Content-Security-Policy: default-src 'self'`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`.
6. **Zéro secret dans le dépôt** : Toutes les clés sensibles sont injectées via les variables d'environnement (`.env`).

---

## 6. Mode dégradé & IA intégrée

- **Garde-fous IA** :
  1. *Aucune donnée inventée* : Tous les comptages sont calculés de manière pure par le code Python. Un validateur vérifie que chaque nombre présent dans le texte généré correspond aux chiffres réels.
  2. *Sortie contrainte* : Schema JSON strict via l'API Gemini.
  3. *Coût tracé & plafonné* : Les tokens et coûts sont journalisés dans `appels_ia`. Un plafond bloque les appels excédentaires. Le cache SHA-256 évite de re-facturer deux demandes identiques.
  4. *Mode dégradé immédiat* : Sans `AI_API_KEY`, en cas de quota dépassé, de réponse non conforme ou d'erreur réseau, l'application bascule automatiquement sur un gabarit déterministe sans jamais tomber en panne.

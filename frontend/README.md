# Frontend — SchoolLogs « Sujet B : Passage »

Interface web sobre, moderne et optimisée pour smartphone et ordinateur, dédiée au suivi des passages d'élèves par badge en conditions de réseau dégradé.

---

## 1. Principes et Architecture

L'application a été nettoyée de tous les artefacts résiduels (Figma Make, stubs non fonctionnels) pour adopter une architecture claire, modulaire et prête pour la production :

```
frontend/
├── src/
│   ├── api/             # Client HTTP (fetch avec credentials) et services d'appels API
│   ├── components/
│   │   ├── layout/      # AppLayout unifié (header, déconnexion, indicateur de rôle)
│   │   └── ui/          # Composants réutilisables (Pill, Button, PageTitle, StateCard)
│   ├── views/
│   │   ├── auth/        # LoginView (authentification réelle contre le backend)
│   │   ├── agent/       # AgentScanView (scan hors ligne, persistance localStorage, sync par lot)
│   │   ├── responsable/ # ResponsableDashboardView (synthèse IA, métriques, gestion badges, anomalies)
│   │   └── parent/      # ParentDashboardView (code badge tournant 30s, suivi passages enfants)
│   ├── types/           # Interfaces TypeScript partagées (User, Eleve, Passage, Anomalie, etc.)
│   ├── App.tsx          # Composant racine avec gestion de session réelle
│   ├── main.tsx         # Point de montage React 19
│   └── index.css        # Styles Tailwind CSS v4
├── index.html           # Shell HTML épuré
├── package.json         # Dépendances (React 19, Lucide, QRCode)
├── vite.config.ts       # Configuration Vite avec proxy automatique `/api` vers `http://localhost:8000`
└── tsconfig.json        # Configuration TypeScript stricte
```

---

## 2. Fonctionnalités par Rôle

### 🔐 1. Authentification & Sécurité (`/views/auth/`)
- Connexion réelle sur `/auth/login` (sécurisée par Argon2id et rate-limiting 5 essais / 15 min côté backend).
- Gestion automatique de la session par cookie HttpOnly.
- Déconnexion effective via `/auth/logout`.

### 📱 2. Agent de Portail (`/views/agent/`)
- **Mode Hors Ligne natif** : Écoute en continu de `navigator.onLine`.
- **File d'attente locale sécurisée** : Les scans effectués hors connexion sont stockés dans le `localStorage`.
- **Synchronisation par lot** : Envoi au retour du réseau via `/agent/sync`. Tolérance totale aux coupures réseau : chaque passage possède un `event_id` UUID unique (idempotence). Les passages acceptés ou rejetés sont retirés de la file d'attente d'envoi.

### 🏫 3. Responsable d'Établissement (`/views/responsable/`)
- **Synthèse assistée par IA** : Affichage de la synthèse calculée par le backend avec les garde-fous stricts (aucun chiffre inventé, traçabilité du coût et origine `modele` ou `gabarit`).
- **Cartes métriques calculées** : Nombre de présents, retards au portail, sorties hors plage.
- **Gestion du cycle de vie des badges** : Émission et réémission immédiate invalidant l'ancien badge.
- **Consultation des anomalies** : Détection des `passage_manquant`, `hors_fenetre`, `double_scan`, etc.

### 👨‍👩‍👧 4. Espace Parent (`/views/parent/`)
- **Cloisonnement strict (anti-IDOR)** : Le parent ne voit que les élèves rattachés à son compte (rejet 404 du serveur en cas de tentative d'accès frauduleux).
- **Badge dynamique tournant** : Affichage d'un QR code signé renouvelé automatiquement toutes les 30 secondes (HMAC-SHA256, validité 60s), résistant à la copie par photographie.
- **Suivi des passages et anomalies** : Liste des passages validés et notification des anomalies de ses enfants.

---

## 3. Lancement en Développement

1. **Installer les dépendances** :
```bash
cd frontend
npm install
```

2. **Démarrer le serveur de développement** :
```bash
npm run dev
```

L'application est servie sur `http://localhost:5173`. Le proxy redirige automatiquement tous les appels `/api/*` vers le backend FastAPI (`http://localhost:8000`).

3. **Compiler pour la production** :
```bash
npm run build
```
Les fichiers statiques optimisés sont générés dans `frontend/dist/`.

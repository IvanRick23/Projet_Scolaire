# Guide de Montage Vidéo et Outils IA (100% Gratuits) — SchoolLogs

Ce guide détaille pas à pas la réalisation de votre vidéo de soutenance/démonstration technique avec **un seul appareil**, sans frais, en utilisant des outils d'intelligence artificielle gratuits ou en essai libre sans carte bancaire.

---

## 1. Outils IA Gratuits Sélectionnés

| Outil | Rôle dans la vidéo | Formule gratuite / Astuce |
|---|---|---|
| **Clipchamp** (intégré à Windows 11 ou navigateur) | Montage vidéo complet, assemblage, effets de zoom | **100% Gratuit**, export sans filigrane en 1080p Full HD. |
| **ElevenLabs** (`elevenlabs.io`) | Voix off professionnelle et naturelle par IA | **Gratuit** : 10 000 caractères par mois offert sans carte bancaire. Permet de générer toute la narration audio de la vidéo avec une voix impeccable. |
| **CapCut Web / Desktop** (`capcut.com`) | Sous-titres automatiques synchronisés et animations | **Gratuit** : Détection automatique des sous-titres en français avec style moderne en un clic. |
| **OBS Studio** (`obsproject.com`) | Enregistrement d'écran fluide en haute résolution | **Open source & 100% gratuit**. |

---

## 2. Déroulement Pratique avec 1 Seul Appareil (Écran Split ou 3 Onglets)

Comme vous n'avez qu'un seul appareil pour la démonstration, configurez votre navigateur :
- **Fenetre Gauche** : Terminal de l'Agent (`agent1`) sur `http://localhost:5173`.
- **Fenetre Droite - Onglet 1** : Espace Parent (`parentA`) en navigation privée avec le badge ouvert.
- **Fenetre Droite - Onglet 2** : Tableau de bord Responsable (`responsable1`).

---

## 3. Script Scène par Scène Détaillé (Durée : 3 à 4 minutes)

### Scène 1 : Introduction & Problématique (0:00 - 0:45)
- **Ce que l'on voit à l'écran** : Page d'accueil sobre de SchoolLogs, puis aperçu de l'architecture.
- **Texte voix off (ElevenLabs)** :
  > *"Dans les établissements primaires et maternelles, la sécurité des entrées et des sorties constitue une responsabilité critique. Les élèves de cet âge ne possédant pas de smartphone, la sécurisation des flux repose entièrement sur les parents et les agents de surveillance. SchoolLogs apporte une réponse concrète : un système d'émargement dynamique par badge QR infalsifiable, résilient aux pannes réseau et assisté par une IA transparente et vérifiable."*

### Scène 2 : Le Badge Dynamique Anti-Photographie (0:45 - 1:30)
- **Ce que l'on voit à l'écran** : Fenêtre de droite. Le parent `parentA` ouvre l'espace de son enfant `Kenfack Samuel`. Il clique sur « Badge de passage ». Le QR code s'affiche et le décompte tourne (30 secondes). En dessous, le code textuel de secours `PSG1.xxx...` est visible.
- **Texte voix off (ElevenLabs)** :
  > *"Pour éliminer le risque de photocopie ou de capture d'écran frauduleuse, SchoolLogs génère un badge signé cryptographiquement en HMAC-SHA256, renouvelé toutes les 60 secondes. Si l'objectif caméra du terminal d'accueil est sale ou indisponible, un code de secours textuel peut être saisi directement par l'agent."*

### Scène 3 : Borne de Scan & Tolérance Hors-Ligne (1:30 - 2:30)
- **Ce que l'on voit à l'écran** : Fenêtre de gauche. L'agent `agent1` saisit le code (ou active la caméra). Le passage est validé.
- **Démonstration de la panne** :
  1. Vous désactivez le Wi-Fi (ou passez le navigateur en mode « Offline » dans l'onglet Réseau des outils développeur).
  2. Vous effectuez 2 scans successifs : ils restent stockés localement sur le terminal (`2 scans en attente`).
  3. Vous réactivez la connexion.
  4. Vous cliquez sur **« Synchroniser »** : le serveur traite le lot de façon idempotente sans doublon, et corrige automatiquement le décalage d'horloge.
- **Texte voix off (ElevenLabs)** :
  > *"Sur le terrain, la connectivité est rarement infaillible. SchoolLogs intègre un mécanisme de synchronisation par lot autonome. Même sans réseau, l'agent continue d'enregistrer les passages dans sa file d'attente locale. Au retour de la connexion, le serveur valide le lot avec une garantie d'idempotence stricte : aucun doublon n'est possible, et les dérives d'horloge des terminaux sont instantanément recalculées."*

### Scène 4 : Tableau de Bord & Synthèse IA avec Garde-fous (2:30 - 3:15)
- **Ce que l'on voit à l'écran** : Bascule sur le compte `responsable1`. La synthèse IA du jour s'affiche pour la classe 6eA. Les métriques (présents, retards, anomalies) et les notifications instantanées sont visibles.
- **Texte voix off (ElevenLabs)** :
  > *"Côté administration, le responsable dispose d'une vision consolidée en temps réel. Une synthèse automatique évalue les présences et les anomalies. Contrairement aux approches naïves, l'intelligence artificielle est ici encadrée par des garde-fous stricts : tous les calculs sont réalisés par le code, et un validateur regex interdit formellement toute hallucination numérique. En l'absence de connectivité externe, un moteur déterministe prend le relais de manière transparente."*

### Scène 5 : Conclusion & Robustesse Technique (3:15 - 3:45)
- **Ce que l'on voit à l'écran** : Affichage du terminal avec les 14 tests unitaires au vert (`pytest tests/ -v`) et GitHub Actions CI validé.
- **Texte voix off (ElevenLabs)** :
  > *"Avec 14 tests automatisés couvrant la cryptographie, le cloisonnement des données personnelles et la résilience hors-ligne, SchoolLogs offre un niveau de fiabilité prêt pour la production."*

---

## 4. Étapes Pratiques pour Réaliser la Vidéo en 30 minutes

1. **Générer les audios** : Rendez-vous sur `elevenlabs.io` (créez un compte gratuit). Copiez-collez les textes des 5 scènes ci-dessus pour télécharger les fichiers MP3 correspondants.
2. **Filmer les manipulations** : Lancez OBS Studio (ou l'enregistreur d'écran Windows `Win + Alt + R`), et effectuez les actions décrites scène par scène.
3. **Assembler dans Clipchamp ou CapCut** :
   - Importez votre vidéo d'enregistrement et vos MP3 de voix off.
   - Ajustez la vitesse de la vidéo pour correspondre exactement à la voix off.
   - Cliquez sur **« Sous-titres automatiques »** dans CapCut pour ajouter des sous-titres dynamiques.
   - Exportez en 1080p MP4.

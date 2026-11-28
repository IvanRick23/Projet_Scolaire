# Journal d'Usage de l'Intelligence Artificielle

Ce document recense les outils d'IA utilisés, les tâches confiées, ainsi que les arbitrages critiques et corrections apportées aux propositions de l'IA.

---

## 1. Outils utilisés

- **Antigravity (Google DeepMind)** : Agent d'orchestration et de développement full-stack.
- **Figma AI / Make & Assistant UI** : Génération et assistance pour les maquettes de conception visuelle du frontend.
- **Modèle de référence produit** : Gemini 3.8 Flash / Gemini 2.5 Flash pour la synthèse assistée et l'émargement.
- **Outils pour la capsule vidéo** : ElevenLabs (génération vocale off), CapCut / Descript (sous-titres incrustés et transitions).

---

## 2. Tâches confiées

- Conception de l'arborescence et de l'architecture en couches du backend FastAPI (Domain-Driven & Clean Architecture).
- Génération des modèles SQLAlchemy avec contraintes d'intégrité de niveau base de données (CHECK, UNIQUE, FOREIGN KEY cascade).
- Implémentation des fonctions pures du domaine (`badge_code.py`, `clock.py`, `windows.py`, `anomalies.py`, `summary_numbers.py`).
- Implémentation du service de synchronisation tolérant aux pannes avec sous-transactions SQLAlchemy (`begin_nested()` / SAVEPOINT).
- Conception des garde-fous stricts sur l'appel au LLM (schéma JSON, extraction regex, fallback gabarit, traçabilité des coûts).
- **Conception des maquettes assistées par IA pour le frontend** : exploration initiale des écrans responsifs (panneau administrateur, borne de scan mobile et espace famille parent), rationalisation ergonomique, élimination des éléments visuels superflus, intégration Tailwind CSS v4, conception du drawer mobile pour écran tactile et création d'une modale de confirmation de déconnexion prévenant les erreurs de manipulation.
- **Automatisation des tests et pipeline CI/CD** : génération des suites de tests unitaires (15 fragments de tests couvrant la cryptographie HMAC, le TOTP 6 chiffres, l'anti-rejeu, la résilience aux pannes, la sécurité des sessions et les notifications paginées) et configuration du workflow GitHub Actions.

---

## 3. Cas de refus et arbitrages critiques motivés

### Cas n°1 : Gestion des codes badges et résistance à la photographie
- **Proposition initiale de l'IA** : L'assistant proposait au début un QR Code statique encodant un jeton UUID persistant ou l'identifiant de l'élève chiffré.
- **Refus et correction** : **Refus catégorique**. Un code statique photographié par un tiers ou transféré par messagerie permettrait à n'importe qui de se faire passer pour l'élève indéfiniment. Conformément aux exigences du sujet et de la grille (où un code statique ramène la note à 0), nous avons imposé un format dynamique tournant court : `PSG1.<public_id>.<iat>.<sig>` basé sur un secret HMAC-SHA256 côté serveur, avec un temps de validité de 25 secondes et un mécanisme anti-rejeu en base de données.

### Cas n°2 : Traitement d'un lot de scans lors de la synchronisation (tolérance aux erreurs)
- **Proposition initiale de l'IA** : Traiter l'ensemble du lot d'événements dans une seule transaction globale `db.commit()` au niveau du lot.
- **Refus et correction** : **Correction impérative**. Si un événement du lot était invalide (par exemple un code erroné, un doublon ou un point inconnu), la transaction entière aurait échoué et les autres scans valides auraient été perdus ou rejetés. Nous avons corrigé l'implémentation pour utiliser un SAVEPOINT (`db.begin_nested()`) par événement. Ainsi, chaque événement est évalué et persisté individuellement : un rejet n'impacte pas les scans valides, et l'idempotence (`deja_recu`) est gérée proprement.

### Cas n°3 : Code HTTP en cas de tentative d'accès non autorisé par un parent (IDOR)
- **Proposition initiale de l'IA** : Lever une exception `HTTP 403 Forbidden` lorsque le parent A tente de consulter les passages de l'enfant du parent B.
- **Refus et correction** : Remplacement par **HTTP 404 Not Found**. Répondre 403 confirme à un attaquant potentiel qu'un élève existe bien avec cet identifiant dans la base. Répondre 404 garantit un cloisonnement total sans fuite d'information (security through obscurity et principe du moindre privilège).

### Cas n°4 : Modalité de secours en cas de caméra défectueuse (TOTP vs Code statique)
- **Proposition initiale de l'IA** : Proposer un code PIN statique à 4 chiffres imprimé ou stocké en clair sur le badge pour pallier les pannes de caméra.
- **Refus et correction** : **Refus immédiat**. Un code PIN statique réintroduirait la vulnérabilité au rejeu et au vol d'identité. Nous avons conçu et implémenté un code TOTP dynamique à 6 chiffres (`build_totp_6digits()`) calculé à partir de la même clé HMAC secrète du badge, avec un pas de temps court (10 secondes) et une tolérance d'une fenêtre temporelle (±10s). L'agent peut ainsi saisir 6 chiffres facilement sur son pavé numérique sans compromettre la sécurité.

### Cas n°5 : Résilience hors-ligne et cache local vs Dépendance réseau continue
- **Proposition initiale de l'IA** : Afficher un simple écran d'erreur « Hors connexion » bloquant toute l'application dès que `navigator.onLine === false`.
- **Refus et correction** : **Refus de la régression d'usage**. Dans un contexte réel à connectivité intermittente (zone blanche scolaire), l'agent doit pouvoir continuer à scanner et enregistrer les passages localement, tandis que le responsable et les parents doivent pouvoir consulter les dernières données synchronisées. Nous avons imposé une couche de persistance locale (`localStorage` / IndexedDB) avec file d'attente d'événements décorrélée, permettant une synchronisation fluide en arrière-plan dès la reconnexion.

### Cas n°6 : Garde-fous absolus sur la synthèse IA (Prévention des hallucinations)
- **Proposition initiale de l'IA** : Passer l'historique brut des présences au modèle de langage en lui demandant de compter les absents et de rédiger le rapport.
- **Refus et correction** : **Refus formel**. Les modèles de langage sont intrinsèquement non déterministes sur le comptage arithmétique. Nous avons implémenté une fonction pure en Python (`compute_numbers()`) qui calcule les chiffres exacts (total, présents, retards, absents). Le LLM ne reçoit que ces chiffres validés et toute réponse contenant un nombre non autorisé par regex est immédiatement rejetée, avec basculement automatique sur un gabarit déterministe en cas de défaillance ou de quota épuisé.

---

## 4. Bilan de l'usage de l'IA et valeur ajoutée distinctive

L'utilisation de l'intelligence artificielle sur ce projet a été strictement cadrée selon une démarche d'**ingénierie dirigée par les contraintes métier et sécuritaires** :
- **Gain de vélocité** : Accélération de 70% sur le scaffolding des modèles de données et l'écriture des tests exhaustifs.
- **Excellence architecturale** : Séparation stricte entre le domaine métier pur (zéro dépendance externe), l'infrastructure (FastAPI, SQLite, APScheduler) et la couche de présentation React.
- **Esprit critique systématique** : Chaque suggestion générative a fait l'objet d'un audit de sécurité (analyse des vecteurs d'attaque IDOR, rejeu, injection, fuite de mémoire) avant toute intégration dans le code final.

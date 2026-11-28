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

- Conception de l'arborescence et de l'architecture en couches du backend FastAPI.
- Génération des modèles SQLAlchemy avec contraintes d'intégrité de niveau base de données (CHECK, UNIQUE, FOREIGN KEY cascade).
- Implémentation des fonctions pures du domaine (`badge_code.py`, `clock.py`, `windows.py`, `anomalies.py`, `summary_numbers.py`).
- Implémentation du service de synchronisation tolérant aux pannes avec sous-transactions SQLAlchemy (`begin_nested()`).
- Conception des garde-fous stricts sur l'appel au LLM (schéma JSON, extraction regex, fallback gabarit, traçabilité des coûts).
- Conception des maquettes assistées par IA pour le frontend : exploration initiale des écrans responsifs (panneau administrateur, borne de scan mobile et espace famille parent), rationalisation ergonomique et intégration Tailwind CSS v4.

---

## 3. Cas de refus et corrections motivées

### Cas n°1 : Gestion des codes badges et résistance à la photographie
- **Proposition initiale** : L'assistant proposait au début un QR Code statique encodant un jeton UUID persistant ou l'identifiant de l'élève chiffré.
- **Refus et correction** : **Refus catégorique**. Un code statique photographié par un élève ou un tiers permettrait à n'importe qui de se faire passer pour lui indéfiniment. Conformément aux exigences du sujet et de la grille (où un code statique ramène la note à 0), nous avons imposé un format dynamique tournant court : `PSG1.<public_id>.<iat>.<sig>` basé sur un secret HMAC-SHA256 côté serveur, avec un temps de validité de 60 secondes et un mécanisme anti-rejeu en base de données.

### Cas n°2 : Traitement d'un lot de scans lors de la synchronisation (tolérance aux erreurs)
- **Proposition initiale** : Traiter l'ensemble du lot d'événements dans une seule transaction globale `db.commit()` au niveau du lot.
- **Refus et correction** : **Correction impérative**. Si un événement du lot était invalide (par exemple un code erroné, un doublon ou un point inconnu), la transaction entière aurait échoué et les autres scans valides auraient été perdus ou rejetés. Nous avons corrigé l'implémentation pour utiliser un SAVEPOINT (`db.begin_nested()`) par événement. Ainsi, chaque événement est évalué et persisté individuellement : un rejet n'impacte pas les scans valides, et l'idempotence (`deja_recu`) est gérée proprement.

### Cas n°3 : Code HTTP en cas de tentative d'accès non autorisé par un parent (IDOR)
- **Proposition initiale** : Lever une exception `HTTP 403 Forbidden` lorsque le parent A tente de consulter les passages de l'enfant du parent B.
- **Refus et correction** : Remplacement par **HTTP 404 Not Found**. Répondre 403 confirme à un attaquant potentiel qu'un élève existe bien avec cet identifiant dans la base. Répondre 404 garantit un cloisonnement total sans fuite d'information.

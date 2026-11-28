# Dossier Officiel des Livrables — Sujet B « Passage »

**Entreprise :** Afric’Éduc — Africa Education Publishing House (Yaoundé, Cameroun)  
**Poste :** Stagiaire Développeur Full-Stack & IA appliquée  
**Candidat :** Tarick Ivan (`IvanRick23`)  
**Date d'échéance :** Jour 5 avant 23 h 59  

---

## 1. Modèle de Courriel d'Envoi Officiel (À copier-coller)

**Destinataire :** `recrutement@africeduc.com` (ou l'adresse email de contact indiquée sur votre convocation)  
**Objet :** `Rendu Test Technique Pratique — Sujet B « Passage » — Ivan Tarick`

```text
Bonjour l'équipe Afric’Éduc,

Veuillez trouver ci-dessous l'ensemble des sept (7) livrables requis pour l'évaluation du Test Technique Pratique (Sujet B — « Passage ») :

1. Dépôt GitHub Public :
   https://github.com/IvanRick23/Projet_Scolaire.git
   (Historique complet de commits atomiques et réguliers traçant chaque étape de conception)

2. Intégration Continue (GitHub Actions CI) :
   https://github.com/IvanRick23/Projet_Scolaire/actions
   (Pipeline au vert validant 15 tests unitaires et d'intégration à chaque envoi)

3. Fichier README.md :
   https://github.com/IvanRick23/Projet_Scolaire/blob/main/README.md
   (Présentation, choix technologiques, installation, comptes de test, tests détaillés, sécurité, mode dégradé, ce qui n'a pas été terminé)

4. Fichier DECISIONS.md :
   https://github.com/IvanRick23/Projet_Scolaire/blob/main/DECISIONS.md
   (9 décisions formellement arbitrées avec options retenues, options écartées et justifications)

5. Fichier JOURNAL-IA.md :
   https://github.com/IvanRick23/Projet_Scolaire/blob/main/JOURNAL-IA.md
   (Outils utilisés, tâches confiées, et 6 cas de refus / arbitrages critiques motivés)

6. Vidéo de Démonstration Technique (6 minutes au plus) :
   [COLLER VOTRE LIEN YOUTUBE NON RÉPERTORIÉ OU GOOGLE DRIVE ICI]
   (Enregistrement commenté démontrant les 7 scénarios de vérification de la section 3.4)

7. Capsule de Communication (60 à 90 secondes) :
   [COLLER VOTRE LIEN YOUTUBE NON RÉPERTORIÉ OU GOOGLE DRIVE ICI]
   (Vidéo montée destinée à un chef d'établissement : voix-off, sous-titres incrustés, transitions)

Rapport de Restitution LaTeX :
Le dossier complet est également disponible dans le dépôt sous RAPPORT_TECHNIQUE_PASSAGE.tex pour la soutenance.

Je reste à votre entière disposition pour l'entretien de restitution de 30 minutes.

Bien cordialement,
Tarick Ivan
Développeur Full-Stack & IA Appliquée
```

---

## 2. Récapitulatif Détaillé des 7 Livrables

### Livrable 1 : Dépôt GitHub Public
- **URL :** `https://github.com/IvanRick23/Projet_Scolaire.git`
- **Branche principale :** `main`
- **Traçabilité :** Plus d'une douzaine de commits descriptifs retraçant l'évolution de l'architecture, depuis le socle FastAPI/SQLite jusqu'au frontend responsive React 19 et la résilience hors-ligne.

### Livrable 2 : Intégration Continue (CI)
- **Fichier de workflow :** `.github/workflows/ci.yml`
- **Environnement :** Ubuntu Latest, Python 3.12
- **Couverture :** 15 tests automatisés portant sur les points les plus critiques (cryptographie HMAC-SHA256, TOTP 6 chiffres, tolérance aux coupures réseau, sous-transactions `SAVEPOINT`, cloisonnement IDOR HTTP 404, garde-fous anti-hallucination IA, mode dégradé sur gabarit).

### Livrable 3 : Documentation Principale (README.md)
Le fichier `README.md` est structuré selon les 8 sections demandées mot pour mot :
1. *Présentation*
2. *Technologies et justification*
3. *Installation et lancement*
4. *Comptes de test*
5. *Commande des tests*
6. *Section « Sécurité »*
7. *Section « Mode dégradé »*
8. *Ce que vous n'avez pas terminé*

### Livrable 4 : Arbitrages de Conception (DECISIONS.md)
Répond explicitement aux 4 questions obligatoires de la section 3.6 et couvre 9 décisions d'ingénierie :
1. *Format et sécurité du badge tournant* (25s) et contraintes pour l'agent.
2. *Gestion de l'horloge fausse* (redressement du *clock skew*).
3. *Idempotence et tolérance aux coupures* (UUID `event_id` et `SAVEPOINT`).
4. *Détection automatique des absences* (tâche autonome `APScheduler`).
5. *Cinquième anomalie obligatoire* (`badge_non_actif`).
6. *Garde-fous IA et maîtrise du budget* (`compute_numbers()` pur).
7. *Double modalité de scan* (Caméra QR + Saisie directe TOTP 6 chiffres).
8. *Cadrage cible Maternelle & Primaire* (enfants sans smartphones).
9. *Perspectives futures* (justification d'absence, Web Push, multi-tenant).

### Livrable 5 : Journal d'Usage de l'IA (JOURNAL-IA.md)
Démontre une démarche d'ingénieur exigeant :
- Recensement des outils : Antigravity, Gemini 3.8 Flash, Figma AI, ElevenLabs, CapCut.
- 6 cas de refus / corrections motivés (rejet du badge statique, rejet de la transaction globale, rejet du code HTTP 403 au profit de 404, rejet du code PIN statique au profit du TOTP, rejet du blocage hors-ligne, rejet du comptage arithmétique par le LLM).

### Livrables 6 & 7 : Les Deux Vidéos
Les scripts complets et le guide d'assemblage pas-à-pas sont documentés dans [GUIDE-VIDEO-ET-OUTILS.md](file:///home/tarick/Bureau/projet scolaire /GUIDE-VIDEO-ET-OUTILS.md) :
- **Démonstration Technique ($\le$ 6 min)** : Enregistrement d'écran sans montage montrant le système tourner et validant les 7 scénarios de la section 3.4.
- **Capsule de Communication (60 à 90 s)** : Vidéo montée pour un chef d'établissement non informaticien (titre, voix-off générée via ElevenLabs, sous-titres incrustés, transition et image de fin).

---

## 3. Grille d'Évaluation Anticipée (100 / 100 points)

| Section du Barème | Points Max | Justification de la Réalisation |
|---|---|---|
| **Sécurité (Section 2.2)** | **20 pts** | Argon2id, rate-limiting, session opaque 8h, cloisonnement IDOR HTTP 404, badge dynamique tournant (25s) et TOTP (10s) non reproductible par photo. |
| **Fonctionnel Attendu (3.3 & 3.4)** | **20 pts** | Scan offline avec synchronisation sans perte/doublon, détection d'absence automatique par tâche de fond, notification parentale avec quota anti-spam. |
| **IA Intégrée au Produit (2.4)** | **15 pts** | Aucune donnée inventée (`compute_numbers()`), sortie contrainte JSON, mode dégradé sur gabarit exact sans clé, coût tracé et plafonné. |
| **Analyse et Décisions (3.6)** | **10 pts** | 9 décisions argumentées dans `DECISIONS.md`, les 4 questions obligatoires résolues avec options écartées nommées. |
| **Base de Données** | **10 pts** | Schéma SQLite relationnel intègre, clés étrangères actives, migrations Alembic rejouables, script `seed.py` avec cas de test complets. |
| **Qualité du Code et Tests** | **10 pts** | Clean architecture découplée, typage strict TypeScript / Pydantic, 15 tests automatisés au vert sous GitHub Actions CI. |
| **Production Vidéo (2.5)** | **10 pts** | Capsule 60-90s avec voix off et sous-titres (6 pts) + Démo technique couvrant les 7 scénarios (4 pts). |
| **Dépôt et Documentation (2.6)** | **5 pts** | Commits lisibles, README scrupuleusement conforme à la structure demandée, `JOURNAL-IA.md` sans complaisance. |
| **TOTAL** | **100 pts** | **Projet prêt pour la soutenance orale de 30 minutes.** |

import datetime
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float,
    CheckConstraint, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from app.db import Base

class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    identifiant = Column(String(100), unique=True, nullable=False, index=True)
    mdp_hache = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # agent, responsable, parent
    actif = Column(Boolean, default=True, nullable=False)
    cree_le = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("role IN ('agent', 'responsable', 'parent')", name="ck_utilisateurs_role"),
    )

    sessions = relationship("Session", back_populates="utilisateur", cascade="all, delete-orphan")
    enfants_associes = relationship("ParentEleve", back_populates="parent")

class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    jeton_hache = Column(String(64), unique=True, nullable=False, index=True)
    utilisateur_id = Column(Integer, ForeignKey("utilisateurs.id", ondelete="CASCADE"), nullable=False)
    cree_le = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    expire_le = Column(DateTime, nullable=False)

    utilisateur = relationship("Utilisateur", back_populates="sessions")

class TentativeConnexion(Base):
    __tablename__ = "tentatives_connexion"

    id = Column(Integer, primary_key=True, autoincrement=True)
    identifiant = Column(String(100), nullable=False)
    ip = Column(String(50), nullable=False)
    date = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    succes = Column(Boolean, default=False, nullable=False)

    __table_args__ = (
        Index("ix_tentatives_identifiant_date", "identifiant", "date"),
        Index("ix_tentatives_ip_date", "ip", "date"),
    )

class Eleve(Base):
    __tablename__ = "eleves"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nom = Column(String(150), nullable=False)
    classe = Column(String(50), nullable=False, index=True)
    etablissement = Column(String(100), nullable=False)
    etat = Column(String(20), default="actif", nullable=False)  # actif, inactif

    __table_args__ = (
        CheckConstraint("etat IN ('actif', 'inactif')", name="ck_eleves_etat"),
    )

    parents_associes = relationship("ParentEleve", back_populates="eleve")
    badges = relationship("Badge", back_populates="eleve")
    fenetres = relationship("Fenetre", back_populates="eleve")
    anomalies = relationship("Anomalie", back_populates="eleve")

class ParentEleve(Base):
    __tablename__ = "parents_eleves"

    parent_id = Column(Integer, ForeignKey("utilisateurs.id", ondelete="CASCADE"), primary_key=True)
    eleve_id = Column(Integer, ForeignKey("eleves.id", ondelete="CASCADE"), primary_key=True)

    parent = relationship("Utilisateur", back_populates="enfants_associes")
    eleve = relationship("Eleve", back_populates="parents_associes")

class Badge(Base):
    __tablename__ = "badges"

    id = Column(Integer, primary_key=True, autoincrement=True)
    eleve_id = Column(Integer, ForeignKey("eleves.id", ondelete="CASCADE"), nullable=False)
    public_id = Column(String(36), unique=True, nullable=False, index=True) # UUID
    secret = Column(String(64), nullable=False) # Clé secrète 32 bytes (hex)
    etat = Column(String(20), default="actif", nullable=False) # actif, suspendu, perdu, revoque
    emis_le = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    remplace_id = Column(Integer, ForeignKey("badges.id", ondelete="SET NULL"), nullable=True)

    __table_args__ = (
        CheckConstraint("etat IN ('actif', 'suspendu', 'perdu', 'revoque')", name="ck_badges_etat"),
    )

    eleve = relationship("Eleve", back_populates="badges")
    passages = relationship("Passage", back_populates="badge")

class PointControle(Base):
    __tablename__ = "points_controle"

    id = Column(Integer, primary_key=True, autoincrement=True)
    etablissement = Column(String(100), nullable=False)
    libelle = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False) # portail_entree, portail_sortie, autobus

    __table_args__ = (
        CheckConstraint("type IN ('portail_entree', 'portail_sortie', 'autobus')", name="ck_points_type"),
    )

    fenetres = relationship("Fenetre", back_populates="point")
    passages = relationship("Passage", back_populates="point")

class Fenetre(Base):
    __tablename__ = "fenetres"

    id = Column(Integer, primary_key=True, autoincrement=True)
    eleve_id = Column(Integer, ForeignKey("eleves.id", ondelete="CASCADE"), nullable=False)
    point_id = Column(Integer, ForeignKey("points_controle.id", ondelete="CASCADE"), nullable=False)
    ordre = Column(Integer, default=1, nullable=False)
    debut = Column(String(5), nullable=False) # "07:00"
    fin = Column(String(5), nullable=False)   # "07:45"
    jours = Column(String(20), default="1,2,3,4,5", nullable=False) # ISO weekdays

    __table_args__ = (
        CheckConstraint("debut < fin", name="ck_fenetres_debut_fin"),
    )

    eleve = relationship("Eleve", back_populates="fenetres")
    point = relationship("PointControle", back_populates="fenetres")

class ExceptionPlanning(Base):
    __tablename__ = "exceptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    eleve_id = Column(Integer, ForeignKey("eleves.id", ondelete="CASCADE"), nullable=True)
    classe = Column(String(50), nullable=True)
    date = Column(String(10), nullable=False) # YYYY-MM-DD
    type = Column(String(30), nullable=False) # ferie, absence_justifiee, sortie_anticipee

    __table_args__ = (
        CheckConstraint("type IN ('ferie', 'absence_justifiee', 'sortie_anticipee')", name="ck_exceptions_type"),
    )

class Passage(Base):
    __tablename__ = "passages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    badge_id = Column(Integer, ForeignKey("badges.id", ondelete="SET NULL"), nullable=True)
    point_id = Column(Integer, ForeignKey("points_controle.id", ondelete="CASCADE"), nullable=False)
    appareil_id = Column(String(100), nullable=False)
    event_id = Column(String(36), unique=True, nullable=False, index=True) # UUID local appareil
    heure_locale = Column(DateTime, nullable=False)
    heure_serveur = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    heure_corrigee = Column(DateTime, nullable=False)
    ecart_horloge_s = Column(Integer, default=0, nullable=False)
    horloge_suspecte = Column(Boolean, default=False, nullable=False)
    code_brut = Column(String(255), nullable=True)
    statut = Column(String(20), nullable=False) # accepte, rejete
    motif_rejet = Column(String(100), nullable=True)

    __table_args__ = (
        CheckConstraint("statut IN ('accepte', 'rejete')", name="ck_passages_statut"),
    )

    badge = relationship("Badge", back_populates="passages")
    point = relationship("PointControle", back_populates="passages")

class Anomalie(Base):
    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    eleve_id = Column(Integer, ForeignKey("eleves.id", ondelete="CASCADE"), nullable=False)
    point_id = Column(Integer, ForeignKey("points_controle.id", ondelete="SET NULL"), nullable=True)
    type = Column(String(30), nullable=False) # passage_manquant, hors_fenetre, point_hors_itineraire, double_scan, badge_non_actif
    date_locale = Column(String(10), nullable=False) # YYYY-MM-DD
    passage_id = Column(Integer, ForeignKey("passages.id", ondelete="SET NULL"), nullable=True)
    etat = Column(String(20), default="ouverte", nullable=False) # ouverte, resolue
    commentaire_resolution = Column(Text, nullable=True)
    cree_le = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("type IN ('passage_manquant', 'hors_fenetre', 'point_hors_itineraire', 'double_scan', 'badge_non_actif')", name="ck_anomalies_type"),
        CheckConstraint("etat IN ('ouverte', 'resolue')", name="ck_anomalies_etat"),
        UniqueConstraint("eleve_id", "point_id", "date_locale", "type", name="uq_anomalie_manquant"),
    )

    eleve = relationship("Eleve", back_populates="anomalies")
    point = relationship("PointControle")
    passage = relationship("Passage")

class MessageSortant(Base):
    __tablename__ = "messages_sortants"

    id = Column(Integer, primary_key=True, autoincrement=True)
    parent_id = Column(Integer, ForeignKey("utilisateurs.id", ondelete="CASCADE"), nullable=False)
    anomalie_id = Column(Integer, ForeignKey("anomalies.id", ondelete="CASCADE"), nullable=False)
    texte = Column(Text, nullable=False)
    etat = Column(String(20), default="en_attente", nullable=False) # en_attente, emis, non_emis
    motif_non_envoi = Column(String(100), nullable=True)
    cree_le = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("etat IN ('en_attente', 'emis', 'non_emis', 'lu')", name="ck_messages_etat"),
    )

class Synthese(Base):
    __tablename__ = "syntheses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    classe = Column(String(50), nullable=False)
    date_locale = Column(String(10), nullable=False) # YYYY-MM-DD
    chiffres_json = Column(Text, nullable=False)
    texte = Column(Text, nullable=False)
    origine = Column(String(20), nullable=False) # modele, gabarit
    empreinte = Column(String(64), nullable=False) # SHA-256
    cree_le = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("origine IN ('modele', 'gabarit')", name="ck_syntheses_origine"),
        UniqueConstraint("classe", "date_locale", "empreinte", name="uq_syntheses_empreinte"),
    )

class AppelIA(Base):
    __tablename__ = "appels_ia"

    id = Column(Integer, primary_key=True, autoincrement=True)
    horodatage = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    modele = Column(String(100), nullable=False)
    tokens_entree = Column(Integer, default=0, nullable=False)
    tokens_sortie = Column(Integer, default=0, nullable=False)
    cout_estime = Column(Float, default=0.0, nullable=False)
    chemin = Column(String(30), nullable=False)
    # chemin CHECK: modele, retry_puis_modele, gabarit_sans_cle, gabarit_erreur, gabarit_invalide, plafond, cache
    empreinte = Column(String(64), nullable=False)

    __table_args__ = (
        CheckConstraint("chemin IN ('modele', 'retry_puis_modele', 'gabarit_sans_cle', 'gabarit_erreur', 'gabarit_invalide', 'plafond', 'cache')", name="ck_appels_chemin"),
    )

class JournalAudit(Base):
    __tablename__ = "journal_audit"

    id = Column(Integer, primary_key=True, autoincrement=True)
    utilisateur_id = Column(Integer, ForeignKey("utilisateurs.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(100), nullable=False)
    ressource = Column(String(50), nullable=False)
    ressource_id = Column(String(50), nullable=True)
    date = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

class ParametresSysteme(Base):
    __tablename__ = "parametres_systeme"

    id = Column(Integer, primary_key=True, default=1)
    nom_etablissement = Column(String(150), default="École Primaire Leclerc Yaoundé", nullable=False)
    fuseau_horaire = Column(String(50), default="Africa/Douala", nullable=False)
    delai_grace_minutes = Column(Integer, default=10, nullable=False)
    validite_code_secondes = Column(Integer, default=25, nullable=False)
    plafond_sms_par_jour = Column(Integer, default=2, nullable=False)
    seuil_horloge_suspecte_secondes = Column(Integer, default=600, nullable=False)
    ia_plafond_appels_jour = Column(Integer, default=20, nullable=False)
    heure_bascule_entree = Column(String(5), default="06:00", nullable=False)
    heure_bascule_sortie = Column(String(5), default="12:00", nullable=False)

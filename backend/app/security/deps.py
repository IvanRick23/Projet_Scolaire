from typing import Callable
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.db import get_db
from app.security.sessions import get_user_from_token
from app.models.entities import Utilisateur, Eleve, ParentEleve

def get_current_user(request: Request, db: Session = Depends(get_db)) -> Utilisateur:
    token = request.cookies.get("session_token")
    if not token:
        # Permettre aussi Authorization Bearer pour les clients API ou tests
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[len("Bearer "):].strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"erreur": {"code": "non_authentifie", "message": "Session absente ou expirée."}}
        )
    
    user = get_user_from_token(db, token)
    if not user or not user.actif:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"erreur": {"code": "non_authentifie", "message": "Session absente ou expirée."}}
        )
    return user

def require_role(*roles: str) -> Callable:
    def role_checker(user: Utilisateur = Depends(get_current_user)) -> Utilisateur:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"erreur": {"code": "acces_interdit", "message": "Permissions insuffisantes."}}
            )
        return user
    return role_checker

def get_owned_student(eleve_id: int, user: Utilisateur = Depends(get_current_user), db: Session = Depends(get_db)) -> Eleve:
    """
    Cloisonnement strict :
    - Un parent ne peut accéder qu'aux élèves rattachés dans parents_eleves. Sinon 404.
    - Le responsable a accès aux élèves.
    - L'agent n'a aucun accès aux fiches élèves.
    """
    if user.role == "responsable":
        eleve = db.query(Eleve).filter(Eleve.id == eleve_id).first()
        if not eleve:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"erreur": {"code": "non_trouve", "message": "Élève introuvable."}}
            )
        return eleve

    if user.role == "parent":
        # Vérification stricte d'association
        association = db.query(ParentEleve).filter(
            ParentEleve.parent_id == user.id,
            ParentEleve.eleve_id == eleve_id
        ).first()
        if not association:
            # Renvoyer 404 (et non 403) pour ne pas révéler l'existence
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"erreur": {"code": "non_trouve", "message": "Élève introuvable."}}
            )
        return association.eleve

    # Tout autre rôle -> 404
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"erreur": {"code": "non_trouve", "message": "Élève introuvable."}}
    )

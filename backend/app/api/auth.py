from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.entities import Utilisateur
from app.security.passwords import verify_password, hash_password
from app.security.sessions import create_session, delete_session
from app.security.ratelimit import is_rate_limited, record_attempt
from app.security.deps import get_current_user
from app.api.schemas import LoginRequest, UtilisateurResponse

router = APIRouter(prefix="", tags=["Authentification"])

# Hash factice pour égaliser le temps de réponse même si l'identifiant n'existe pas
DUMMY_HASH = hash_password("MotDePasseFacticePourTiming123!")

@router.post("/auth/login")
def login(creds: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "127.0.0.1"

    # 1. Vérification du rate limiting
    if is_rate_limited(db, creds.identifiant, ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"erreur": {"code": "trop_de_tentatives", "message": "Trop de tentatives de connexion. Réessayez dans 15 minutes."}}
        )

    # 2. Recherche de l'utilisateur
    user = db.query(Utilisateur).filter(Utilisateur.identifiant == creds.identifiant).first()

    # 3. Vérification mot de passe avec timing constant
    if user:
        valide = verify_password(creds.mot_de_passe, user.mdp_hache) and user.actif
    else:
        # On vérifie quand même un faux hash pour que le temps de calcul soit identique
        verify_password(creds.mot_de_passe, DUMMY_HASH)
        valide = False

    # 4. Enregistrement de la tentative
    record_attempt(db, creds.identifiant, ip, succes=valide)

    if not valide:
        # Message d'erreur unique
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"erreur": {"code": "identifiants_invalides", "message": "Identifiant ou mot de passe incorrect."}}
        )

    # 5. Création de session
    token = create_session(db, user.id)
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=False # True en production HTTPS
    )

    return {"message": "Connexion réussie", "session_token": token, "user": {"id": user.id, "identifiant": user.identifiant, "role": user.role}}

@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get("session_token")
    if token:
        delete_session(db, token)
    response.delete_cookie("session_token")
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/moi", response_model=UtilisateurResponse)
def get_moi(user: Utilisateur = Depends(get_current_user)):
    return user

import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from app.models.entities import Session as SessionModel, Utilisateur
from app.config import settings

def generate_session_token() -> str:
    return secrets.token_urlsafe(32)

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def create_session(db: Session, utilisateur_id: int) -> str:
    token = generate_session_token()
    token_h = hash_token(token)
    expire_le = datetime.utcnow() + timedelta(hours=settings.SESSION_TTL_HOURS)
    
    sess = SessionModel(
        jeton_hache=token_h,
        utilisateur_id=utilisateur_id,
        expire_le=expire_le
    )
    db.add(sess)
    db.commit()
    return token

def get_user_from_token(db: Session, token: str) -> Optional[Utilisateur]:
    if not token:
        return None
    token_h = hash_token(token)
    sess = db.query(SessionModel).filter(SessionModel.jeton_hache == token_h).first()
    if not sess:
        return None
    if sess.expire_le < datetime.utcnow():
        # Session expirée -> supprimer
        db.delete(sess)
        db.commit()
        return None
    return sess.utilisateur

def delete_session(db: Session, token: str) -> bool:
    if not token:
        return False
    token_h = hash_token(token)
    sess = db.query(SessionModel).filter(SessionModel.jeton_hache == token_h).first()
    if sess:
        db.delete(sess)
        db.commit()
        return True
    return False

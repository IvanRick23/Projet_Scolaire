from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=1)

def hash_password(password: str) -> str:
    """
    Hache le mot de passe avec Argon2id.
    Exige une longueur minimale de 8 caractères.
    """
    if len(password) < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
    return ph.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Vérifie le mot de passe haché.
    """
    try:
        return ph.verify(hashed_password, plain_password)
    except (VerifyMismatchError, Exception):
        return False

import hmac
import hashlib
import base64
from typing import Tuple

def base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")

def base64url_decode(data: str) -> bytes:
    padding = '=' * (4 - len(data) % 4) if len(data) % 4 != 0 else ''
    return base64.urlsafe_b64decode(data + padding)

def build_code(public_id: str, secret: str, iat: int) -> str:
    """
    Construit le code tournant signé :
    Format : PSG1.<public_id>.<iat>.<sig>
    sig = base64url(HMAC_SHA256(secret, f"{public_id}.{iat}"))
    Ne contient AUCUNE information nominative de l'élève.
    """
    message = f"{public_id}.{iat}".encode("utf-8")
    secret_bytes = bytes.fromhex(secret) if len(secret) == 64 else secret.encode("utf-8")
    sig_raw = hmac.new(secret_bytes, message, hashlib.sha256).digest()
    sig = base64url_encode(sig_raw)
    return f"PSG1.{public_id}.{iat}.{sig}"

def parse_code(code: str) -> Tuple[str, int, str]:
    """
    Découpe et valide le format du code.
    Lève ValueError("code_illisible") en cas d'échec.
    """
    if not code or not isinstance(code, str):
        raise ValueError("code_illisible")
    parts = code.strip().split(".")
    if len(parts) != 4 or parts[0] != "PSG1":
        raise ValueError("code_illisible")
    public_id = parts[1]
    try:
        iat = int(parts[2])
    except ValueError:
        raise ValueError("code_illisible")
    sig = parts[3]
    if not public_id or not sig:
        raise ValueError("code_illisible")
    return public_id, iat, sig

def verify_signature(code: str, secret: str) -> bool:
    """
    Vérifie la signature HMAC avec hmac.compare_digest pour éviter les attaques temporelles.
    """
    try:
        public_id, iat, sig = parse_code(code)
    except ValueError:
        return False
    message = f"{public_id}.{iat}".encode("utf-8")
    secret_bytes = bytes.fromhex(secret) if len(secret) == 64 else secret.encode("utf-8")
    expected_sig = base64url_encode(hmac.new(secret_bytes, message, hashlib.sha256).digest())
    return hmac.compare_digest(sig, expected_sig)

def check_freshness(iat: int, corrected_timestamp: int, validity_seconds: int = 60) -> bool:
    """
    Vérifie si le code n'a pas expiré et n'est pas antidaté de manière anormale.
    abs(corrected_time - iat) <= validity_seconds
    """
    return abs(corrected_timestamp - iat) <= validity_seconds

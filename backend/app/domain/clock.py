from datetime import datetime, timezone

def compute_skew(server_now: datetime, device_time_at_send: datetime) -> int:
    """
    Calcule l'écart d'horloge en secondes entre le serveur et l'appareil.
    skew = server_now - device_time_at_send
    """
    if server_now.tzinfo is None:
        server_now = server_now.replace(tzinfo=timezone.utc)
    if device_time_at_send.tzinfo is None:
        device_time_at_send = device_time_at_send.replace(tzinfo=timezone.utc)
    
    return int((server_now - device_time_at_send).total_seconds())

def correct(local_time: datetime, skew: int) -> datetime:
    """
    Corrige l'heure locale enregistrée par l'appareil en lui ajoutant l'écart d'horloge.
    heure_corrigee = local_time + skew
    Conserve les timestamps sans fuseau pour l'enregistrement SQLite en UTC.
    """
    from datetime import timedelta
    corrected = local_time + timedelta(seconds=skew)
    return corrected

def is_suspect(skew: int, seuil_secondes: int = 600) -> bool:
    """
    Détermine si l'horloge de l'appareil est suspecte (écart >= seuil, par défaut 10 minutes = 600s).
    """
    return abs(skew) >= seuil_secondes

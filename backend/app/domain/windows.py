from datetime import datetime, time
from zoneinfo import ZoneInfo

def to_school_local(utc_dt: datetime, tz_name: str = "Africa/Douala") -> datetime:
    if utc_dt.tzinfo is None:
        from datetime import timezone
        utc_dt = utc_dt.replace(tzinfo=timezone.utc)
    tz = ZoneInfo(tz_name)
    return utc_dt.astimezone(tz)

def local_date_str(utc_dt: datetime, tz_name: str = "Africa/Douala") -> str:
    loc = to_school_local(utc_dt, tz_name)
    return loc.strftime("%Y-%m-%d")

def local_time_str(utc_dt: datetime, tz_name: str = "Africa/Douala") -> str:
    loc = to_school_local(utc_dt, tz_name)
    return loc.strftime("%H:%M")

def applies_today(jours_csv: str, target_date_local: datetime) -> bool:
    """
    Vérifie si la fenêtre s'applique le jour de la semaine (1 = Lundi, 7 = Dimanche).
    """
    weekday = target_date_local.isoweekday() # 1 to 7
    jours = [int(j.strip()) for j in jours_csv.split(",") if j.strip().isdigit()]
    return weekday in jours

def parse_time_hhmm(hhmm: str) -> time:
    h, m = map(int, hhmm.split(":"))
    return time(hour=h, minute=m)

def in_window(debut_str: str, fin_str: str, corrected_utc: datetime, tz_name: str = "Africa/Douala") -> bool:
    """
    Vérifie si l'heure corrigée tombe dans la fenêtre horaire [debut, fin].
    """
    local_dt = to_school_local(corrected_utc, tz_name)
    local_t = local_dt.time()
    debut = parse_time_hhmm(debut_str)
    fin = parse_time_hhmm(fin_str)
    return debut <= local_t <= fin

def window_closed(fin_str: str, target_date_str: str, now_utc: datetime, tz_name: str = "Africa/Douala", grace_min: int = 10) -> bool:
    """
    Vérifie si la fenêtre pour la date donnée est close, en incluant le délai de grâce.
    """
    now_local = to_school_local(now_utc, tz_name)
    today_str = now_local.strftime("%Y-%m-%d")
    
    # Si la date cible est dans le passé strict (jours précédents), elle est déjà close
    if target_date_str < today_str:
        return True
    if target_date_str > today_str:
        return False
        
    # Même jour : on compare avec fin + grace_min
    from datetime import timedelta
    fin_t = parse_time_hhmm(fin_str)
    closing_datetime = datetime.combine(now_local.date(), fin_t, tzinfo=ZoneInfo(tz_name)) + timedelta(minutes=grace_min)
    return now_local >= closing_datetime

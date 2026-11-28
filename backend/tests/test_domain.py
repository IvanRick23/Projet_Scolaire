import pytest
from datetime import datetime, timezone
from app.domain.badge_code import (
    build_code, parse_code, verify_signature, check_freshness,
    build_totp_6digits, verify_totp_6digits
)
from app.domain.clock import compute_skew, correct, is_suspect
from app.domain.windows import applies_today, in_window, window_closed
from app.domain.anomalies import evaluate_passage_anomalies
from app.domain.summary_numbers import compute_numbers

def test_badge_code_generation_and_verification():
    secret = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    public_id = "550e8400-e29b-41d4-a716-446655440000"
    iat = 1700000000

    code = build_code(public_id, secret, iat)
    assert code.startswith("PSG1.")
    parsed_id, parsed_iat, sig = parse_code(code)
    assert parsed_id == public_id
    assert parsed_iat == iat
    assert verify_signature(code, secret) is True
    # Faux secret
    assert verify_signature(code, "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff") is False

def test_totp_6digits_generation_and_verification():
    secret = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    ts = 1700000000
    code_6d = build_totp_6digits(secret, ts, time_step=10)
    assert len(code_6d) == 6
    assert code_6d.isdigit()

    # Valide dans le time_step (10s)
    assert verify_totp_6digits(code_6d, secret, ts + 4, time_step=10, window=1) is True
    # Invalide avec un mauvais secret
    assert verify_totp_6digits(code_6d, "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff", ts, time_step=10) is False

def test_badge_code_freshness():
    iat = 1700000000
    assert check_freshness(iat, 1700000015, validity_seconds=25) is True
    assert check_freshness(iat, 1700000035, validity_seconds=25) is False
    assert check_freshness(iat, 1699999930, validity_seconds=25) is False

def test_clock_skew_and_correction():
    server_now = datetime(2026, 11, 28, 12, 0, 0, tzinfo=timezone.utc)
    device_send = datetime(2026, 11, 28, 10, 0, 0, tzinfo=timezone.utc) # 2 heures de retard
    
    skew = compute_skew(server_now, device_send)
    assert skew == 7200 # 2 heures = 7200s
    assert is_suspect(skew, seuil_secondes=600) is True

    local_scan = datetime(2026, 11, 28, 10, 15, 0)
    corrected = correct(local_scan, skew)
    assert corrected == datetime(2026, 11, 28, 12, 15, 0)

def test_windows():
    # Samedi 28 nov 2026 -> weekday = 6
    dt_samedi = datetime(2026, 11, 28, 10, 0, 0, tzinfo=timezone.utc)
    assert applies_today("1,2,3,4,5", dt_samedi) is False
    assert applies_today("1,2,3,4,5,6", dt_samedi) is True

    # Douala est UTC+1
    # UTC 06:15 -> Douala 07:15
    utc_in = datetime(2026, 11, 28, 6, 15, 0, tzinfo=timezone.utc)
    assert in_window("07:00", "07:45", utc_in, tz_name="Africa/Douala") is True

    # UTC 06:50 -> Douala 07:50 (hors fenêtre 07:00 - 07:45)
    utc_out = datetime(2026, 11, 28, 6, 50, 0, tzinfo=timezone.utc)
    assert in_window("07:00", "07:45", utc_out, tz_name="Africa/Douala") is False

def test_summary_numbers_pure_calculation():
    eleves = [{"id": 1, "nom": "A"}, {"id": 2, "nom": "B"}]
    # UTC 06:15 -> Douala 07:15 (dans 07:00 - 07:45 donc à l'heure)
    passages = [
        {"eleve_id": 1, "point_id": 10, "heure_corrigee": datetime(2026, 11, 28, 6, 15, 0, tzinfo=timezone.utc)}
    ]
    fenetres = [
        {"eleve_id": 1, "point_id": 10, "debut": "07:00", "fin": "07:45"}
    ]
    points = {10: {"id": 10, "type": "portail_entree"}}
    numbers = compute_numbers("6eA", "2026-11-28", eleves, passages, fenetres, [], points)
    assert numbers["presents"] == 1
    assert numbers["eleves_total"] == 2
    assert numbers["retards_portail"] == 0

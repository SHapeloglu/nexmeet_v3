"""CSP connect-src: WebSocket adresleri açıkça yazılır (iOS 15.3 ve öncesi 'self'i wss ile eşleştirmez)."""
from starlette.testclient import TestClient

import main


def test_ws_kaynaklari_originlerden_uretilir():
    """https→wss, http→ws; port korunur, tekrarlar atılır."""
    sonuc = main._csp_ws_kaynaklari(
        ["https://ornek.com", "http://localhost:8000", "https://ornek.com/"])
    assert sonuc == b"wss://ornek.com ws://localhost:8000"


def test_ws_kaynaklari_gecersiz_degeri_atlar():
    """Başlığı bozabilecek veya joker değerler CSP'ye girmez."""
    assert main._csp_ws_kaynaklari(["*", "https://a.com; script-src *", "ftp://a.com", ""]) == b""


def test_yanit_basliginda_ws_adresi_var():
    """Canlı yanıttaki connect-src, izinli origin'lerin WebSocket karşılığını içerir."""
    csp = TestClient(main.app).get("/giris").headers["content-security-policy"]
    connect = next(p.strip() for p in csp.split(";") if p.strip().startswith("connect-src"))
    beklenen = main._csp_ws_kaynaklari(main.ALLOWED_ORIGINS).decode()
    assert beklenen and connect == f"connect-src 'self' {beklenen}"

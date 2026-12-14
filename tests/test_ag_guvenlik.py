"""Ağ ve yükleme güvenliği testleri: gerçek istemci IP'si, log maskeleme, güvenlik başlıkları, yükleme sınırları."""
import logging

import pytest
from starlette.requests import Request

from test_kontrol_yukleme import _join, _oturum_ac, _yukle, istemci  # noqa: F401  (fixture yeniden kullanılır)


def _istek(xff=None, istemci_adresi="172.18.0.1"):
    """Verilen X-Forwarded-For başlığıyla sahte bir Starlette isteği üretir."""
    basliklar = [(b"x-forwarded-for", xff.encode())] if xff is not None else []
    return Request({"type": "http", "headers": basliklar, "client": (istemci_adresi, 1234),
                    "method": "GET", "path": "/", "query_string": b""})


# ─── Gerçek istemci IP'si ────────────────────────────────────────────────────

def test_istemci_ip_sagdan_ilk_adres(monkeypatch):
    """Başlığa istemcinin soldan eklediği sahte adresler yok sayılır; nginx'in sağdan eklediği gerçek adres alınır."""
    import auth
    monkeypatch.delenv("TRUSTED_PROXY_HOPS", raising=False)
    assert auth.istemci_ip(_istek("6.6.6.6, 9.9.9.9, 203.0.113.7")) == "203.0.113.7"
    assert auth.istemci_ip(_istek("203.0.113.7")) == "203.0.113.7"


def test_istemci_ip_basliksiz_ya_da_bozuk(monkeypatch):
    """Başlık yoksa ya da geçersiz IP içeriyorsa doğrudan bağlantı adresine düşer."""
    import auth
    monkeypatch.delenv("TRUSTED_PROXY_HOPS", raising=False)
    assert auth.istemci_ip(_istek(None)) == "172.18.0.1"
    assert auth.istemci_ip(_istek("saldiri; DROP")) == "172.18.0.1"
    assert auth.istemci_ip(_istek("2001:db8::1")) == "2001:db8::1"


def test_istemci_ip_vekil_sayisi(monkeypatch):
    """TRUSTED_PROXY_HOPS=2 sağdan ikinci adresi, 0 vekilsiz kurulumda başlığı değil bağlantı adresini kullanır."""
    import auth
    monkeypatch.setenv("TRUSTED_PROXY_HOPS", "2")
    assert auth.istemci_ip(_istek("6.6.6.6, 203.0.113.7, 10.0.0.2")) == "203.0.113.7"
    monkeypatch.setenv("TRUSTED_PROXY_HOPS", "0")
    assert auth.istemci_ip(_istek("6.6.6.6")) == "172.18.0.1"
    monkeypatch.setenv("TRUSTED_PROXY_HOPS", "abc")
    assert auth.istemci_ip(_istek("6.6.6.6, 203.0.113.7")) == "203.0.113.7"


def test_hiz_siniri_sahte_xff_ile_asilamaz(istemci):
    """Her istekte soldaki sahte XFF adresi değişse bile gerçek (sağdaki) adres aynı olduğundan hız sınırı devreye girer."""
    kodlar = []
    for i in range(30):
        r = istemci.post("/api/auth/giris", json={"eposta": "yok@example.com", "parola": "yanlisParola123"},
                         headers={"X-Forwarded-For": f"10.9.8.{i}, 203.0.113.7"})
        kodlar.append(r.status_code)
        if r.status_code == 429:
            break
    assert 429 in kodlar, kodlar


def test_hiz_siniri_farkli_gercek_ip_ayri_sayilir(istemci):
    """Sınıra ulaşan bir adres, başka bir gerçek adresin isteklerini engellemez."""
    for i in range(30):
        r = istemci.post("/api/auth/giris", json={"eposta": "yok@example.com", "parola": "yanlisParola123"},
                         headers={"X-Forwarded-For": "203.0.113.7"})
        if r.status_code == 429:
            break
    assert r.status_code == 429
    r = istemci.post("/api/auth/giris", json={"eposta": "yok@example.com", "parola": "yanlisParola123"},
                     headers={"X-Forwarded-For": "198.51.100.9"})
    assert r.status_code != 429


# ─── Log maskeleme ───────────────────────────────────────────────────────────

def test_log_maskeleme_filtresi():
    """Erişim günlüğü kaydındaki token= ve key= değerleri maskelenir; diğer parametreler korunur."""
    import main
    kayit = logging.LogRecord(
        "uvicorn.access", logging.INFO, "x", 1, '%s - "%s %s HTTP/%s" %d',
        ("1.2.3.4:5", "GET", "/api/download/abc?token=GIZLI123&x=1", "1.1", 200), None)
    assert main.TokenMaskeFiltresi().filter(kayit)
    metin = kayit.getMessage()
    assert "GIZLI123" not in metin and "token=***" in metin and "x=1" in metin

    kayit = logging.LogRecord("uvicorn.error", logging.INFO, "x", 1,
                              'WebSocket /ws/agent/a1?key=SIR&session_id=s1', None, None)
    main.TokenMaskeFiltresi().filter(kayit)
    assert "SIR" not in kayit.getMessage() and "key=***" in kayit.getMessage() and "session_id=s1" in kayit.getMessage()


def test_log_filtresi_uvicorn_loggerlarina_bagli():
    """Filtre uvicorn günlükçülerine gerçekten eklenmiş olmalı."""
    import main
    for ad in ("uvicorn", "uvicorn.access", "uvicorn.error"):
        assert any(isinstance(f, main.TokenMaskeFiltresi) for f in logging.getLogger(ad).filters), ad


# ─── Güvenlik başlıkları ─────────────────────────────────────────────────────

def test_guvenlik_basliklari(istemci):
    """HTTP yanıtlarında temel güvenlik başlıkları bulunur; HSTS yalnız https ise eklenir."""
    r = istemci.get("/")
    for baslik in ("x-content-type-options", "x-frame-options", "referrer-policy", "permissions-policy"):
        assert baslik in r.headers, baslik
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    # İstemci https://testserver kullanıyor → HSTS beklenir
    assert "strict-transport-security" in r.headers


def test_hsts_http_de_eklenmez():
    """Düz http isteğinde (başlıksız) HSTS eklenmez."""
    from fastapi.testclient import TestClient
    import main
    with TestClient(main.app, base_url="http://testserver") as c:
        r = c.get("/")
    assert "strict-transport-security" not in r.headers
    assert r.headers["x-content-type-options"] == "nosniff"


# ─── Yükleme sınırları ───────────────────────────────────────────────────────

@pytest.mark.parametrize("ad", ["sayfa.html", "RESIM.SVG", "betik.mjs", "kisayol.lnk"])
def test_yukleme_ek_engelli_uzantilar(istemci, ad):
    """Tarayıcıda betik çalıştırabilen ek uzantılar da reddedilir."""
    import main
    _oturum_ac(istemci)
    token, peer = _join(istemci, "oda1")
    assert _yukle(istemci, "oda1", token, peer, ad=ad).status_code == 415
    assert main.shared_files == {}


def test_yukleme_content_length_siniri_413(istemci, monkeypatch):
    """Content-Length sınırı çok aşan gövde, işleyiciye gelmeden 413 ile reddedilir."""
    import main
    monkeypatch.setattr(main, "MAX_FILE_SIZE", 100)
    _oturum_ac(istemci)
    token, peer = _join(istemci, "oda1")
    r = _yukle(istemci, "oda1", token, peer, icerik=b"x" * (2 * 1024 * 1024))
    assert r.status_code == 413
    assert main.shared_files == {}


def test_yukleme_content_length_olmadan_411(istemci):
    """Content-Length göndermeyen (parçalı) yükleme 411 ile reddedilir."""
    _oturum_ac(istemci)
    token, peer = _join(istemci, "oda1")

    def govde():
        yield b"--s\r\n"
        yield b"--s--\r\n"

    r = istemci.post("/api/upload/oda1", content=govde(),
                     headers={"Content-Type": "multipart/form-data; boundary=s"})
    assert r.status_code == 411


def test_yukleme_asimda_yarim_dosya_kalmaz(istemci, monkeypatch):
    """Sınır payı içinde ama MAX_FILE_SIZE'ı aşan dosya 413 alır ve yükleme klasöründe artık dosya bırakmaz."""
    import main
    monkeypatch.setattr(main, "MAX_FILE_SIZE", 100)
    _oturum_ac(istemci)
    token, peer = _join(istemci, "oda1")
    r = _yukle(istemci, "oda1", token, peer, icerik=b"x" * 101)
    assert r.status_code == 413
    assert list(main.UPLOADS_DIR.iterdir()) == []
    assert main.shared_files == {}


def test_yukleme_tam_sinir_kabul(istemci, monkeypatch):
    """Tam sınır uzunluğundaki dosya kabul edilir, boyut doğru kaydedilir ve içerik bozulmaz."""
    import main
    monkeypatch.setattr(main, "MAX_FILE_SIZE", 100)
    _oturum_ac(istemci)
    token, peer = _join(istemci, "oda1")
    r = _yukle(istemci, "oda1", token, peer, icerik=b"y" * 100)
    assert r.status_code == 200, r.text
    meta = main.shared_files[r.json()["file_id"]]
    assert meta["size"] == 100
    assert open(meta["path"], "rb").read() == b"y" * 100


def test_yukleme_cok_parcali_buyuk_dosya(istemci):
    """1 MB'tan büyük (birden fazla parça) bir dosya eksiksiz yazılır."""
    import main
    _oturum_ac(istemci)
    token, peer = _join(istemci, "oda1")
    veri = bytes(range(256)) * (3 * 1024 * 4 + 7)
    r = _yukle(istemci, "oda1", token, peer, icerik=veri)
    assert r.status_code == 200, r.text
    meta = main.shared_files[r.json()["file_id"]]
    assert meta["size"] == len(veri)
    assert open(meta["path"], "rb").read() == veri

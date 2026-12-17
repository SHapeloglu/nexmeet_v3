"""TURN kimlik bilgileri: süreli HMAC-SHA1 kullanıcı/parola üretimi ve join-token yanıtında ICE listesi.
TURN_HOST/TURN_SECRET tanımsızsa yalnız STUN döner; sır hiçbir yanıtta görünmez."""
import base64
import hashlib
import hmac
import time

from test_kontrol_yukleme import _oturum_ac, istemci  # noqa: F401


def test_turn_yokken_yalniz_stun(istemci, monkeypatch):
    import main
    monkeypatch.setattr(main, "TURN_HOST", "")
    monkeypatch.setattr(main, "TURN_SECRET", "")
    _oturum_ac(istemci)
    r = istemci.post("/api/join-token", json={"room_id": "turn1"})
    assert r.status_code == 200, r.text
    ice = r.json()["ice_servers"]
    assert ice and all(s["urls"].startswith("stun:") for s in ice)


def test_turn_kimligi_hmac_ile_dogru_uretilir(istemci, monkeypatch):
    import main
    sir = "test-sir-degeri-1234567890"
    monkeypatch.setattr(main, "TURN_HOST", "nexmeet.example.test")
    monkeypatch.setattr(main, "TURN_SECRET", sir)
    _oturum_ac(istemci)
    yanit = istemci.post("/api/join-token", json={"room_id": "turn2"}).json()
    turn = [s for s in yanit["ice_servers"] if s["urls"].startswith(("turn:", "turns:"))]
    assert len(turn) == 3
    adaylar = {s["urls"] for s in turn}
    assert "turn:nexmeet.example.test:3478?transport=udp" in adaylar
    assert "turns:nexmeet.example.test:5349?transport=tcp" in adaylar

    kullanici, son = turn[0]["username"].split(":", 1)
    assert son == yanit["peer_id"]
    assert int(kullanici) > time.time()
    beklenen = base64.b64encode(hmac.new(sir.encode(), turn[0]["username"].encode(), hashlib.sha1).digest()).decode()
    assert turn[0]["credential"] == beklenen
    assert all(s["credential"] == beklenen for s in turn)
    # Sır hiçbir yanıtta görünmez
    assert sir not in str(yanit)

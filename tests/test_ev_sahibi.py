"""Ev sahibi rolü ve moderasyon: ilk katılan ev sahibi olur, yalnız ev sahibi sessize alma / çıkarma / kilit komutu verebilir,
ev sahibi ayrılınca rol devredilir, kilitli odaya yeni katılım ve çıkarılmış hesap engellenir.
Gerçek MySQL (test konteyneri) kullanır. Test hesabı tek olduğu için tüm katılımcılar aynı hesaptan gelir."""
import pytest
from starlette.websockets import WebSocketDisconnect

from test_kontrol_yukleme import _join, _oturum_ac, istemci  # noqa: F401


def _ilk_mesaj(ws, tip):
    m = ws.receive_json()
    assert m["type"] == tip, m
    return m


def test_ilk_katilan_ev_sahibi_olur(istemci):
    """room-joined mesajındaki host_id ilk katılan peer'dir; sonradan katılan da aynı ev sahibini görür."""
    _oturum_ac(istemci)
    t1, p1 = _join(istemci, "ev1")
    t2, p2 = _join(istemci, "ev1")
    with istemci.websocket_connect(f"/ws/ev1/{p1}?token={t1}") as a:
        assert _ilk_mesaj(a, "room-joined")["host_id"] == p1
        with istemci.websocket_connect(f"/ws/ev1/{p2}?token={t2}") as b:
            assert _ilk_mesaj(b, "room-joined")["host_id"] == p1


def test_ev_sahibi_olmayan_komut_veremez(istemci):
    """Ev sahibi olmayan peer'in host-mute komutu yok sayılır; sonraki ev sahibi komutu ilk mesaj olarak ulaşır."""
    _oturum_ac(istemci)
    t1, p1 = _join(istemci, "ev2")
    t2, p2 = _join(istemci, "ev2")
    with istemci.websocket_connect(f"/ws/ev2/{p1}?token={t1}") as a, \
            istemci.websocket_connect(f"/ws/ev2/{p2}?token={t2}") as b:
        _ilk_mesaj(a, "room-joined")
        _ilk_mesaj(b, "room-joined")
        _ilk_mesaj(a, "peer-joined")
        b.send_json({"type": "host-mute", "target": p1})   # yok sayılmalı: a'ya bir şey gitmemeli
        b.send_json({"type": "host-lock", "locked": True})  # yok sayılmalı: oda kilitlenmemeli
        a.send_json({"type": "host-mute", "target": p2})   # ev sahibi komutu: b'ye ulaşmalı
        assert _ilk_mesaj(b, "force-mute")                 # ilk mesaj budur; yok sayılan komutlardan çıktı yok
        # Oda kilitlenmediği için yeni bir peer bağlanabilmeli
        t3, p3 = _join(istemci, "ev2")
        with istemci.websocket_connect(f"/ws/ev2/{p3}?token={t3}") as c:
            assert _ilk_mesaj(c, "room-joined")["locked"] is False


def test_ev_sahibi_cikarir_ve_hesap_yasaklanir(istemci):
    """Ev sahibi çıkarınca hedef 'kicked' alır ve 4003 ile kapanır; aynı hesap yeniden token alamaz."""
    _oturum_ac(istemci)
    t1, p1 = _join(istemci, "ev3")
    t2, p2 = _join(istemci, "ev3")
    with istemci.websocket_connect(f"/ws/ev3/{p1}?token={t1}") as a, \
            istemci.websocket_connect(f"/ws/ev3/{p2}?token={t2}") as b:
        _ilk_mesaj(a, "room-joined")
        _ilk_mesaj(b, "room-joined")
        _ilk_mesaj(a, "peer-joined")
        a.send_json({"type": "host-kick", "target": p2})
        assert _ilk_mesaj(b, "kicked")
        with pytest.raises(WebSocketDisconnect) as hata:
            b.receive_json()
        assert hata.value.code == 4003
        assert _ilk_mesaj(a, "peer-left")["peer_id"] == p2
    r = istemci.post("/api/join-token", json={"room_id": "ev3"})
    assert r.status_code == 403, r.text


def test_ev_sahibi_ayrilinca_rol_devredilir(istemci):
    """Ev sahibi ayrılınca kalan katılımcı host-changed ile yeni ev sahibi olur ve artık komut verebilir."""
    _oturum_ac(istemci)
    t1, p1 = _join(istemci, "ev4")
    t2, p2 = _join(istemci, "ev4")
    with istemci.websocket_connect(f"/ws/ev4/{p1}?token={t1}") as a, \
            istemci.websocket_connect(f"/ws/ev4/{p2}?token={t2}") as b:
        _ilk_mesaj(a, "room-joined")
        _ilk_mesaj(b, "room-joined")
        _ilk_mesaj(a, "peer-joined")
        a.close()
        assert _ilk_mesaj(b, "peer-left")["peer_id"] == p1
        assert _ilk_mesaj(b, "host-changed")["host_id"] == p2
        t3, p3 = _join(istemci, "ev4")
        with istemci.websocket_connect(f"/ws/ev4/{p3}?token={t3}") as c:
            _ilk_mesaj(c, "room-joined")
            _ilk_mesaj(b, "peer-joined")
            b.send_json({"type": "host-mute-all"})           # yeni ev sahibi komut verebilmeli
            assert _ilk_mesaj(c, "force-mute")


def test_kilit_yeni_peer_baglantisini_engeller(istemci):
    """Kilitli odaya aynı hesapla yeni bir peer (yeni token) bağlanamaz: 4003 ile kapanır. Odadaki mevcut peer etkilenmez."""
    _oturum_ac(istemci)
    t1, p1 = _join(istemci, "ev5")
    t2, p2 = _join(istemci, "ev5")
    with istemci.websocket_connect(f"/ws/ev5/{p1}?token={t1}") as a:
        _ilk_mesaj(a, "room-joined")
        a.send_json({"type": "host-lock", "locked": True})
        assert _ilk_mesaj(a, "room-lock")["locked"] is True
        with pytest.raises(WebSocketDisconnect) as hata:
            with istemci.websocket_connect(f"/ws/ev5/{p2}?token={t2}") as b:
                b.receive_json()
        assert hata.value.code == 4003
        a.send_json({"type": "host-lock", "locked": False})
        assert _ilk_mesaj(a, "room-lock")["locked"] is False

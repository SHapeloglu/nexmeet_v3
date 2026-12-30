"""Sinyalleşme güvenliği ve dayanıklılığı: oda kodu, sohbet zaman damgası, aynı peer'in ikinci bağlantısı, ajanın oturuma bağlanması,
kontrol oturumu temizliği ve yavaş peer'in yayını bloklamaması. Gerçek MySQL (test konteyneri) kullanır."""
import asyncio
import time

import pytest
from starlette.websockets import WebSocketDisconnect

# Fixture ve yardımcılar test_kontrol_yukleme.py ile ortaktır.
from test_kontrol_yukleme import _join, _oturum_ac, istemci  # noqa: F401


def _bekle(kosul, saniye=3.0):
    """Arka plandaki sunucu iş parçacığı ilerleyene kadar bekler; koşul sağlanınca True döner."""
    bitis = time.time() + saniye
    while time.time() < bitis:
        if kosul():
            return True
        time.sleep(0.02)
    return kosul()


# ─── Oda kodu ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("oda", ["a/b", "a\\b", "a?b", "a#b", "a%2Fb", "x\x00y", "x\ny"])
def test_oda_kodu_yol_ayraci_ve_kontrol_karakteri_400(istemci, oda):
    """'/', '\\', '?', '#', '%' ve denetim karakteri içeren oda kodu 400 ile reddedilir ve token üretilmez."""
    import main
    _oturum_ac(istemci)
    r = istemci.post("/api/join-token", json={"room_id": oda})
    assert r.status_code == 400, r.text
    assert main.join_tokens == {}


@pytest.mark.parametrize("oda", ["toplanti1", "Toplantı 1", "oda-2_x", "日本語"])
def test_oda_kodu_gecerli_kabul(istemci, oda):
    """Harf, rakam, boşluk, Türkçe ve diğer Unicode karakterli oda kodları (yasaklı karakter yoksa) kabul edilir."""
    _oturum_ac(istemci)
    assert istemci.post("/api/join-token", json={"room_id": oda}).status_code == 200


# ─── Sohbet zaman damgası ────────────────────────────────────────────────────

def test_sohbet_zaman_damgasi_dogrulanir(istemci):
    """Sohbet saati yalnız 14:05 / 14:05:09 / 2:05 PM biçiminde iletilir; HTML, dizi ya da uzun metin None olur (geçmişte de)."""
    _oturum_ac(istemci)
    t1, p1 = _join(istemci, "oda1")
    t2, p2 = _join(istemci, "oda1")
    t3, p3 = _join(istemci, "oda1")

    with istemci.websocket_connect(f"/ws/oda1/{p1}?token={t1}") as a, \
            istemci.websocket_connect(f"/ws/oda1/{p2}?token={t2}") as b:
        assert a.receive_json()["type"] == "room-joined"
        assert b.receive_json()["type"] == "room-joined"
        assert a.receive_json()["type"] == "peer-joined"

        gonderilenler = [
            "<img src=x onerror=alert(1)>",  # HTML enjeksiyonu
            "14:05",
            "14:05:09",
            "2:05 PM",
            ["14:05"],                       # dize değil
            "14:05" + "9" * 50,              # çok uzun
            None,
        ]
        beklenen = [None, "14:05", "14:05:09", "2:05 PM", None, None, None]
        alinan = []
        for zaman in gonderilenler:
            a.send_json({"type": "chat", "message": "selam", "timestamp": zaman})
            m = b.receive_json()
            assert m["type"] == "chat"
            alinan.append(m["timestamp"])
        assert alinan == beklenen

        # Sonradan katılan geçmişte de doğrulanmış değerleri görür
        with istemci.websocket_connect(f"/ws/oda1/{p3}?token={t3}") as c:
            gecmis = c.receive_json()
            assert gecmis["type"] == "room-joined"
            assert [x["timestamp"] for x in gecmis["chat_history"]] == beklenen


# ─── Aynı peer'in ikinci bağlantısı ──────────────────────────────────────────

def test_ayni_peer_ikinci_baglanti_eskisinin_yerine_gecer(istemci):
    """Aynı token'la ikinci bağlantı eskisini 4009 ile kapatır; eski bağlantının kapanışı yenisini odadan düşürmez;
    diğer katılımcılar peer-left ve peer-joined görür."""
    import main
    _oturum_ac(istemci)
    t1, p1 = _join(istemci, "oda1")
    t2, p2 = _join(istemci, "oda1")

    with istemci.websocket_connect(f"/ws/oda1/{p2}?token={t2}") as gozlemci:
        assert gozlemci.receive_json()["type"] == "room-joined"
        with istemci.websocket_connect(f"/ws/oda1/{p1}?token={t1}") as eski:
            assert eski.receive_json()["type"] == "room-joined"
            assert gozlemci.receive_json()["type"] == "peer-joined"

            with istemci.websocket_connect(f"/ws/oda1/{p1}?token={t1}") as yeni:
                assert yeni.receive_json()["type"] == "room-joined"
                assert gozlemci.receive_json()["type"] == "peer-left"
                assert gozlemci.receive_json()["type"] == "peer-joined"

                with pytest.raises(WebSocketDisconnect) as hata:
                    eski.receive_json()
                assert hata.value.code == 4009

                # Eski bağlantının temizliği bitince bile yeni bağlantı odada kalır ve çalışır
                assert _bekle(lambda: main.manager.rooms["oda1"].get(p1) is not None)
                yeni.send_json({"type": "chat", "message": "geldim", "timestamp": "10:00"})
                m = gozlemci.receive_json()
                assert m["type"] == "chat" and m["from"] == p1


# ─── Medya durumu ────────────────────────────────────────────────────────────

def test_medya_durumu_ekran_bilgisini_yalniz_verildiyse_aktarir(istemci):
    """media-state: 'screen' verilirse bool olarak diğerlerine aktarılır; verilmezse alan hiç eklenmez (eski istemcinin paylaşım durumu bozulmaz)."""
    _oturum_ac(istemci)
    t1, p1 = _join(istemci, "medya1")
    t2, p2 = _join(istemci, "medya1")
    with istemci.websocket_connect(f"/ws/medya1/{p2}?token={t2}") as gozlemci:
        assert gozlemci.receive_json()["type"] == "room-joined"
        with istemci.websocket_connect(f"/ws/medya1/{p1}?token={t1}") as gonderen:
            assert gonderen.receive_json()["type"] == "room-joined"
            assert gozlemci.receive_json()["type"] == "peer-joined"

            gonderen.send_json({"type": "media-state", "audio": True, "video": False, "screen": 1})
            m = gozlemci.receive_json()
            assert m["type"] == "media-state" and m["from"] == p1
            assert m["audio"] is True and m["video"] is False and m["screen"] is True

            gonderen.send_json({"type": "media-state", "audio": True, "video": True})
            m = gozlemci.receive_json()
            assert m["type"] == "media-state" and "screen" not in m


# ─── Ajan oturuma bağlı ──────────────────────────────────────────────────────

def _onayli_oturum(c, kontrolcu_token, hedef_token, hedef_peer):
    """Kontrol oturumu açar ve hedef adına onaylar; (oturum_id, ajan_anahtarı) döner."""
    import main
    sid = c.post("/api/control/request", json={"token": kontrolcu_token, "target_peer_id": hedef_peer}).json()["session_id"]
    r = c.post("/api/control/respond", json={"token": hedef_token, "session_id": sid, "approved": True})
    assert r.status_code == 200, r.text
    return sid, main.control_sessions[sid]["agent_key"]


def test_ajan_baska_oturuma_yazamaz(istemci):
    """A oturumunun anahtarıyla bağlanan ajan, B oturumu için agent-ready gönderse de B'ye bağlanamaz; yalnız A'ya bağlanır."""
    import main
    _oturum_ac(istemci)
    k_token, _ = _join(istemci, "oda1")
    ha_token, ha_peer = _join(istemci, "oda1")
    hb_token, hb_peer = _join(istemci, "oda1")
    sid_a, anahtar_a = _onayli_oturum(istemci, k_token, ha_token, ha_peer)
    sid_b, _ = _onayli_oturum(istemci, k_token, hb_token, hb_peer)

    with istemci.websocket_connect(f"/ws/agent/ajan-a?key={anahtar_a}&session_id={sid_a}") as ajan:
        ajan.send_json({"type": "agent-ready", "session_id": sid_b, "agent_id": "ajan-a"})
        ajan.send_json({"type": "frame", "session_id": sid_b, "frame": "x", "width": 1, "height": 1})
        assert _bekle(lambda: main.control_sessions[sid_a].get("agent_ws") is not None)
    # Ajan kapandı: yalnız A oturumu silinir; B'ye hiç dokunulmamıştır
    assert _bekle(lambda: sid_a not in main.control_sessions)
    assert sid_b in main.control_sessions
    assert main.control_sessions[sid_b]["agent_ws"] is None


def test_ajan_kimligi_baska_oturumu_silemez(istemci):
    """agent_id yolda istemci tarafından seçilir: aynı agent_id'li bir ajan kapanınca başka ajanın oturumu silinmez."""
    import main
    _oturum_ac(istemci)
    k_token, _ = _join(istemci, "oda1")
    ha_token, ha_peer = _join(istemci, "oda1")
    hb_token, hb_peer = _join(istemci, "oda1")
    sid_a, anahtar_a = _onayli_oturum(istemci, k_token, ha_token, ha_peer)
    sid_b, anahtar_b = _onayli_oturum(istemci, k_token, hb_token, hb_peer)

    with istemci.websocket_connect(f"/ws/agent/ortak-kimlik?key={anahtar_a}&session_id={sid_a}"):
        with istemci.websocket_connect(f"/ws/agent/ortak-kimlik?key={anahtar_b}&session_id={sid_b}"):
            assert _bekle(lambda: main.control_sessions[sid_b].get("agent_ws") is not None)
        # B ajanı kapandı: yalnız B silinir, A yaşar
        assert _bekle(lambda: sid_b not in main.control_sessions)
        assert sid_a in main.control_sessions


# ─── Kontrol oturumu temizliği ───────────────────────────────────────────────

def test_temizlik_aktif_kontrol_oturumunu_silmez(istemci):
    """Bir saati aşan oturum, ajanı bağlıysa korunur; ajanı olmayan eski oturum silinir."""
    import main
    eski = time.time() - 4000
    main.control_sessions["aktif"] = {"created_at": eski, "agent_ws": object()}
    main.control_sessions["bos"] = {"created_at": eski, "agent_ws": None}
    main.control_sessions["yeni"] = {"created_at": time.time(), "agent_ws": None}
    main.cleanup_expired_tokens()
    assert set(main.control_sessions) == {"aktif", "yeni"}


# ─── Yayın ───────────────────────────────────────────────────────────────────

def test_yavas_peer_yayini_bloklamaz(istemci, monkeypatch):
    """Takılan bir peer yüzünden yayın beklemez: zaman aşımı sonrası diğer peer'ler mesajı alır, yayın çağrısı döner."""
    import main
    monkeypatch.setattr(main, "SEND_TIMEOUT_SECONDS", 0.2)

    class Takilan:
        async def send_json(self, _m):
            await asyncio.sleep(30)

    class Saglam:
        def __init__(self):
            self.alinan = []

        async def send_json(self, m):
            self.alinan.append(m)

    saglam = Saglam()
    main.manager.rooms["oda9"] = {"yavas": Takilan(), "iyi": saglam}

    async def calistir():
        basla = time.monotonic()
        await main.manager.broadcast_to_room("oda9", {"type": "x"})
        return time.monotonic() - basla

    sure = asyncio.run(calistir())
    assert saglam.alinan == [{"type": "x"}]
    assert sure < 2.0, f"yayın takılan peer'i bekledi ({sure:.1f} sn)"

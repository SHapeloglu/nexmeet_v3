"""TTS girdi denetimleri ve halüsinasyon filtresi testleri. Model yüklenmez: tts-service/metin.py saf fonksiyonlarını ve backend proxy denetimlerini sınar."""
import importlib.util
import pathlib

import pytest

from test_kontrol_yukleme import _join, _oturum_ac, istemci  # noqa: F401  (fixture yeniden kullanılır)

# tts-service/ sys.path'e EKLENMEZ: orada da bir main.py var ve backend'in 'main' modülünü gölgelerdi.
# metin.py yalnız saf fonksiyonlar içerir; dosya yolundan ayrı bir ad altında yüklenir.
_METIN_YOLU = pathlib.Path(__file__).resolve().parent.parent / "tts-service" / "metin.py"
_spec = importlib.util.spec_from_file_location("tts_metin", _METIN_YOLU)
metin = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(metin)


# ─── Halüsinasyon filtresi ───────────────────────────────────────────────────

@pytest.mark.parametrize("cumle", [
    "altyazı M.K.", "Abone ol", "Thanks for watching", "Bu dizinin devamı", "sesli betimleme", "Derneği tarafından",
])
def test_halusinasyon_kalipları_her_yerde_reddedilir(cumle):
    """Açık halüsinasyon kalıpları uzun cümle içinde bile reddedilir."""
    assert metin.halusinasyon_mi(cumle)


@pytest.mark.parametrize("cumle", [
    "teşekkür ederim", "Teşekkürler", "teşekkür.",
])
def test_kisa_tesekkur_halusinasyon_sayilir(cumle):
    """Yalnız tek başına kısa bir teşekkür (en çok 3 kelime) halüsinasyon olarak düşer."""
    assert metin.halusinasyon_mi(cumle)


@pytest.mark.parametrize("cumle", [
    "Bugün toplantıda bütçeyi konuşalım, herkese teşekkür ederim ve sonra devam edelim",
    "Sunumu bitirdim, teşekkür ederim",
    "Merhaba, bu proje hakkında ne düşünüyorsunuz",
])
def test_uzun_konusmadaki_tesekkur_dusurulmez(cumle):
    """Gerçek konuşmada geçen 'teşekkür' artık cümleyi düşürmez."""
    assert not metin.halusinasyon_mi(cumle)


def test_bos_metin_halusinasyon_sayilir():
    """Boş ya da yalnız boşluktan oluşan metin reddedilir."""
    assert metin.halusinasyon_mi("   ")


def test_turkce_kucuk_harf():
    """İ harfi i'ye, I harfi ı'ya dönüşür: 'ALTYAZI' ve 'İLETİŞİM' doğru eşleşir."""
    assert metin.turkce_kucuk("ALTYAZI") == "altyazı"
    assert metin.turkce_kucuk("İLETİŞİM") == "iletişim"
    assert metin.halusinasyon_mi("ALTYAZI")


def test_dil_cifti_yalniz_tr_en():
    """Desteklenen çift yalnız tr→en'dir."""
    assert metin.dil_gecerli_mi("tr", "en")
    assert not metin.dil_gecerli_mi("en", "tr")
    assert not metin.dil_gecerli_mi("tr", "de")


# ─── Backend proxy girdi denetimi ────────────────────────────────────────────

def _tts_cagrisi_sayac(monkeypatch):
    """_tts_istek'i sahteler; çağrı sayısını döner (denetimden geçemeyen istekler servise hiç gitmemeli)."""
    import main
    cagrilar = []

    async def sahte(method, path, timeout, **kwargs):
        cagrilar.append((method, path))
        return {"audio_base64": "", "text": "", "translated": "", "duration_ms": 0}

    monkeypatch.setattr(main, "_tts_istek", sahte)
    return cagrilar


def test_tts_metin_siniri_servise_gitmeden_413(istemci, monkeypatch):
    """Sınırı aşan metin 413 ile reddedilir ve TTS servisine istek gitmez."""
    cagrilar = _tts_cagrisi_sayac(monkeypatch)
    _oturum_ac(istemci)
    token, _ = _join(istemci, "oda1")
    r = istemci.post("/api/tts/synthesize", json={"token": token, "text": "a" * (metin.MAX_METIN + 1)})
    assert r.status_code == 413
    assert cagrilar == []


def test_tts_gecersiz_dil_servise_gitmeden_400(istemci, monkeypatch):
    """Desteklenmeyen dil çifti 400 ile reddedilir."""
    cagrilar = _tts_cagrisi_sayac(monkeypatch)
    _oturum_ac(istemci)
    token, _ = _join(istemci, "oda1")
    r = istemci.post("/api/tts/synthesize", json={"token": token, "text": "merhaba", "source_lang": "en"})
    assert r.status_code == 400
    assert cagrilar == []


def test_tts_bos_istek_400(istemci, monkeypatch):
    """Ne ses ne metin gönderilirse 400 döner."""
    cagrilar = _tts_cagrisi_sayac(monkeypatch)
    _oturum_ac(istemci)
    token, _ = _join(istemci, "oda1")
    r = istemci.post("/api/tts/synthesize", json={"token": token, "text": "", "audio_base64": ""})
    assert r.status_code == 400
    assert cagrilar == []


def test_tts_tip_hatasi_400(istemci, monkeypatch):
    """Metin alanı dize değilse 400 döner."""
    cagrilar = _tts_cagrisi_sayac(monkeypatch)
    _oturum_ac(istemci)
    token, _ = _join(istemci, "oda1")
    r = istemci.post("/api/tts/synthesize", json={"token": token, "text": ["a", "b"]})
    assert r.status_code == 400
    assert cagrilar == []


def test_tts_gecerli_istek_servise_iletilir(istemci, monkeypatch):
    """Geçerli istek servise iletilir; session_id yoksa boş dize gönderilir (None değil)."""
    import main
    gonderilen = {}

    async def sahte(method, path, timeout, **kwargs):
        gonderilen.update(kwargs["json"])
        return {"audio_base64": "", "text": "", "translated": "", "duration_ms": 0}

    monkeypatch.setattr(main, "_tts_istek", sahte)
    _oturum_ac(istemci)
    token, _ = _join(istemci, "oda1")
    r = istemci.post("/api/tts/synthesize", json={"token": token, "text": "merhaba dünya"})
    assert r.status_code == 200, r.text
    assert gonderilen["text"] == "merhaba dünya"
    assert gonderilen["session_id"] == ""
    assert gonderilen["source_lang"] == "tr" and gonderilen["target_lang"] == "en"


def test_voice_profile_ses_siniri_413(istemci, monkeypatch):
    """Ses profili için base64 sınırı aşılırsa 413; servise gitmez."""
    cagrilar = _tts_cagrisi_sayac(monkeypatch)
    _oturum_ac(istemci)
    token, _ = _join(istemci, "oda1")
    r = istemci.post("/api/tts/voice-profile", json={"token": token, "audio_base64": "A" * (metin.MAX_SES_BASE64 + 1)})
    assert r.status_code == 413
    assert cagrilar == []

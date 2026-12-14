"""TTS servisinin model yüklemeden test edilebilen yardımcıları: girdi sınırları, dil kontrolü, Türkçe küçük harf ve halüsinasyon filtresi.

Model dosyaları (Whisper, Argos, Kokoro) main.py içinde yüklenir; bu modül yalnız saf fonksiyonlar içerir.
"""

MAX_METIN = 2000                       # çevrilecek / sentezlenecek metin (karakter)
MAX_SES_BASE64 = 14 * 1024 * 1024      # base64 ses (≈10 MB ham ses)
DESTEKLENEN_KAYNAK = {"tr"}
DESTEKLENEN_HEDEF = {"en"}

# Whisper sessizlikte uydurduğu kalıplar. Bu ifadeler her yerde geçerse reddedilir (kısa/uzun fark etmez).
HALLUCINATIONS = [
    "altyazı", "subtitle", "abone ol", "subscribe",
    "thanks for watching", "sesli betim", "audio description",
    "bu dizinin", "derneği", "betimleme",
]

# Bunlar gerçek konuşmada da geçebildiği için YALNIZ çok kısa ve bu ifadenin tamamından oluşan
# parçalarda reddedilir (ör. "teşekkür ederim"). Uzun bir cümlenin içindeki "teşekkür" artık düşürülmez.
KISA_HALLUCINATIONS = ["teşekkür", "teşekkürler", "teşekkür ederim", "m.k"]
KISA_KELIME_SINIRI = 3


def turkce_kucuk(metin: str) -> str:
    """Türkçe harflere uygun küçük harfe çevirir (İ→i, I→ı). Python'un genel lower() bu harfleri yanlış dönüştürür."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def dil_gecerli_mi(kaynak: str, hedef: str) -> bool:
    """Dil çifti desteklenen (tr→en) çifte uyuyorsa True döner."""
    return kaynak in DESTEKLENEN_KAYNAK and hedef in DESTEKLENEN_HEDEF


def halusinasyon_mi(metin: str) -> bool:
    """Whisper çıktısının halüsinasyon olup olmadığını döner (ayrıntı için modül başına bakın)."""
    kucuk = turkce_kucuk(metin).strip()
    if not kucuk:
        return True
    if any(h in kucuk for h in HALLUCINATIONS):
        return True
    # Kısa parça: noktalama temizlenip ifadenin tamamı eşleşiyorsa
    temiz = " ".join(kucuk.replace(".", " ").replace(",", " ").replace("!", " ").replace("?", " ").split())
    if len(temiz.split()) <= KISA_KELIME_SINIRI and any(temiz == k for k in KISA_HALLUCINATIONS):
        return True
    return False

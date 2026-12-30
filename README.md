# 🎥 NexMeet — Gerçek Zamanlı Video Konferans

WebRTC tabanlı video konferans: **anlık konuşma çevirisi (TR → EN)**, **uzak masaüstü kontrolü**, **dosya paylaşımı**, sohbet, ekran paylaşımı ve toplantı kaydı.

> Canlı: `nexmeet.powerbi.com.tr`

---

## ✨ Özellikler

| Özellik | Açıklama |
|---------|----------|
| 🎥 WebRTC Video/Ses | P2P bağlantı; sunucu yalnızca sinyalizasyon yapar |
| 🌐 Anlık Çeviri | Türkçe konuşma → İngilizce sentezlenmiş ses (sabit ses, ses klonlama yok) |
| 🖥️ Ekran Paylaşımı | Tüm ekran veya sekme; izleyenlerde paylaşılan ekran tüm alanı kaplar, katılımcılar kenarda küçük şeritte kalır, düğme çubukları hareketsizlikte gizlenir |
| 🕹️ Uzak Masaüstü Kontrolü | Karşı tarafın onayıyla fare/klavye kontrolü (indirilebilir Python ajan) |
| 📁 Dosya Paylaşımı | En fazla **50 MB**, uzantı doğrulaması, **1 saat sonra otomatik silinir** |
| 💬 Sohbet | Oda geçmişli (son 50 mesaj) |
| 🔴 Toplantı Kaydı | Tarayıcıda yerel kayıt, WebM indirme; kayıt ekrandaki düzeni (sabitleme, ekran paylaşımı) ve görüntü oranlarını korur, tüm katılımcıların sesini içerir |
| 📌 Sabitleme | Masaüstünde en fazla 10, mobilde en fazla 6 kişi sabitlenir; ev sahibi varsayılan olarak sabittir |
| 🔒 Token Tabanlı Erişim | Katılımcı başına 1 saatlik join token; `peer_id` sunucuda üretilir |
| 👤 Üyelik | E-posta doğrulamalı kayıt; toplantıya yalnız giriş yapmış üyeler katılır |

---

## 🏗️ Mimari

```
Tarayıcı (frontend/index.html + static/js/app.js)
  │ 1) POST /api/join-token → token + sunucu üretimli peer_id
  │ 2) WS /ws/{room}/{peer}   (sinyalizasyon, sohbet, durum)
  │ 3) WebRTC P2P             (medya)
  ▼
nginx → FastAPI (backend/main.py + auth.py, Docker konteyneri: nexmeet, 127.0.0.1:8009)
  ├─ /api/upload, /api/download, /api/room/{id}/files   → uploads/ (TTL 1 saat)
  ├─ WS /ws/agent/{id}                ← uzak kontrol ajanı (kontrol edilen bilgisayar)
  ├─ WS /ws/control/{oturum}/{peer}   ← kontrol eden tarayıcı
  ├─ /api/control/request|respond|stop
  ├─ /api/auth/*, /giris, /kayit …    → MySQL (üyelik) + SMTP (doğrulama ve sıfırlama postaları)
  └─ /api/tts/*  ──HTTP + x-api-key──►  nexmeet-tts (Docker konteyneri)
                                         faster-whisper (STT) → Argos (TR→EN) → Kokoro ONNX (TTS), CPU
```

Durum bellekte tutulur (odalar, kontrol oturumları, paylaşılan dosyalar); servis yeniden başladığında sıfırlanır. Ayrıntı: `architect.md`.

---

## 📁 Proje Yapısı

```
nexmeet/
├── backend/
│   ├── main.py              # FastAPI: oda, sinyalizasyon, dosya, uzak kontrol, TTS proxy
│   ├── auth.py              # Üyelik uçları (kayıt, giriş, sıfırlama, hesap silme) ve sayfa yönlendirmeleri
│   ├── db.py                # MySQL bağlantısı ve tablo oluşturma
│   ├── mailer.py            # Doğrulama ve sıfırlama postaları (SMTP veya dosya)
│   └── requirements.txt
├── frontend/
│   ├── index.html           # Ana uygulama (oda)
│   ├── giris.html, kayit.html, dogrula.html, sifre_unuttum.html, sifre_sifirla.html, hesabim.html
│   └── static/
│       ├── css/style.css
│       ├── js/app.js        # WebRTC + arayüz mantığı
│       ├── js/auth.js       # Giriş ve kayıt formları
│       ├── js/hesabim.js    # Hesabım sayfası
│       └── agent/           # Kullanıcıya indirilen ajan kopyası (agent/ ile aynı olmalı; bkz. architect.md)
├── agent/                   # Uzak kontrol ajanı kaynağı (agent.py, linux_agent.sh, windows_agent.bat, run_agent.*)
├── tts-service/             # Konuşma çevirisi / TTS servisi kaynağı (model dosyaları repoda değil)
├── docker/                  # Canlı Docker kurulumunun yerel karşılığı (Dockerfile, docker-compose.yml)
├── tests/                   # pytest (üyelik testleri; gerçek MySQL gerekir)
├── scripts/                 # start.sh / start.bat
├── uploads/                 # Yüklenen dosyalar (çalışma zamanında oluşur; repoda izlenmez)
└── .env.example
```

> Canlı Dockerfile'ların ve ortam dosyalarının gerçek hâli sunucuda `/opt/nexmeet` altındadır; repodaki `docker/` onların yerel karşılığıdır. TTS servisinin kaynağı `tts-service/` altındadır. Eski `backend/tts/` ve `backend/app.js` kaldırıldı.

---

## ⚙️ Ortam Değişkenleri

`.env.example` dosyasını `.env` olarak kopyalayın:

| Değişken | Açıklama |
|----------|----------|
| `SECRET_KEY` | Okunur ama token imzalamada kullanılmaz; join token'lar bellekte tutulduğundan her yeniden başlatma token'ları geçersiz kılar |
| `ALLOWED_ORIGINS` | CORS için izinli origin'ler (virgülle ayrılmış) |
| `MAX_FILE_SIZE_MB` | Yükleme sınırı (varsayılan 50; nginx `client_max_body_size` ile aynı olmalı) |
| `UPLOADS_DIR` | Yüklenen dosyaların klasörü |
| `HOST`, `PORT` | Dinleme adresi ve portu |
| `TTS_SERVICE_URL` | TTS servisi adresi (boşsa çeviri uçları 503 döner) |
| `TTS_API_KEY` | TTS servisindeki `API_KEY` ile aynı olmalı |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Üyelik veritabanı (MySQL). Varsayılan port 3306, ad `nexmeet`. Bağlanılamazsa üyelik uçları 503 döner, toplantı çalışmaya devam eder |
| `TURN_HOST` / `TURN_SECRET` | TURN (coturn) alan adı ve paylaşılan sır; ikisi tanımlıysa tarayıcıya süreli TURN kimlik bilgisi verilir (isteğe bağlı) |
| `PUBLIC_BASE_URL` | Doğrulama ve sıfırlama bağlantılarının kök adresi (örn. `https://nexmeet.powerbi.com.tr`). Origin kontrolünde de kullanılır |
| `MAIL_BACKEND` | `smtp` (varsayılan) veya `dosya` (test: mail göndermez, `MAIL_DIR` klasörüne `.txt` yazar) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | SMTP ayarları (STARTTLS, varsayılan port 587) |
| `TRUSTED_PROXY_HOPS` | Güvenilir ters vekil sayısı (varsayılan 1). Hız sınırı ve oturum IP'si X-Forwarded-For'un sağdan N. adresinden alınır; istemci soldaki değeri yazarak sınırı aşamaz |
| `FORWARDED_ALLOW_IPS` | Uvicorn'un proxy başlıklarına güvendiği adresler (varsayılan `*`; mümkünse Docker ağ geçidine daraltın). Gerçek IP için `TRUSTED_PROXY_HOPS` belirleyicidir |
| `MAIL_DIR` | `MAIL_BACKEND=dosya` iken mail çıktılarının klasörü (varsayılan `mail_kutusu/`) |

---

## 👤 Üyelik ve Giriş

Toplantılara yalnız üyeler katılabilir. Oda sayfasına giriş yapmamış kullanıcı giriş sayfasına yönlendirilir ve giriş sonrası aynı odaya döner.

- **Kayıt:** ad soyad (2–50 karakter), e-posta, parola (10–128 karakter). Doğrulama bağlantısı 24 saat geçerlidir ve tek kullanımlıktır. Doğrulanmadan giriş yapılamaz.
- **Oturum:** 30 gün sabit süreli, `HttpOnly`, `Secure`, `SameSite=Lax` çerez. Çıkış oturumu veritabanından siler.
- **Parola sıfırlama:** 1 saat geçerli, tek kullanımlık bağlantı. Sıfırlama tüm oturumları kapatır.
- **Hesabım / hesap silme:** `/hesabim` sayfasında oturum bilgisi gösterilir. Parola ve onay kutusuyla hesap ve tüm oturumlar kalıcı olarak silinir (geri alınamaz). Sayfaya lobideki "Hesabım" bağlantısından ulaşılır.
- **Koruma:** parolalar argon2 ile hash'lenir; token'lar veritabanında yalnız SHA-256 özeti olarak tutulur. 10 hatalı girişten sonra hesap 15 dakika kilitlenir. Kayıt, giriş ve mail uçlarında IP başına hız sınırı ve e-posta başına günlük mail kotası (5) vardır. Kayıt ve parola sıfırlama yanıtları, e-posta kayıtlı olup olmadığını belli etmez.

### Kurulum adımları (üyelik)

```bash
# 1) MySQL'de veritabanı ve kullanıcı (tablolar uygulama açılışında oluşturulur)
#    CREATE DATABASE nexmeet CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
# 2) .env içinde DB_*, PUBLIC_BASE_URL ve SMTP_* değerlerini doldurun (.env.example'a bakın)
# 3) Bağımlılıklar (PyMySQL, argon2-cffi dahil)
pip install -r backend/requirements.txt
# 4) Sağlık kontrolü: {"durum":"tamam","db":"tamam"} dönmeli
curl -s http://127.0.0.1:8000/api/saglik
```

Testler gerçek bir MySQL gerektirir (tek kullanımlık konteyner önerilir; ortak sunucu kullanılmamalı):

```bash
docker run -d --rm --name nexmeet-test-mysql -e MYSQL_ROOT_PASSWORD=<rastgele> \
  -e MYSQL_DATABASE=nexmeet -p 127.0.0.1:33999:3306 --memory 512m mysql:8.0
python3 -m venv .venv-test && .venv-test/bin/pip install -r backend/requirements.txt -r tests/requirements.txt
TEST_DB_PASSWORD=<rastgele> .venv-test/bin/pytest tests -q
docker stop nexmeet-test-mysql
```

---

## 🚀 Kurulum

```bash
git clone https://github.com/SHapeloglu/nexmeet_v3.git
cd nexmeet_v3
python3 -m venv venv && . venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env        # değerleri doldurun
cd backend && uvicorn main:app --host 127.0.0.1 --port 8000
```

Üretimde uygulama Docker Compose ile çalışır (`nexmeet` ve `nexmeet-tts` konteynerleri, sunucuda `/opt/nexmeet`); ortam değerleri konteynerlere ayrı env dosyalarından verilir. Sunucuda otomatik uyku (AutoSleep) mekanizması vardır. nginx TLS sonlandırır ve WebSocket yükseltmesini (`Upgrade`/`Connection`) iletir. Kamera ve mikrofon için HTTPS gerekir (`localhost` hariç).

---

## 📡 API Özeti

| Uç nokta | Açıklama |
|----------|----------|
| `POST /api/join-token` | `{room_id}` → `{token, peer_id}` (20/dk). Yalnız giriş yapmış ve doğrulanmış kullanıcı; ad hesaptan gelir |
| `POST /api/auth/kayit` | `{ad_soyad, eposta, parola}` → her durumda aynı yanıt (5/saat) |
| `POST /api/auth/dogrula` | `{token}` → e-posta doğrulama (20/dk) |
| `POST /api/auth/dogrulama-tekrar` | `{eposta}` → doğrulama mailini yeniden gönder (3/saat) |
| `POST /api/auth/giris` | `{eposta, parola, yonlendirme}` → oturum çerezi (10/dk) |
| `GET /api/ben` | Oturumdaki kullanıcı |
| `POST /api/auth/cikis` | Oturumu sonlandırır |
| `POST /api/auth/sifre-unuttum` | `{eposta}` → sıfırlama bağlantısı (3/saat) |
| `POST /api/auth/sifre-sifirla` | `{token, parola}` → yeni parola, tüm oturumları kapatır (10/saat) |
| `POST /api/auth/hesabi-sil` | `{parola}` → hesabı ve oturumları siler |
| `GET /api/saglik` | Servis ve veritabanı durumu |
| `GET /api/room/{id}/info` | Yalnızca katılımcı sayısı |
| `POST /api/upload/{room_id}` | Dosya yükle (10/dk) |
| `GET /api/download/{file_id}?token=` | Dosya indir (30/dk) |
| `GET /api/room/{id}/files?token=` | Odadaki dosyalar |
| `POST /api/tts/synthesize` | Metni çevir ve seslendir (30/dk) |
| `POST /api/control/request` (10/dk); `respond`, `stop` | Uzak kontrol izin akışı (hepsi `token` ister) |
| `WS /ws/{room_id}/{peer_id}?token=` | Oda sinyalizasyonu |
| `WS /ws/agent/{agent_id}?session_id=&key=` | Ajan kanalı. Anahtar URL'de taşınır; sunucu/proxy erişim logları anahtarı kaydedebilir (bilinen risk; tek kullanımlık ve kısa ömürlü) |
| `WS /ws/control/{session_id}/{peer_id}?token=` | Kontrolcü kanalı |

TTS uçları, TTS servisi hata verirse veya yanıt vermezse `502/504` döner; yapılandırılmamışsa `503`.

---

## 🕹️ Uzak Masaüstü Kontrolü

1. **A**, **B**'ye kontrol isteği gönderir.
2. **B** isteği onaylar. Arayüzde **oturum kodu** ve **ajan anahtarı** gösterilir.
3. **B**, bilgisayarında ajanı başlatır ve bu iki değeri girer:
   - Windows: `windows_agent.bat` · Linux: `linux_agent.sh` (arayüzdeki ajan penceresinden indirilir)
   - ya da: `python agent.py --server wss://<sunucu> --session <oturum> --key <anahtar> --nogui`
     (Canlıda `wss://` kullanın; `ws://` yalnız yerel test içindir. `agent.py`'nin varsayılanı `ws://localhost:8000`.)
4. **A**, B'nin ekranını canlı görür ve fare/klavye ile kontrol eder; her iki taraf da oturumu durdurabilir. Ajan çalışırken fareyi sol üst köşeye götürmek de durdurur (FailSafe).

Ajan gereksinimleri: `pyautogui`, `mss`, `websockets`, `pillow` (Linux'ta ayrıca `python3-xlib`, `python3-tk`, `scrot`).

**Güvenlik:** Ajan anahtarı her oturum için sunucuda üretilir, yalnızca kontrol edilecek tarafa iletilir ve **tek kullanımlıktır**; ajan, hedef onaylamadan bağlanamaz. İzin verilen komutlar: `mouse-move`, `mouse-click`, `mouse-scroll`, `mouse-down`, `mouse-up`, `key-press`, `key-type`, `stop-control`.

---

## 🔒 Güvenlik

- **Token:** `/api/join-token` ile alınır, 1 saat geçerlidir; korumalı uçların hepsi doğrular. Süresi dolan token'lar ve eski kontrol oturumları yalnız yeni bir katılım isteğinde (`/api/join-token`) temizlenir.
- **Kimlik:** `peer_id` sunucuda üretilir; başkası aynı kimlikle bağlanamaz. Odalarda sahip/şifre yoktur: oda kodunu bilen katılabilir.
- **Dosyalar:** yasaklı uzantılar (`.exe .bat .cmd .sh .ps1 .msi .dll .so .dylib .bin .com .scr .vbs .js .jar .py .php .rb`), 1 saat sonra silme; servis açılırken 1 saatten eski dosyalar da silinir.
- **Hız sınırı:** `slowapi` ile uç noktalara göre (yukarıdaki tablo).
- **CORS:** üretimde `ALLOWED_ORIGINS` ile kısıtlanır.
- **CSP:** her yanıtta `Content-Security-Policy`. `connect-src`, `ALLOWED_ORIGINS` adreslerinin `wss://` karşılığını da içerir (iOS 15.3 ve öncesi bunu ister).

---

## 🔧 Sorun Giderme

```bash
docker ps --filter name=nexmeet        # konteyner durumu
docker logs --tail 100 nexmeet         # uygulama logu
docker logs --tail 100 nexmeet-tts     # TTS servisi logu
```

- **Çeviri çalışmıyor (503/502):** `TTS_SERVICE_URL` tanımlı mı, TTS servisi ayakta mı, `TTS_API_KEY` iki tarafta aynı mı?
- **WebSocket kurulamıyor:** nginx'te WebSocket yükseltme başlıkları ve `proxy_read_timeout` kontrol edin. Yalnız iPhone'da oluyorsa yanıttaki `Content-Security-Policy` başlığında `connect-src` içinde sitenin `wss://` adresi var mı bakın; adres `ALLOWED_ORIGINS` içinde olmalıdır.
- **Ajan bağlanamıyor (403):** oturum onaylanmamış, anahtar yanlış ya da anahtar zaten kullanılmış olabilir; yeni bir kontrol isteği başlatın.
- **Dosya 413 hatası:** nginx `client_max_body_size` uygulama sınırından (50 MB) küçük olmasın.
- **Giriş/kayıt 503:** veritabanına bağlanılamıyor. `DB_*` ayarlarını ve `curl -s http://127.0.0.1:8009/api/saglik` yanıtını kontrol edin (`db` alanı `tamam` olmalı).

---

## 🗂️ İlgili

TTS servisi ayrı bir projedir (`nexmeet-tts`): faster-whisper tiny + Argos (TR→EN, yerel) + Kokoro ONNX, yalnızca CPU. Kaynak kodu `tts-service/` altındadır (model dosyaları repoda değildir).

## 🏷️ Lisans

Bu proje NexMeet ekibine aittir. İzinsiz kullanım ve dağıtım yasaktır.

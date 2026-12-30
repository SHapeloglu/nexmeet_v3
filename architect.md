# architect.md — NexMeet (v3) Mimarisi

```
Tarayıcı (frontend/*.html + static/js/app.js, auth.js, hesabim.js)
  │ 0) Üyelik: /api/auth/* → oturum çerezi (30 gün); toplantı için zorunlu
  │ 1) POST /api/join-token → 1 saatlik token + sunucu üretimli peer_id
  │ 2) WS /ws/{room}/{peer}  (sinyalizasyon, chat, durum)
  │ 3) WebRTC P2P (medya; STUN + coturn TURN. Süreli TURN kimlik bilgisi join-token yanıtında gelir)
  ▼
nginx (nexmeet.powerbi.com.tr) → FastAPI backend/main.py + auth.py (Docker konteyneri nexmeet, 127.0.0.1:8009)
  ├─ /api/upload/{room}, /api/download/{file_id}?token, /api/room/{room}/files  → uploads/ (TTL 1 saat)
  ├─ WS /ws/agent/{agent_id}?session_id&key      ← uzak kontrol ajanı (agent.py, kontrol edilen PC). Anahtar URL'de taşınır; sunucu/proxy erişim logları anahtarı kaydedebilir (bilinen risk; tek kullanımlık ve kısa ömürlü)
  ├─ WS /ws/control/{session}/{controller_peer}  ← kontrol eden tarayıcı
  ├─ /api/control/request|respond|stop           ← izin akışı
  ├─ /api/auth/*, /giris, /kayit, /hesabim …     → MySQL (db.py, veritabanı nexmeet) + SMTP (mailer.py)
  └─ /api/tts/synthesize ──HTTP X-API-Key──► nexmeet-tts (Docker konteyneri)
                                                                               faster-whisper tiny (STT, CPU)
                                                                               → Argos Translate (TR→EN, yerel CTranslate2)
                                                                               → Kokoro ONNX (TTS, af_heart)
```

## Backend

- **`backend/main.py`:** oda, sinyalizasyon, dosya paylaşımı, uzak kontrol ve TTS proxy uçları.
- **`backend/auth.py`:** üyelik. Kayıt, e-posta doğrulama, giriş, parola sıfırlama, çıkış, hesap silme ve sayfa yönlendirmeleri. Oturum ve tek kullanımlık token'lar veritabanında tutulur; token'ların yalnız SHA-256 özeti saklanır. Parolalar argon2 ile hash'lenir. Girişte 10 hatalı denemeden sonra hesap 15 dakika kilitlenir. Kilit IP'den bağımsız, hesap bazlıdır; bu, hedefli hesap kilitleme (hizmet reddi) riskidir; bilinen ve kabul edilmiş risk (`backlog.md`, B1).
- **`backend/db.py`:** MySQL bağlantısı (PyMySQL). Tablolar uygulama açılışında oluşturulur. Veritabanına bağlanılamazsa üyelik uçları 503 döner, toplantılar çalışmaya devam eder.
- **`backend/mailer.py`:** doğrulama ve sıfırlama postaları. `MAIL_BACKEND=smtp` (STARTTLS) ya da test için `dosya`.
- **Durum bellekte:** odalar, peer'lar, paylaşılan dosyalar, kontrol oturumları. Tek süreç; yeniden başlatmada sıfırlanır.
- **Join token:** `generate_join_token` / `validate_join_token`. `secrets.token_urlsafe` ile rastgele üretilir, bellekte tutulur, 1 saat geçerlidir ve `user_id` saklar. `SECRET_KEY` kullanılmaz. Süresi dolanlar `cleanup_expired_tokens` ile temizlenir; bu temizlik yalnız yeni katılımda (`/api/join-token`) çalışır. Bir hesap silinince o kullanıcının token'ları da düşer.
- **Join token'ı yalnız doğrulanmış oturum alır;** görünen ad hesaptan gelir, istemciden alınan ad yok sayılır.
- **Dosya:** `validate_file` (uzantı doğrulama; boyut en fazla 50 MB), `auto_delete_file` (`FILE_TTL_SECONDS = 3600`). Servis açılırken 1 saatten eski dosyalar da silinir.
- **Güvenlik katmanları:** `slowapi` ile uç noktalara göre hız sınırı; CORS `ALLOWED_ORIGINS` ile; üyelik uçlarında `origin_kontrol`.
- **CSP ve WebSocket:** `GuvenlikBasliklari` her yanıta CSP ekler. `connect-src` yalnız `'self'` değildir; `ALLOWED_ORIGINS` adreslerinin `wss://` / `ws://` karşılığı da yazılır (`_csp_ws_kaynaklari`). Eski WebKit (iOS 15.3 ve öncesi, WebKit bug 201591) `'self'` ifadesini `wss://` ile eşleştirmez; adres açıkça yazılmazsa iPhone'da odaya bağlanılamaz (2026-12-27'de düzeltildi). Yeni bir alan adı eklenirse `ALLOWED_ORIGINS` içine de eklenmelidir.

## Frontend (`frontend/static/js/app.js`)

- **Izgara ve sabitleme:** `updateGrid` kutuları düzenler. Katılımcı sayısına göre ızgara (`count-N`) ya da sabitleme düzeni (`.pinned-area` + `.sidebar-tiles`). Masaüstünde en fazla 10, mobilde (en fazla 600 px) en fazla 6 kişi sabitlenir; mobilde sabitlenmeyenler altta yatay şeritte görünür. Ev sahibi her istemcide varsayılan olarak sabitlidir, kişi bunu yalnız kendi ekranında kaldırabilir.
- **Kayıt:** `startRecording` ekrandaki düzeni her karede bir tuvale çizer (`kayitKaresiCiz`). Kutuların yeri `getBoundingClientRect` ile okunur, görüntü oranları korunur. Yatay ekranda 1280x720, dikey ekranda 720x1280. Ses: kendi mikrofonumuz ve kutulardaki uzak akışlar Web Audio ile tek karışıma toplanır (`kayitSesiKur`, `kayitSesiniGuncelle`); kayıt sırasında girip çıkanlar otomatik eklenir/çıkarılır. Çizim döngüsü `static/js/kayit-zamanlayici.js` Worker'ıyla (25 fps) sürer, çünkü arka plandaki sekmede `requestAnimationFrame` durur. Arka planda uzak videoların kareleri tarayıcıya bağlı olarak donabilir; sekmeye dönünce uyarı çıkar (`task.md`).
- **Ekran paylaşımı modu:** Başkası ekran paylaşırken (`.screen-share` kutusu; kendi paylaşımımız hariç) `updateGrid` o kutuyu büyük alana alır, diğerleri dar kenar şeridine geçer ve `body.paylasim-modu` sınıfı eklenir. Bu modda üst ve alt çubuk görüntünün üstüne biner, 3 sn hareketsizlikte gizlenir (`body.ui-gizli`); fare/dokunma/tuş ile geri gelir. Kullanıcı elle biri(ler)ni sabitlerse onun seçimi geçerli olur. Paylaşım bilgisi `screen-share-started/stopped` mesajlarıyla ve `media-state` içindeki `screen` alanıyla gider; mevcut katılımcılar yeni gelene `peer-joined` üzerine durumlarını (`media-state`) yollar, böylece paylaşım sürerken katılan da paylaşımı tanır (kutu oluşmadan gelen durum `state.uzakDurum`'da bekler).
- **Bağlantı hataları:** WebSocket açılamazsa neden ekranda gösterilir (`connectWebSocket`).

## Uzak Kontrol

Kontrol edilecek bilgisayarda `agent.py` (Windows `.bat` / Linux `.sh` başlatıcılarıyla) çalışır ve backend'e WebSocket ile bağlanır.

1. Kontrol eden katılımcı istek gönderir; karşı taraf onaylar.
2. Onaydan sonra sunucu oturuma özel, **tek kullanımlık** bir ajan anahtarı üretir. Anahtar yalnız hedefe iletilir ve arayüzde gösterilir.
3. Ajan bu anahtarla bağlanır. Sunucu anahtarı ilk kabulde siler; ikinci bağlantı reddedilir.
4. Fare ve klavye olayları backend üzerinden ajana iletilir. Her iki taraf oturumu durdurabilir.

Ajan iki yerde bulunur: `agent/` (kaynak) ve `frontend/static/agent/` (kullanıcıya indirilen kopya). Ajan değiştiğinde iki yer birlikte güncellenmelidir (2026-11-11 itibarıyla farklılar; bkz. `task.md`).

## Dağıtım

- **Canlı yol Docker Compose;** compose dizini sunucuda `/opt/nexmeet` (repo dışı).
- **Konteyner `nexmeet`:** uvicorn, `127.0.0.1:8009`, ortam `nexmeet.env`, yüklemeler için `./uploads` volume, `restart unless-stopped`. İmaj `python:3.12-slim` üzerine kurulur; repodaki karşılığı `docker/Dockerfile` ve `docker/docker-compose.yml`dir. Etiketler: `nexmeet:latest` (canlıdaki sürüm), `nexmeet:yedek-<TARİH-SAAT>` (her dağıtımdan önce alınan geri dönüş imajı; en son `yedek-20261227-1857`), eski `rollback-*` ve `2026-11-19`. Her dağıtımda kaynak da `/opt/nexmeet/src.yedek-<TARİH-SAAT>` olarak kopyalanır.
- **Konteyner `nexmeet-tts`:** Kokoro ONNX TTS, ortam `tts.env`, `restart unless-stopped`. Kaynağı repoda: `tts-service/` (`Dockerfile.tts`, `main.py`). Model dosyaları repoda değildir.
- **Ağlar:** `nexmeet` (dahili) ve dış `ortak-db` (üyelik veritabanı `mysql-ortak`).
- **Konteyner `coturn`:** TURN sunucusu; kimlik bilgileri `TURN_SECRET` ile HMAC üretilir (`turn_ice_sunuculari`).
- **Otomatik uyku (AutoSleep):** sunucuda çalışır; uygulamanın dışındadır. `nexmeet` için bekleme süresi 30 dakikadır; boştayken konteynerin `Exited` görünmesi normaldir, ilk HTTP isteğinde uyanır.
- **Test ortamı:** `https://testmeet.powerbi.com.tr` → nginx `testmeet` sitesi → `127.0.0.1:8012`; konteyner ve compose projesi `nexmeet-test` (`/opt/nexmeet-test`), veritabanı `nexmeet_test`, posta `MAIL_BACKEND=dosya` (kutu konteyner yeniden oluşunca silinir). TURN ve TTS canlıdakiler paylaşılır; AutoSleep yönetmez. Yeni dallar önce burada denenir, canlıya kullanıcı onayıyla alınır (`session.md`, 2026-12-23).
- **Eski systemd birimleri** (`nexmeet.service`, `nexmeet-tts.service`) ve `/root/nexmeet`, `/root/nexmeet-tts` kaldırıldı (yedek sunucuda `/root/backups/`).

## Mimari Kararlar

- **P2P medya, sunucu yalnız sinyalizasyon:** sunucu maliyeti düşük; çok katılımcıda tarayıcı yükü artar (SFU yok).
- **Çeviri ayrı servis:** ağır modeller backend'i bloklamasın. v2'de GPU EC2 + ses klonlama planlandı; v3'te maliyet için CPU Kokoro'ya inildi.
- **Çeviri yerel (Argos):** Google çeviri, sunucu IP'sini engelleyince (2026-10-16) yerel Argos modeline geçildi.
- **TURN (coturn), süreli kimlik bilgisiyle:** sabit TURN kimlik bilgisi 2026-11-09'da kaldırıldı; şimdi `TURN_SECRET`'tan türetilen 1 saatlik HMAC kimlik bilgisi join-token yanıtıyla verilir. Sır tarayıcıya gitmez. `TURN_HOST` / `TURN_SECRET` boşsa yalnız STUN kullanılır.
- **Bellekte durum:** basitlik; yatay ölçekleme yok.

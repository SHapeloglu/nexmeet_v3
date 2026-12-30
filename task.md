# task.md — NexMeet (v3) Görevleri

## 🔜 Sıradaki

- [ ] 🟠 **Test ortamı doğrulaması (`testmeet.powerbi.com.tr`):** Kurulum 2026-12-23'te tamam (`nexmeet-test`, `nexmeet_test`). Test kullanıcılarıyla kayıt/doğrulama ve yeni dalların denemesi bekliyor.
- [ ] 🟠 **Kayıt düzeni:** Dal `fix/kayit-duzeni`: kayıt ekrandaki düzeni ve oranları korur. testmeet'te gerçek toplantıyla deneme ve canlıya alma bekliyor.
- [x] 2026-12-30 ✅ ~~**Kayıtta diğer katılımcıların sesi yok**~~ — dal `fix/kayit-duzeni`: tüm katılımcıların sesi Web Audio ile karıştırılıp kayda giriyor, kayıt sırasında girip çıkanlar da (3 frekanslı sahte akışla doğrulandı). Gerçek toplantıda denenmedi.
- [ ] 🟠 **Sekme arka plandayken kayıt görüntüsü:** Çizim döngüsü artık Worker zamanlayıcısıyla (kısılmaz, CSP altında çalıştığı denendi). Ama tarayıcı arka plandaki sekmede uzak videoların karelerini yenilemeyi bırakabilir; bu denenemedi. Gerçek toplantıda NexMeet sekmesini arka plana alıp kayıt alınmalı. Dönüşte kullanıcıya uyarı çıkar.
- [ ] 🟠 **Ekran paylaşımı düzeni:** Dal `feat/ekran-paylasimi-duzeni` (PR #52 üzerine, taslak PR): paylaşılan ekran tüm alanı kaplar, kenarda dar şerit, çubuklar 3 sn sonra gizlenir; geç katılan da paylaşımı görür. Başsız Chrome'da denendi; testmeet'te gerçek paylaşımla deneme ve canlıya alma onayı bekliyor (önce PR #52).
- [ ] 🟠 **iPhone'da odaya bağlanamama:** Neden CSP `connect-src` (iOS 15.3 ve öncesi). PR #51 ile düzeltildi, 2026-12-27'de canlıda. Gerçek iPhone'da doğrulama bekliyor.
- [ ] 🟡 **5. katılımcı kutusu oluşmuyor:** Üst çubukta "5 kişi", ekranda 4 kutu. Tekrar üretilemedi.
- [ ] 🟡 **PR #47 (`feat/oda-kodu-min`) açık:** Elle yazılan oda kodu en az 8 karakter (yalnız tarayıcı). Sunucu kuralı için testlerdeki kısa kodlar güncellenmeli.
- [ ] 🟡 **Oda kodu büyük-küçük harf:** `Cc`/`CC` ayrı oda. Büyük-küçük harf duyarsızlaştırma kararı bekliyor.
- [ ] 🟡 **Statik dosya önbelleği:** Sunucu `Cache-Control` göndermiyor; eski JS/CSS önbellekten gösterilebiliyor. Kısa süreli önbellek önerildi, onay bekliyor.
- [ ] 🟡 **Hesaplanmış kutu düzeni (Zoom benzeri):** Önerildi, uygulanmadı.
- [ ] 🟡 **Oda sahibi pini:** Yalnız kendi ekranında kaldırılabilir; sunucu zorlamaz. Meet'teki "herkes için" pinine benzemiyor, bilinçli karar.
- [x] 2026-12-23 ✅ ~~**Test ortamı kurulumu**~~ — sertifika, nginx (`testmeet` → 127.0.0.1:8012), `nexmeet_test` veritabanı, `nexmeet-test` konteyneri (`/opt/nexmeet-test`), dosya tabanlı posta. Canlıya dokunulmadı.
- [x] 2026-12-23 ✅ ~~**AutoSleep uyutma eşiği**~~ — `nexmeet` girişleri 30 dk (`zaman_asimi: 1800`). Oda kopmalarının bir kısmı uyutma/uyandırmaya bağlı (13:46–13:48).
- [x] 2026-12-18 ✅ ~~**Mobil sabit düzen**~~ — PR #49 (kenar çubuğu alt şerit, en fazla 6 sabit).
- [x] 2026-12-18 ✅ ~~**Kenar çubuğu taşması**~~ — PR #48.
- [x] 2026-12-18 ✅ ~~**Oda sahibi varsayılan pini**~~ — PR #46 (önce #45 yanlış dala birleşti).
- [x] 2026-12-18 ✅ ~~**Çoklu pin (en fazla 10)**~~ — PR #44.

- [x] 2026-12-17 ✅ ~~**Alan adı değişikliği**~~ — canlı adres `nexmeet.powerbi.com.tr` (DNS A kaydı eklendi). `PUBLIC_BASE_URL` ve `ALLOWED_ORIGINS` yeni adrese çevrildi, konteynerler başlatıldı, duman testi geçti.
- [ ] 🟠 **Yeni adla mail testi:** doğrulama ve sıfırlama mailleri yeni bağlantılarla gönderilip tarayıcıda denenecek.
- [ ] 🟠 **Tarayıcıda uçtan uca test (yeni adres):** giriş, toplantı, yükleme, sohbet, TTS. Sunucu tarafı duman testi 2026-12-15'te geçti.
- [x] 2026-12-15 ✅ ~~**nginx günlük izni**~~ — `nexmeet_access.log` 640 www-data:adm yapıldı; yazma doğrulandı.
- [ ] 🟡 **Flaky test:** `test_onayli_oturumda_hedef_ayrilinca_oturum_silinir` ws kapanışı ile sunucu temizliği arasında yarış var; bir çalıştırmada başarısız oldu.
- [ ] 🟠 **Ajan kopyaları ayrışmış:** `frontend/static/agent/agent.py` (indirilen kopya: `--key-file`, `NEXMEET_AGENT_KEY`, anahtar maskeleme) `agent/agent.py` kaynağından yeni; kaynak bu sürüme getirilmeli. 2026-10-18'deki "eşitlendi" notu artık geçerli değil. PR #24 (`fix/ajan-kopyalari-esitle`) açık; uçtan uca kontrol testinden sonra birleşecek.
- [ ] 🟠 **Eski TURN alan adı geçmişte:** `TURN_URLS = 'turn:nexmeet.powerbi.com.tr:3478'` satırı eski commit'lerde duruyor. Parola ve IP'ler temizlendi, alan adı temizlenmedi. Karar bekliyor: geçmiş yeniden yazılıp zorla yüklensin mi?
- [x] 2026-11-19 ✅ ~~**Kökteki `start.bat` eski kopya**~~ — kişisel Windows yolu içeriyordu; kullanıcı onayıyla silindi. Tek kopya `scripts/start.bat`.
- [ ] 🟠 **Mail teslimi ve bağlantılar test edilmedi:** canlıda SMTP ile doğrulama ve sıfırlama mailleri gönderildi (2026-11-19, `mail_log` kayıtları). Mailin kutuya ulaştığı ve bağlantıların açıldığı henüz doğrulanmadı; bağlantılar DNS kaydı eklenmediği için açılamadı ve süreleri dolmuş olabilir. Bkz. DNS maddesi.
- [ ] 🟡 **Parola sıfırlama yanıt metni yanlış:** `POST /api/auth/sifre-unuttum` "Doğrulama e-postası gönderildi (kayıtlıysa)." diyor; sıfırlama metni olmalı. Kod düzeltmesi bekliyor.
- [x] 2026-11-09 ✅ ~~**Git geçmişinde kişisel veri ve eski TURN parolası**~~ — `uploads/` (özgeçmiş PDF/JPG), eski TURN parolası ve eski public IP'ler tüm dallardan çıkarıldı; `git filter-repo` ile yeniden yazıldı ve zorla yüklendi. Yedek: yerelde ayna klon (`~/nexmeet-backup-20261109-2321-mirror.git`).
- [x] 2026-11-09 ✅ ~~**TURN fiilen yok**~~ — sabit kullanıcı/şifre `app.js`'ten kaldırıldı (PR #7); yalnız STUN kullanılıyor. Coturn kurulumu `backlog.md`'de.

- [x] 2026-10-18 ✅ ~~**Uzak kontrol bozuk**~~ — kök neden: `/ws/{room_id}/{peer_id}` rotası `/ws/agent/{id}`'yi gölgeliyordu (ajan rotası öne alındı); ayrıca ajan artık oturuma özel tek kullanımlık `agent_key` ile bağlanıyor (hedef onayladıktan sonra, yalnız hedefe iletilir, arayüzde gösterilir); `.bat`/`.sh`/GUI `--key` alıyor, Uçtan uca denendi (geçici portta). Kod sonradan repoya alındı (PR #6). (#64) (harici not, repoda yok)
- [x] 2026-10-16 ✅ ~~**Çeviri bozuk**~~ — yerel Argos modeline geçildi (`/root/nexmeet-tts`). Eski not: `nexmeet-tts` GoogleTranslator → sunucu IP'si Google captcha'sında, `TooManyRequests`. Resmi API ya da yerel çeviri modeli. (#64) (harici not, repoda yok)
- [x] 2026-10-18 ✅ ~~TTS proxy hata yönetimi~~ — ortak `_tts_istek`: 502/503/504 + ön yüzde toast.
- [x] 2026-10-18 ✅ ~~`/api/control/stop` 401~~ — `app.js` iki çağrıya `token` eklendi (stop 200 döndü).
- [x] 2026-10-18 ✅ ~~peer_id taklidi~~ — `/api/join-token` peer_id'yi sunucuda üretir; `/api/room/{id}/info` yalnız sayı döner. (Oda sahibi/şifresi hâlâ yok: odayı bilen katılabilir.)
- [x] 2026-10-18 ✅ ~~Dosya sınırı~~ — `MAX_FILE_SIZE_MB` 50'ye çekildi (kod varsayılanı, `.env.example`, canlı `.env`).
- [x] 2026-10-18 ✅ ~~Yetim dosyalar~~ — başlangıçta 1 saatten eski `uploads/` dosyaları silinir. Repoda izlenen 2 eski kullanıcı dosyası 2026-11-09'da git'ten de çıkarıldı.
- [x] 2026-10-18 ✅ ~~Küçükler~~ — WS genel hata yolunda `peer-left` yayınlanır; eski kontrol oturumları ve token'lar `cleanup_expired_tokens` ile temizlenir (`created_at`, 1 saat); `control_endpoint` token peer_id'sini kontrolcüyle karşılaştırır.

- [x] 2026-10-18 ✅ ~~README güncel değil~~ — yukarıdakiyle kapandı.
- [x] 2026-10-18 ✅ ~~Public repodan `uploads/` dosyaları çıkarıldı~~ (`git rm --cached`). Git geçmişinden de çıkarıldı (2026-11-09, yukarıdaki kayıt).
- [x] 2026-10-18 ✅ ~~README yeniden yazıldı~~ (canlı mimari, IP'ler çıkarıldı, ajan anahtarı, 50 MB, TTL); `requirements.txt`'e eksik `slowapi`/`httpx`/`python-dotenv` eklendi.
- [x] 2026-11-09 ✅ ~~Kullanılmayan kodu temizle~~ — `backend/tts/` ve `backend/app.js` PR #7 ile silindi; `docker/backend/` PR #4 ile silindi.
- [x] 2026-11-09 ✅ ~~Sunucudaki TTS API anahtarı zayıf~~ — 64 hex anahtar üretildi; `nexmeet.env` ve `tts.env` eşleşiyor. Yanlış anahtar 401, yeni anahtar 200 döndü. Eski env yedekleri silindi.

## 🚀 Dağıtım — Açık İşler

Canlı dağıtım Docker Compose (`/opt/nexmeet`); repo ile sunucu arasındaki farklar burada takip edilir.

- [x] (a) Sunucu kodu GitHub'a alındı (PR #6) ve güvenlik düzeltmeleriyle yeniden dağıtıldı (`nexmeet:2026-11-08` (sonra 2026-11-09 ile değiştirildi), eski imaj `nexmeet:rollback-2026-10-21`)
- [x] (b) TTS servisi kaynağı repoya eklendi (PR #5, `tts-service/`)
- [x] (c) Üyelik veritabanı bağlantısı doğrulandı (konteyner logu); SMTP açık, yukarıya bkz.
- [x] (d) Eski systemd birimleri kaldırıldı: `nexmeet.service`, `nexmeet-tts.service`, `/root/nexmeet` (yedek sunucuda)
- [x] (e) 2026-11-19 canlıya dağıtım (main `3324510`, `nexmeet:2026-11-19`). Canlı artık main ile aynı kodu çalıştırıyor.
- [x] (f) 2026-12-15 canlıya dağıtım: PR #26–#30 main'de; `nexmeet` ve `nexmeet-tts` yeniden derlendi (rollback etiketleri `*:rollback-2026-12-15`); `nexmeet.env` içinde `TRUSTED_PROXY_HOPS=1`; nginx `nexmeet_gizli` log biçimi (sorgu dizgisi kaydedilmiyor).
- [ ] 🟠 **Uçtan uca kontrol testi:** Uzak masaüstü akışı (gerçek ajan + iki tarayıcı) canlıda denenmedi. Kod düzeyinde ve birim testleriyle doğrulandı.
- [ ] 🟡 **Sunucu temizliği:** `/opt/nexmeet/yedek-20261119/` tutuluyor. `nexmeet:2026-11-19` imajı da geri dönüş için duruyor. Silme kararı yeni sürüm doğrulandıktan sonra verilecek. Disk %93 dolu.
- [x] 2026-12-15 ✅ ~~**Test hesabı temizliği**~~ — 2026-11-19 test kullanıcısı ve bağlı oturum/doğrulama kayıtları silindi; `/tmp/nm-mailtest-*` ve `/tmp/nm-verify.log` kaldırıldı. `mail_log` kayıtları bilerek duruyor.
- [x] 2026-12-15 ✅ ~~**Rollback imajları**~~ — `nexmeet:rollback-2026-12-15` ve `nexmeet-tts:rollback-2026-12-15` etiketleri silindi. Eski `rollback-2026-10-21/11-08/11-09` etiketleri sunucuda zaten yoktu.

## 🚧 Devam Eden

- [ ] **B1: IP'den bağımsız hesap kilidi** — KARAR: bu turda değiştirilmedi; kabul edilmiş risk. Gerekçe: kilidi IP'ye bağlamak yeni şema ve akış değişikliği gerektirir (backlog'da ayrıca). Kaynak: `backend/auth.py` `_basarisiz_giris` (satır 294), `_giris_islem` (satır 483, çağrı 496).
- [ ] 🟠 **B4: mail kotası yarışı** — KABUL EDİLDİ, bilinen risk. Eşzamanlı istekler SMTP süresince kotayı en fazla 5+N-1 aşabilir. Kaynak: `backend/auth.py` `_mail_kotasi_var` (satır 236), `_mail_kaydet_islem` (satır 253), `_postalari_gonder` (satır 306-309, kayıt yalnız gönderim başarılı olunca).
- [ ] 🟠 **Mail gerçek akış testi:** Sıradaki bölümündeki mevcut madde; değiştirilmedi, 🟠 öncelik korunuyor.

## ✅ Tamamlanan

- [x] 2026-11-19 ✅ — Canlıya dağıtım: `nexmeet:2026-11-19` ve `nexmeet-tts:latest` (`64a7ddc59a5e`) main `3324510` kaynağından derlendi; konteynerler yeniden oluşturuldu. Geri dönüş: `nexmeet:rollback-2026-11-09`, `nexmeet-tts:rollback-2026-11-19`. Eski kaynak `/opt/nexmeet/yedek-20261119/`. Dağıtım öncesi 62 test geçti; duman testi geçti. Bellekteki join token'lar ve kontrol oturumları sıfırlandı.
- [x] 2026-11-18 ✅ — PR #16–#21 main'e birleşti: belge tutarlılığı (#16, #17), JSDoc ve kullanılmayan alan (#18; F1), kontrol iptal bildirimi (#20; A2b), kontrol soketine token ve kare/bildirim işleyicisi (#19; kontrol özelliği önceden çalışmıyordu), 15 yeni test (#21; C10). Birleşik ağaçta 62 test geçti.
- [x] 2026-11-13/14 — PR #13 (stop-control yetkisi, peer ayrılınca kontrol iptali, yükleyen adı token'dan, MIME belgesi), PR #14 (TTS CORS kaldırıldı, dosya sınırı 50 MB), PR #15 (doğrula ve sıfırla hız sınırı, kota yalnız başarılı gönderimde) main'e birleşti. Birleşik ağaçta geçici MySQL ile 47 test geçti (sunucuda, işlem sonrası silindi).

- [x] 2026-11-11 — `architect.md`, `README.md`, `CLAUDE.md`, `backlog.md`, `task.md` ve `session.md` kodla karşılaştırılıp güncellendi (üyelik katmanı, Argos çeviri, yalnız STUN, ajan anahtarı, test komutu, `uploads/` durumu). PR #12 (`docs/gecmis-temizligi`) ile birleştirildi.

- [x] 2026-11-09 — Hesap silme (PR #2) birleşti; 47 test (`tests/`) geçti (geçici MySQL konteyneri, sunucuda, işlem sonrası silindi). Main sürümü `nexmeet:2026-11-09` olarak dağıtıldı; önceki imaj `nexmeet:rollback-2026-11-08`. TURN kimlik bilgisi ve hesap silme artık canlıda.
- [x] 2026-11-09 — Sunucu kodu repoya alındı (PR #6); docs, temizlik, TTS kaynağı ve TURN düzeltmesi PR #3, #4, #5, #7 ile birleşti. Canlı TTS anahtarı yenilendi; eski systemd birimleri ve `/root/nexmeet`, `/root/nexmeet-tts` yedek alınıp kaldırıldı (yedekler `/root/backups/`).

- [x] 2026-10-21 — E-posta doğrulamalı üyelik: kayıt, doğrulama, oturum (30 gün), parola sıfırlama, hesap silme, join-token'ın hesaptan ad alması; 45 test geçti (`tests/`). Commit edildi, push/dağıtım yok.
- [x] 2026-10-05 — Çalışma dosyaları kod ve canlı servisler incelenerek yeniden yazıldı
- [x] 2026-07-20 — Ajan token doğrulaması, dosyaların otomatik silinmesi, TTS'e doğrudan metin desteği
- [x] 2026-06-25 — Backend + TTS proxy, uzak kontrol ajanı

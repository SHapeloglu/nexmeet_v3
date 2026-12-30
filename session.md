# session.md — NexMeet (v3) Oturum Günlüğü

---

## 2026-10-05

- Şablondan üretilmiş çalışma dosyaları kod ve canlı servisler incelenerek yeniden yazıldı.
- Tespitler: README EC2/GPU mimarisini ve IP'leri anlatıyor (repo public); canlı sistem Contabo'da, Kokoro CPU; `uploads/` içinde 2 kullanıcı dosyası izleniyor; `backend/tts`, `backend/app.js`, `docker/` kalıntı.

---

## Önceki Çalışmalar (git geçmişinden)

- **2026-07-20** — Ajan token doğrulama, otomatik dosya silme, TTS text desteği.
- **2026-06-25** — Backend initial commit + yüklemeler (v2 ile aynı temel).
- **2026-05-14** — İlk commit (v1 temeli).

---

### Kayıt Şablonu

```markdown
## YYYY-AA-GG
**Yapılanlar:** ...
**Kararlar / neden:** ...
**Açık sorunlar:** ...
**Sıradaki adım:** ...
```

## 2026-10-16 — Hata incelemesi (kod okuma + canlı deneme)

- Uzak kontrol: indirilen ajan `/ws/agent`'a parametresiz bağlanıyor → 403 (canlıda denendi). Çeviri: Google IP'yi captcha'ya düşürmüş, `TooManyRequests`; backend TTS hatasında `response.json()` ile 500. `/api/control/stop` ön yüzden tokensiz → 401. peer_id taklidi mümkün. nginx 50M ↔ uygulama 100 MB. Ayrıntı `task.md` ve `/root/topluisler.md` #64. Kod değiştirilmedi.
- AutoSleep 20 dk'ya indirildi; toplantı sürerken açık WebSocket olduğu için uyutmuyor (kontrol edildi).

## 2026-10-21 — E-posta doğrulamalı üyelik (dal `uyelik`, canlıya alınmadı)

**Yapılanlar:** Giriş yapmayan kullanıcı oda ve ana sayfaya giremiyor (girişe yönlenir). Kayıt (ad soyad, e-posta, parola), 24 saatlik tek kullanımlık e-posta doğrulama, 30 gün sabit oturum çerezi, parola sıfırlama (1 saat), çıkış, hesap silme eklendi. `join-token` yalnız doğrulanmış oturuma verilir ve adı hesaptan alır. Veritabanı MySQL (PyMySQL), parolalar argon2. Testler (45 adet) tek kullanımlık `mysql:8.0` konteynerinde geçti; yerelde uvicorn 127.0.0.1:18009 üzerinde curl ile kayıt→doğrulama→giriş→join-token→çıkış akışı çalıştırıldı.

**Kararlar / neden:** Kayıt ve sıfırlama yanıtı kayıtlı olup olmadığını göstermez; mail arka planda gönderilir (zamanlama sızıntısı azalır). Sıfırlama, e-posta sahipliğini kanıtladığı için hesabı doğrulanmış sayar. Kayıtlı e-postaya yapılan kayıt sessizce yok sayılır (parola değiştirilemez). Giriş ucu `yonlendirme` değerini sunucuda doğrular.

**Açık sorunlar:** Canlı veritabanı ve SMTP ayarları yok; canlıya dağıtım yapılmadı. Hesap silme için arayüz yok (yalnız uç). Tarayıcıda (gerçek kamera/mikrofon ve düğmeler) elle test edilmedi. Parolasız oturum düşürme ve IP başına hız sınırı, nginx arkasında `X-Forwarded-For` ile doğru IP'ye dayanır (uvicorn varsayılanı).

**Sıradaki adım:** Canlı DB kullanıcısı ve SMTP kurulumu; tarayıcı testi; dağıtım kararı.

## 2026-11-08 — 2026-11-09 — Canlı sunucu denetimi, dağıtım ve repo senkronu

**Yapılanlar:**
- Sunucu (Contabo) salt okunur incelendi. Canlı kurulum Docker Compose (`/opt/nexmeet`); eski systemd birimleri disabled/inactive idi.
- Canlı kod repoya alındı (PR #6). Docker imajında dosya indirme güvenlik başlıkları (`Content-Security-Policy: sandbox`, `nosniff`) yoktu; yeni imaj `nexmeet:2026-11-08` ile dağıtıldı. Eski imaj `nexmeet:rollback-2026-10-21` olarak saklandı.
- Eski systemd birimleri ve `/root/nexmeet`, `/root/nexmeet-tts` yedek alınıp (`/root/backups/`) kaldırıldı.
- Repo: `docker/` canlı kurulumla hizalandı (PR #3), `docker/backend/` kaldırıldı (PR #4), TTS kaynağı `tts-service/` altına eklendi (PR #5), TURN sabitleri ve `backend/tts/`, `backend/app.js` kaldırıldı (PR #7).
- TTS API anahtarı 48 karakterden 64 hex karaktere yenilendi; yanlış anahtar 401, yeni anahtar 200.

**Kararlar / neden:**
- Güvenlik düzeltmesi için yeni imaj eski imajın yanında etiketlendi; geri dönüş tek komutla mümkün.
- TURN sunucusu yok ve 3478 dinlenmiyor; sabit kimlik bilgisi kaldırıldı, yalnız STUN kaldı.
- Dağıtım sırasında TTS anahtarı, konteynerler durdurulmuş halde yeniden oluşturularak değiştirildi; AutoSleep'in `docker start`'ı yeni ortam değişkenlerini kullanır.
- Git geçmişi yeniden yazılmadı: özgeçmiş verisi ve eski TURN parolası geçmişte duruyor. Public repo için ayrı onay gerekiyor.

**Açık sorunlar:**
- SMTP ile gerçek mail gönderimi test edilmedi.
- PR #2 (`hesap-sil`) incelemede; `auth.py` değiştiriyor.
- Testler (`tests/`) MySQL gerektiriyor, çalıştırılmadı.
- Konteynerler şu an açık; AutoSleep boşta kalınca durduracak.

**Sıradaki adım:** PR #2 incelemesi sonucuna göre birleştirme; SMTP testi; git geçmişi temizliği için onay.

## 2026-11-09 — Kontrol, test ve dağıtım (17:00'a kadar devralındı)

**Yapılanlar:**
- PR #2 (hesap silme) birleşti (`649414b`). İnceleme bulguları düzeltildi: `/hesabim` yönlendirmesi, silinen hesabın join token'larının iptali, endpoint'e oran sınırı, `mail_log` temizliği.
- `main` testleri çalıştırıldı: geçici `mysql:8.0` konteyneri (`127.0.0.1:33999`, sunucuda), 47 test geçti. Konteyner, kopya dizin ve parola dosyası işlem sonunda silindi.
- Canlı imaj `main`'den yeniden üretildi (`nexmeet:2026-11-09`, `4a7d826f3426`). İçerikte CSP başlığı, hesap silme ucu, `hesabim.html` var; TURN kimlik bilgisi yok.
- Dağıtım: `nexmeet:latest` yeni imaja geçti. Önceki imaj `nexmeet:rollback-2026-11-08` olarak saklandı; `nexmeet:rollback-2026-10-21` duruyor.
- Duman testi (konteyner ayağa kalktıktan sonra): `/giris` 200, `/` ve `/hesabim` oturumsuz yönlendirme, `/api/ben` ve hesap silme 401, dış HTTPS `/giris` 200.
- SMTP sunucusuna bağlantı, STARTTLS ve AUTH teklifi doğrulandı; mail gönderilmedi.

**Kararlar / neden:**
- Dağıtım, daha önce onaylanan güvenlik düzeltmesinin üzerine main'in test edilmiş sürümünü eklemek için yapıldı; hesap silme ve TURN kaldırma canlıya gelsin diye. Eski imaj geri dönüş için saklı.
- Git geçmişi yeniden yazılmadı: özgeçmiş verisi ve eski TURN parolası hâlâ geçmişte. Force-push, public repo için açık onay gerektiriyor.

**Açık sorunlar:**
- Kayıt/parola sıfırlama mailinin gerçekten ulaştığı denenmedi.
- Tarayıcıda hesap silme ve giriş akışı elle denenmedi.
- Git geçmişi temizliği onay bekliyor.
- Konteynerler şu an durmuş (AutoSleep); smoke testten sonra uyku moduna geçti.

**Sıradaki adım:** Git geçmişi temizliği için karar; gerçek mail akışının elle denenmesi.

**Ek kontrol (aynı gün, ikinci tur):**
- `task.md` notu eski TURN parolasını düz metin olarak yeniden yazmıştı; PR #10 ile kaldırıldı. Ağaçta parola yok; yalnız git geçmişinde duruyor (geçmiş temizliği hâlâ onay bekliyor).
- TTS kaynağı `tts-service/` altına taşındığı hâlde CLAUDE.md, README.md, architect.md ve `docker/docker-compose.yml` "repoda yok" diyordu; düzeltildi.
- Yerel git deposunda kesinti sırasında 3 sıfır baytlık nesne dosyası ve bozuk bir uzak-izleme referansı oluştu. Dosyalarda veri yoktu; silinip uzaktan yeniden çekildi, `git fsck` temiz. Uzaktaki depo etkilenmedi.
- Sunucu denetimi temiz: artık dizin/test konteyneri yok, iki yedek `gzip -t` ile sağlam, TTS anahtarı iki env'de eşleşiyor, env izinleri 600, nginx geçerli, sertifika 2027-01-04'e kadar geçerli.



## 2026-11-09 — Git geçmişi temizliği

**Yapılanlar:**
- Kullanıcı onayıyla geçmiş yeniden yazıldı: `uploads/` (özgeçmiş PDF ve JPG), eski TURN parolası ve iki eski public IP tüm dallardan kaldırıldı.
- Yedek: ayna klon `~/nexmeet-backup-20261109-2321-mirror.git` (eski geçmişi içerir; yalnızca yerelde).
- 11 dal zorla yüklendi. Commit sayısı 47 korundu. PR ref'leri (`refs/pull/*`) GitHub tarafından yönetildiği için yüklenmedi.
- Yerel `main` ve uzak `origin/main` aynı SHA'da.

**Açık / bilinen:**
- Yerel çalışma ortamının `refs/t3/orchestration-v2/*` kontrol noktaları eski geçmişe işaret ediyor. Uzağa hiç gönderilmedi; araç kendi yönettiği için silinmedi.
- Commit yazarı e-postaları metadata olarak kalır (kişisel veri içeriği temizlendi, yazar bilgisi değil).
- GitHub'ın önbelleğindeki eski görünümler için destek talebi gerekebilir.

## 2026-11-11 — Doküman senkronu ve geçmiş kontrolü

**Yapılanlar:**
- `architect.md`, `README.md`, `CLAUDE.md`, `backlog.md`, `task.md` kodla karşılaştırılıp güncellendi. Eksikler: üyelik katmanı (auth/db/mailer) belgede yoktu; çeviri hâlâ "GoogleTranslator" yazıyordu (Argos'a geçildi); TURN "STUN/TURN" yazıyordu (yalnız STUN); `CLAUDE.md`'deki `uploads/` ve `backend/tts/` notları eskiydi; frontend satır sayısı (~1.650 → ~2.050) ve proje yapısı güncel değildi.
- `backlog.md`'ye iki fikir eklendi: hesabım için parola değiştirme, CI'da test çalıştırma.
- `CLAUDE.md`'ye test komutu ve üyelik/posta ortam değişkenleri eklendi.
- Önceki bağımsız geçmiş doğrulaması (ajan `ae2eb94c58f1f9f0c`) tamamlanmadan durdu. Yerine yerel kontroller yapıldı (aşağıda).

**Bulgular:**
- Ajan kopyaları ayrışmış: `frontend/static/agent/agent.py` (indirilen) kaynak `agent/agent.py`'den yeni (`--key-file`, `NEXMEET_AGENT_KEY`, anahtar maskeleme). 2026-10-18'deki "eşitlendi" notu artık geçerli değil.
- Geçmişte eski TURN alan adı `nexmeet.powerbi.com.tr` (`TURN_URLS` satırı) duruyor. Parola ve IP'ler temizlendi; alan adı temizlenmedi.
- Kökteki `start.bat` kişisel Windows yolu içeriyor ve `scripts/start.bat` ile ayrışmış.
- Yerel kontroller: `uploads/` dal, uzak ve etiketlerde hiç commit içermiyor; çalışma ağacında yok. Yerel `refs/t3/*` hariç tutulduğunda geçmişte `turn:` ya da `3478` içeren 15 satırın tamamı yukarıdaki TURN alan adı ile ilgili eski/kaldırılmış satırlar.

**Kararlar / neden:**
- Belgeler kodla eşleşecek şekilde yazıldı; kod değiştirilmedi.
- Değişiklikler `docs/gecmis-temizligi` dalına commit edilip push edildi; PR #12 kullanıcı isteğiyle `main`'e merge edildi (merge commit).
- Geçmişteki TURN alan adı ve kökteki `start.bat` için karar kullanıcıya bırakıldı; ikisi de geri alınamayan ya da repo değiştiren işlemler.

**Açık sorunlar:**
- Ajan kaynağı ve indirilen kopya eşitlenmedi.
- Geçmişteki TURN alan adı için yeniden yazma kararı bekliyor.
- Gerçek mail akışı ve tarayıcı testi yapılmadı.

**Sıradaki adım:** Kullanıcı kararları (TURN alan adı, kökteki `start.bat`); ajan kopyasının eşitlenmesi.

## 2026-11-12 — 2026-11-14 — Doğrulama, düzeltme ve birleştirme

**Yapılanlar:**
- 37 iddia (backend, üyelik, TTS/ön yüz/ajan/dağıtım) bağımsız doğrulayıcıyla kanıt satırıyla incelendi: 34 doğru, 2 kısmi, 1 reddedildi.
- 3 düzeltme dalı (W1, W2, W3) ayrı alt ajanlarla yapıldı; her biri doğrulayıcıdan geçti. W2 eski main'den (`89fd360`) çıktığı için güncel `origin/main`'e yeniden uygulandı.
- Birleşik ağaçta geçici MySQL ile 47 test geçti. Test konteyneri ve geçici dizin silindi. Canlı konteynerlere dokunulmadı (Exited durumunda kaldı).
- PR #13, #14, #15 açıldı, bağlandı ve merge commit ile birleştirildi.

**Kararlar / neden:**
- B1 (IP'den bağımsız hesap kilidi) bu turda değiştirilmedi; kabul edilmiş risk. Kilidi IP'ye bağlamak yeni şema ve akış değişikliği gerektirir (backlog'da ayrıca).
- B4 (mail kotası yarışı) kabul edildi; bilinen risk olarak kayıtlı.
- A6: MIME doğrulaması uygulanmadı, ölü kod kaldırıldı; belgeler "uzantı doğrulama" diyor.
- Birleştirme kapısı kullanıcı tarafından lidere devredildi.

**Açık sorunlar:**
- B1, B4 (kayıtlı risk).
- C10: upload, kontrol yetkisi, peer ayrılması testleri henüz yazılmadı.
- A2b: peer ayrılınca kontrolcüye bildirim yok.
- F1: `app.js:1163` JSDoc "100 MB" diyor; `app.js:1196` kullanılmayan `uploader_name` alanı.
- Canlıya alma kararı: PR #13-15 main'de, canlı sunucu bu sürümü henüz çalıştırmıyor.
- Mail gerçek akış testi.

**Sıradaki adım:** D2 (belgelerin düzeltilmesi), sonra C10, A2b, F1 dalları; ardından canlıya alma kararı.

## 2026-11-18 — 2026-11-19 — Belge/kod düzeltmeleri, test ve canlıya dağıtım

**Yapılanlar:**
- PR #16–#21 main'e birleşti (belgeler, F1, A2b, kontrol soketi token'ı, 15 yeni test). Birleşik ağaçta geçici MySQL ile 62 test geçti.
- Kontrol özelliğinin main'de çalışmadığı doğrulandı: kontrol soketi token'sız açılıyordu ve kare işleyicisi yoktu. Düzeltildi (PR #19). Uçtan uca denenmedi.
- Canlı sunucu erişilemez kaldı (SSH zaman aşımı) bir süre; sonra erişildi. Testler sunucuda `nohup` ile arka planda çalıştırıldı ve tamamlandı (62 geçti), geçici MySQL ve dizin temizlendi.
- Canlıya dağıtım: sunucudaki `src/` ve `tts/` yedeklendi (`/opt/nexmeet/yedek-20261119/`), main kaynağıyla eşitlendi; `nexmeet:2026-11-19` ve `nexmeet-tts:latest` derlendi; `docker compose up -d` ile yeniden oluşturuldu.
- Geri dönüş imajları etiketlendi: `nexmeet:rollback-2026-11-09`, `nexmeet-tts:rollback-2026-11-19`.
- Duman testi (sunucu içinden): giriş/kayıt sayfaları 200, oturumsuz yönlendirme, `/api/ben` ve hesap silme yetkisiz 401, kontrol isteği yetkisiz 401. Loglarda hata yok; DB ve TTS modelleri yüklü.

**Kararlar / neden:**
- Dağıtım, kullanıcının "canlıya dağıt" onayıyla yapıldı. Kontrol soketi düzeltmesi ve kontrol iptal bildirimi bu sürümle canlıya geldi.
- Eski imajlar ve yedek kaynak silinmedi; geri dönüş için tutuluyor.
- Canlı kökenli kaynak (`/opt/nexmeet/src/backend/app.js`, `src/backend/tts/`) yedeğe taşındı; main'de yok (CLAUDE.md'deki kaldırma kararıyla uyumlu).

**Açık sorunlar:**
- Uçtan uca kontrol testi (gerçek ajan + iki tarayıcı) yapılmadı.
- Gerçek mail akışı (kayıt, parola sıfırlama) yapılmadı.
- Dış DNS'ten `nexmeet.powerbiegitimi.com` sunucudan çözülemiyor; nginx yerelde 200 veriyor. Dış erişim tarayıcıdan doğrulanmalı.
- Kararı bekleyenler: start.bat silinmesi, agent kopyalarının eşitlenmesi, eski TURN alan adının geçmişten temizlenmesi (yeniden yazma), yedek ve rollback imajlarının silinmesi.

**Sıradaki adım:** Tarayıcıdan dış erişim ve kontrol akışının uçtan uca testi; bekleyen kararlar.

## 2026-11-19 — 2026-11-24 — Canlı posta testi, DNS bulgusu ve dokümantasyon güncellemesi

**Yapılanlar:**
- Kökteki `start.bat` kaldırma (PR #23, `f9a183c`) main'e birleşti.
- Ajan kopyası eşitleme PR #24 (`fix/ajan-kopyalari-esitle`) açıldı, birleşmedi. Kaynak `agent/` indirilen kopyayla eşitlendi; TURN ve IP ifadeleri `<sunucu>` ile değiştirildi. `py_compile` ve `bash -n` geçti.
- Canlıda test kullanıcısı oluşturuldu (kullanıcının onayladığı test adresi); doğrulama ve parola sıfırlama mailleri gönderildi (`mail_log` kayıtları). Geçici parola sunucuda 600 izinli bir dosyada tutuldu; test bitince silinecek.
- Bağlantıların açılmamasının nedeni: `nexmeet.powerbiegitimi.com` için DNS kaydı yok (NXDOMAIN; zone Wix DNS'te). Uygulama katmanında kusur bulunmadı.
- Konteynerler AutoSleep ile durmuştu; uyandırma yolu test edildi (istek 307 ile uyandırıp 200 döndü).
- Belgeler güncel hâle getirildi (`session.md`, `task.md`, `backlog.md`, `architect.md`): tamamlanan C10, A2b, F1 kayıtları backlog'dan çıkarıldı; canlı imaj etiketleri düzeltildi; DNS, mail teslimi ve sıfırlama metni maddeleri eklendi.

**Kararlar / neden:**
- Mail testi kullanıcının onayladığı adresle yapıldı; test hesabının silinmesi kullanıcı onayına bırakıldı.
- Doğrulama bağlantısı 24 saat, sıfırlama bağlantısı 1 saat geçerli; DNS düzeldikten sonra mailler yeniden gönderilecek.
- Gmail bağlayıcısı test kutusuna erişemediği için teslim kontrolü kullanıcı tarafından yapılacak.

**Açık sorunlar:**
- DNS A kaydı henüz eklenmedi (kullanıcı işlemi).
- Mail teslimi ve bağlantıların tarayıcıda açılması doğrulanmadı.
- `sifre-unuttum` yanıt metni yanlış.
- PR #24 birleşmedi; uçtan uca kontrol testi yapılmadı.
- Test hesabı ve sunucudaki geçici dizinler silinmedi.

**Sıradaki adım:** DNS kaydı eklendiğinde doğrulama ve sıfırlama mailleri yeniden gönderilecek; test hesabı silme onayı.

---

## 2026-12-14 — Derin analiz: ağ, yükleme, TTS ve bağımlılık PR'ları

**Yapılanlar:**
- PR #26 (`fix/on-yuz-sinyal-hatalari`): sohbette XSS, geçmişli odaya katılma, dosya indirme, yeniden katılım, sinyal sırası. 79 test geçti.
- PR #27 (`fix/ag-yukleme-guvenligi`): hız sınırı anahtarı sağdan `TRUSTED_PROXY_HOPS.` adresi (istemci sahte XFF ile aşamaz); uvicorn günlüklerinde `token=`/`key=` maskesi; e-posta bağlantıları `#token=` (URL parçası); güvenlik başlıkları; yükleme için Content-Length sınırı ve parça parça yazım; engelli uzantılara html/svg/mjs/lnk vb. eklendi. 80 test geçti.
- PR #28 (`fix/tts-girdi-ve-eszamanlilik`): TTS `/synthesize` senkron ve `MODEL_KILIDI` ile sıralı; metin/ses/dil sınırları; "teşekkür" filtresi yalnız çok kısa parçada; konuşma metni loglanmıyor; backend paylaşılan httpx istemcisi. 83 test geçti.
- PR #29 (`fix/bagimlilik-guvenlik-guncellemesi`): fastapi 0.115.0 → 0.168.0, starlette 1.10.0 (açık sabit), python-multipart 0.0.12 → 0.0.34. Starlette 0.38.6 için 1.3.1'e kadar düzelen çok sayıda kayıt vardı. 62 test geçti.
- Birleşik deneme (#26 + #27 + #28 + #29, geçici `scratch/birlesik-deneme`): tek çakışma `backend/main.py` içinde, iki tarafın da eklediği bloklar (oda kodu regex'i ve log maskesi) birlikte tutuldu. 118 test geçti. Geçici branch silindi.
- Sunucu test scripti (`sunucuda_test.sh`) artık `tts-service/` dizinini de kopyalıyor.

**Kararlar / neden:**
- Gerçek IP için uvicorn'un `FORWARDED_ALLOW_IPS` ayarına güvenilmedi; ham başlıktan sağdaki adres alınıyor. Böylece `*` kalsa bile hız sınırı sahte başlıkla aşılamaz.
- Eşzamanlılık: model çıkarımı tek kilitle sıralandı (Whisper/Argos/Kokoro iş parçacığı güvenli değil varsayıldı).
- Canlıya dağıtım yapılmadı; `main` birleşmedi. Canlı işlemler kullanıcı onayı bekliyor.

**Açık sorunlar:**
- `test_onayli_oturumda_hedef_ayrilinca_oturum_silinir` bir çalıştırmada başarısız, sonrakinde geçti: ws kapanışı ile sunucu temizliği arasında yarış. Ayrı düzeltme gerekli.
- Canlı için yapılması gerekenler (onay bekliyor): `TRUSTED_PROXY_HOPS=1` ve `FORWARDED_ALLOW_IPS` daraltma (`nexmeet.env`), TTS imajının yeniden derlenmesi (`metin.py` kopyalanıyor), backend ve TTS imajlarının yeniden derlenmesi (bağımlılık yükseltmesi), nginx `log_format` ile sorgu dizgisini loglamama.
- Gerçek ses sentezi (Whisper/Kokoro) gerçek modellerle test edilmedi; test ortamında yalnız backend ve metin yardımcıları var.
- Tarayıcıda uçtan uca test (bağlantı tıklama, yükleme, sohbet) yapılmadı.

**Sıradaki adım:** PR #26–#29 incelenip birleşme sırası onaylanacak (önerilen: #26, #27, #28, #29); ardından canlı değişiklik onayı; flaky test için ayrı düzeltme.

## 2026-12-15 — PR #26–#30 birleşti, canlıya dağıtım ve nginx log biçimi

**Yapılanlar:**
- PR #26 (`fix/on-yuz-sinyal-hatalari`), #27 (`fix/ag-yukleme-guvenligi`), #28 (`fix/tts-girdi-ve-eszamanlilik`), #29 (`fix/bagimlilik-guvenlik-guncellemesi`), #30 (`docs/yeni-prler-ve-env-notlari`) main'e birleşti. Birleşme sırası kullanıcı onayıyla #26, #27, #28, #29, #30 idi.
- Birleşme döngüsü #27 başarısız olduğunda durmadı; #28, #29, #30 önce birleşti. Bu sapma kullanıcıya bildirildi. #27 çakışması (`backend/main.py`, log maskesi ile oda kodu regex'i) iki bloğu birlikte tutarak çözüldü, testten sonra birleşti.
- `.env.example` içindeki bozuk bir yorum satırı düzeltildi.
- Canlı ortam (kullanıcı onaylı adımlar):
  - `nexmeet.env` yedeklendi; `TRUSTED_PROXY_HOPS=1` eklendi, `FORWARDED_ALLOW_IPS` daraltıldı. Değerler kayıtta yer almıyor.
  - `/opt/nexmeet` içindeki kaynak ve TTS dosyaları main'den alındı; `Dockerfile.tts` `tts/` dizinini kopyalayacak şekilde düzeltildi. Yedekler `*.yedek-20261215` olarak duruyor.
  - Eski imajlar geri dönüş için etiketlendi: `nexmeet:rollback-2026-12-15`, `nexmeet-tts:rollback-2026-12-15`. `nexmeet-tts:latest` (3 hafta önceki) silinmedi, yeniden etiketlendi.
  - `nexmeet` ve `nexmeet-tts` yeniden derlendi ve başlatıldı. Duman testi geçti: sağlık ucu, güvenlik başlıkları, giriş sayfası 200, doğrulama hatası 400, TTS yetkisiz istek 401; loglarda hata yok.
- nginx: `/etc/nginx/conf.d/nexmeet-log.conf` ile sorgu dizgisini kaydetmeyen `nexmeet_gizli` biçimi eklendi; site yapılandırmasına `nexmeet_access.log` satırı eklendi. AutoSleep günlüğü değişmedi. `nginx -t` geçti, yeniden yüklendi. Eski döndürülmüş günlüklerde `token=` eşleşmesi yok.

**Kararlar / neden:**
- Gerçek istemci IP'si için `FORWARDED_ALLOW_IPS` yerine sağdan `TRUSTED_PROXY_HOPS` kullanıldı; böylece `FORWARDED_ALLOW_IPS` geniş kalsa da hız sınırı sahte başlıkla aşılamaz.
- Eski imaj silinmedi; yeni sürüm doğrulanana kadar geri dönüş olarak tutuluyor.

**Açık sorunlar:**
- `nexmeet.powerbiegitimi.com` için dış DNS kaydı hâlâ yok. Yerel çözümleme 192.168.1.1 veriyor; 8.8.8.8 ve 1.1.1.1 yanıt vermedi. Wix DNS'te A kaydı eklenmeli.
- Tarayıcıda uçtan uca test (giriş, toplantı, yükleme, sohbet, TTS) yapılmadı.
- Gerçek Whisper/Kokoro sentezi test edilmedi.
- Flaky test (`test_onayli_oturumda_hedef_ayrilinca_oturum_silinir`) düzeltilmedi.
- `/var/log/nginx/nexmeet_access.log` izni 644 (root); diğer nginx günlükleri 640 www-data:adm. Sıkılaştırma onay bekliyor.
- Diğer nginx sitelerinde sorgu dizgisi hâlâ kaydediliyor.
- Test hesabı ve sunucudaki `/tmp/nm-*` geçici dosyaları silinmedi.
- Rollback imajları (`*:rollback-2026-12-15`, `nexmeet:2026-11-19`) silinmedi; sunucu diski %93 dolu, yaklaşık 14 GB boş.

**Sıradaki adım:** DNS A kaydı eklendikten sonra doğrulama ve sıfırlama mailleri yeniden gönderilip bağlantılar tarayıcıda denenecek; ardından test hesabı ve rollback imajı temizliği için onay alınacak.

## 2026-12-17 — Canlı alan adı `nexmeet.powerbi.com.tr` olarak değiştirildi

**Yapılanlar:**
- Kullanıcı `nexmeet.powerbi.com.tr` için DNS A kaydını ekledi; 8.8.8.8 ve 1.1.1.1 `95.111.242.96` döndürdü. `nexmeet.powerbiegitimi.com` ise hâlâ NXDOMAIN.
- Sertifika zaten vardı: `yeni-domainler2-20261110` lineage'i bu adı içeriyor, 2027-02-08'e kadar geçerli. Yeni sertifika alınmadı.
- Bu ada ait `nexmeet-powerbi` vhost'u (kayıt tarihi 2026-11-10) eskiden 301 ile `nexmeet.powerbiegitimi.com`'a yönlendiriyordu. Yönlendirme kaldırıldı; aynı uygulama konumları (AutoSleep uyandırma, log biçimleri, 50 MB) eklendi. Yedek: `/root/nexmeet-powerbi.yedek-20261217-0940`.
- `nexmeet.env` içinde `PUBLIC_BASE_URL` ve `ALLOWED_ORIGINS` yeni adrese çevrildi. Yedek: `nexmeet.env.yedek-20261217-0940`. Değerler kayda yazılmadı.
- `docker compose up -d` ile `nexmeet` ve `nexmeet-tts` yeniden oluşturuldu ve başlatıldı (2 gündür kapalıydı).
- Duman testi (nginx üzerinden, yeni ad): `/api/saglik` 200, `/giris` 200, `/` giriş sayfasına 302, HSTS ve X-Frame-Options başlıkları var; TLS sertifikası yeni adla eşleşiyor. Uygulama logunda hata yok.
- Belgeler (README, architect.md, CLAUDE.md) yeni adla güncellendi.

**Kararlar / neden:**
- Eski ad (`nexmeet.powerbiegitimi.com`) DNS'te olmadığı için artık sunulmuyor; nginx'teki eski vhost ve sertifika olduğu gibi duruyor, silinmedi.

**Açık sorunlar:**
- Doğrulama ve sıfırlama maillerinin yeni bağlantılarla kutuya ulaşması ve tarayıcıda açılması henüz test edilmedi.
- Tarayıcıda uçtan uca test (giriş, toplantı, yükleme, sohbet, TTS) yapılmadı.
- `nexmeet.env` yedeği `nexmeet.env.yedek-20261217-0940` sunucuda duruyor; test bitince silinebilir.

**Sıradaki adım:** Yeni adresten bir doğrulama ve sıfırlama maili gönderip bağlantıları tarayıcıda denemek.

## 2026-12-17 — Güvenlik incelemesi ve önerilerin uygulanması

**Yapılanlar:**
- PR #34 (`fix/ses-profili-kaldir`): kullanıcı sesini diske kaydeden `/api/tts/voice-profile` (+status) ve TTS servisindeki `/voice-profile` uçları, arayüzdeki 🎙️ düğmesi ve ilgili JS kaldırıldı. Kayıtlar hiçbir yerde kullanılmıyordu ve silinmiyordu (13 dosya, 5,2 MB). Canlıdaki `voice_profiles` içi boşaltıldı; klasör, compose volume'u için duruyor.
- Canlı: `src` ve `tts` dosyaları main'den alındı (yedekler `src.yedek-20261217-1010`, `tts.yedek-20261217-1010`); `nexmeet` ve `nexmeet-tts` yeniden derlendi. Uçlar 404 dönüyor, duman testleri geçti.
- nginx: `server_tokens off;` etkinleştirildi (yedek `/root/nginx.conf.yedek-*`). Sunucu başlığı artık yalnızca `nginx`.
- PR #35 (`feat/csp-report-only`): uygulama sayfalarına Content-Security-Policy eklendi (`script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'` vb.). Satır içi onclick'ler (sesli çeviri, OS sekmeleri, ajan kopyalama) `id` + `addEventListener` ile bağlandı. Sunucuda 117 test geçti; canlıda başlık görünüyor.

**Kararlar / neden:**
- Ses profili uçları tamamen kaldırıldı (yalnız devre dışı bırakılmadı): `CLAUDE.md`'deki "ses klonlama yok" kararıyla çelişiyordu ve disk dolumu riski taşıyordu.
- CSP doğrudan zorlayıcı (enforce) olarak eklendi; tarayıcı testi yapılmadı.

**Açık sorunlar:**
- CSP'nin sayfalarda konsol ihlali üretip üretmediği tarayıcıda kontrol edilmedi. Sorun çıkarsa `Content-Security-Policy` başlığı `backend/main.py` içindeki `GuvenlikBasliklari.SABIT` sözlüğünden kaldırılıp geri alınır.
- Konteynerler hâlâ root olarak çalışıyor.
- Bağımlılık açığı taraması (pip-audit) yapılmadı.
- Eski `nexmeet:latest` ve `nexmeet-tts:latest` imajları etiketsiz kaldı (dangling); silme kararı bekliyor.
- Bilinen açıklar: mail kotası yarışı (B4), parola sıfırlama yanıt metni, flaky test.

**Sıradaki adım:** Tarayıcıda ana sayfayı açıp konsolda CSP hatası olup olmadığını ve sesli çeviri ile ajan kopyalama düğmelerini kontrol etmek.

## 2026-12-17 (ek) — Env yedeklerinin yerel yedeği ve sunucudan silinmesi

**Yapılanlar:**
- `/opt/nexmeet` altındaki iki eski `nexmeet.env` yedeği (`nexmeet.env.yedek-20261215`, `nexmeet.env.yedek-20261217-0940`) yerel makinenin D: sürücüsüne alındı: `D:\nexmeet-yedek\20261217\`. Her iki dosyanın SHA-256 özetleri sunucudakiyle eşleşti.
- Doğrulamadan sonra sunucudaki iki yedek kopya silindi. Canlı `nexmeet.env` dokunulmadı.

**Kararlar / neden:**
- Yedekler gerçek parola ve anahtar içerdiği için sunucuda tutulmadı; yalnızca yerel yedek kaldı. Değerler bu kayda yazılmadı.
- D: sürücüsündeki dosyalar Windows üzerinden erişildiği için Linux izni 600 olarak korunamadı; dosyaları paylaşılan bir yerde tutmayın.

**Açık sorunlar:**
- `nexmeet` ve `nexmeet-tts` konteynerleri 4 dakika önce AutoSleep ile durdu (temiz kapanış). Yeni alan adına gelen ilk istek uyandırır; uyandırma yolu bu oturumda eklendi, gerçek bir istekle henüz denenmedi.
- Etiketsiz eski imajlar ve `nexmeet:2026-11-19` hâlâ duruyor.

**Sıradaki adım:** Tarayıcıda CSP kontrolü ve yeni adrese gelen bir isteğin konteynerleri uyandırdığının doğrulanması.

## 2026-12-17 (ek) — Ev sahibi rolü ve moderasyon

**Yapılanlar:**
- PR #38 (`feat/ev-sahibi-moderasyon`): İlk katılan ev sahibi olur. Ev sahibi katılımcıyı sessize alabilir, çıkarabilir, herkesi sessize alabilir ve odayı kilitleyebilir. Ev sahibi ayrılınca rol kalan katılımcıya devredilir. Arayüzde 🛡️ düğmesi yalnızca ev sahibine görünür.
- Çıkarılan hesap 24 saat aynı odaya giremez. Yasak, oda boşalsa da süresi dolana kadar geçerli.
- Sunucuda 122 test geçti (5 yeni test). Canlıya dağıtıldı; duman testi geçti, logda hata yok.

**Kararlar / neden:**
- Ev sahibi bilgisi ve yasaklar bellekte tutuluyor; yeniden başlatmada sıfırlanır (join token'lar gibi).
- Yasak hesap bazında: aynı hesabın tüm katılımcıları etkilenir.

**Açık sorunlar:**
- Ev sahibi paneli tarayıcıda denenmedi (sessize alma, çıkarma, kilit ve ev sahibi devri).
- Bekleme odası (onay akışı) yok; kilit yalnızca yeni katılımı reddediyor.

**Sıradaki adım:** Tarayıcıda panelin denenmesi; ardından coturn (TURN), ölçüm ve e-posta davetleri için onay.

## 2026-12-17 (ek 2) — coturn (TURN) kurulumu

**Yapılanlar:**
- PR #40 (`feat/turn-kimlik`): join-token yanıtı `ice_servers` içerir. `TURN_HOST` ve `TURN_SECRET` tanımlıysa HMAC-SHA1 ile süreli (1 saat) TURN kimlik bilgisi üretilir; tanımsızsa yalnız STUN. Sır yanıtlarda görünmez. Sunucuda 124 test geçti.
- Canlı: `coturn/coturn:4.6` konteyneri (`network_mode: host`, `user: 0:0`), yapılandırma `/opt/nexmeet/coturn/turnserver.conf` (600, root). Sır `nexmeet.env` içindeki `TURN_SECRET` ile aynı; repoya yazılmadı. Sertifika `yeni-domainler2-20261110` lineage'inden kopyalandı.
- Güvenlik duvarı: 3478/udp, 3478/tcp, 5349/tcp ve relay aralığı 49152–49400/udp açıldı.
- Yenileme kancası: `/etc/letsencrypt/renewal-hooks/deploy/nexmeet-coturn.sh` sertifikayı kopyalar ve coturn'u yeniden başlatır.
- Doğrulama: doğru kimlik bilgisiyle relay tahsisi başarılı; yanlış parola, geçersiz kullanıcı ve süresi dolmuş kullanıcı reddedildi. Canlı backend TURN girişlerini üretiyor.

**Hata ve düzeltme (önemli):**
- İlk kurulumda coturn yapılandırma dosyasını okuyamadı (konteyner `turnserver` kullanıcısı olarak çalışıyor, dosya root'a ait 600). Bu sırada coturn varsayılan ayarlarla, kimlik doğrulamasız çalıştı. Yaklaşık 10 dakika boyunca açık relay olarak erişilebilirdi. Test sırasında yanlış kimlik bilgisiyle relay tahsisi başarılı oldu; bu tespit edilince coturn durduruldu, `user: 0:0` ile yeniden başlatıldı ve kimlik doğrulaması yeniden doğrulandı.
- Bu pencerede kötüye kullanım olup olmadığı logdan çıkarılamadı (simple-log ayrıntı vermiyor).

**Kararlar / neden:**
- Relay aralığı 49152–49400 ile sınırlandı; `denied-peer-ip` ile özel ağlara relay yasak.
- Coturn tüm arayüzleri dinliyor (docker köprüleri dahil); dış erişim yalnızca genel IP üzerinden. Gerekirse daraltılabilir.

**Açık sorunlar:**
- Tarayıcıda gerçek bağlantı testi (ör. mobil veri üzerinde `iceTransportPolicy: relay`) yapılmadı.
- Yapılandırma dosyası için ayrı yedek yok; `docker-compose.yml` yedeği `docker-compose.yml.yedek-coturn2` mevcut.

**Sıradaki adım:** Mobil veya kurumsal ağdan bir toplantı testi; TURN üzerinden medya akışının gözlenmesi.

## 2026-12-18 → 2026-12-23 — Sabit düzen, mobil, AutoSleep, test ortamı

**Yapılanlar (birleşen PR'lar, canlıya dağıtıldı):**
- PR #44 (`feat/coklu-pin`): En fazla 10 kişi sabitlenebilir. Sabit alan ızgarası: 1 → tam alan, 2 → yan yana (1x2), 3–4 → 2x2, 5–6 → 2x3, 7–8 → 2x4, 9–10 → 2x5. Kalanlar kenar çubuğunda.
- PR #46 (`feat/ev-sahibi-pin`): Oda sahibi her katılımcının listesinde varsayılan sabit kişi olur; ev sahibi değişince güncellenir. Kişi kendi ekranında kaldırabilir (sunucu zorlamaz).
- PR #48: Masaüstü sabit düzende kenar çubuğu tüm yüksekliği kullanır, kutular eşit paylaşır.
- PR #49: Mobil sabit düzen: kenar çubuğu alt yatay şerit; mobilde en fazla 6 sabit, düzen 1x1, 2x1, 2x2, 2x3. Masaüstü sınırı 10 kaldı.
- AutoSleep (`/opt/autosleep/ek_projeler.py`): `nexmeet` ve `nexmeet.powerbiegitimi.com` girişlerine `zaman_asimi: 1800` (30 dk) eklendi. Yedek: `ek_projeler.py.yedek-20261218-1411`.
- Test ortamı: `testmeet.powerbi.com.tr` (HTTPS, Let's Encrypt). nginx `testmeet` sitesi → `127.0.0.1:8012`. Konteyner `nexmeet-test` (`/opt/nexmeet-test`, ayrı compose projesi, `main` kodu). Veritabanı `nexmeet_test` (uygulama kullanıcısına yalnız bu veritabanı için yetki). Posta dosya tabanlı (`MAIL_BACKEND=dosya`). TURN ve TTS canlıdakiler paylaşılıyor. AutoSleep bu konteyneri yönetmiyor.

**Hatalar ve düzeltmeler:**
- PR #45 yanlışlıkla `feat/coklu-pin` dalına birleşti, bu yüzden ev sahibi pini `main`'e girmedi. Aynı değişiklik PR #46 ile `main`'e alındı.
- Masaüstü sabit kuralları mobil kurallarını eziyordu (kaynak sırası), kenar çubuğu telefonda dikey kalıyordu. PR #49 ile masaüstü kuralları `min-width: 601px` içine alındı.
- İlk canlıya alımda (PR #44 sonrası) tarayıcı önbelleği eski CSS/JS'yi gösterdi; sunucu `Cache-Control` göndermiyor. Sert yenileme ile çözüldü. Kalıcı çözüm için statik dosyalara önbellek süresi önerildi, onay bekliyor.
- Kenar çubuğu kutuları sabit 120 px idi ve alan boş kalıyordu. PR #48 ile düzeltildi.

**Açık kararlar ve sorunlar:**
- PR #47 (`feat/oda-kodu-min`): Elle yazılan oda kodu en az 8 karakter (yalnız tarayıcı tarafı). Açık, birleşmedi. Sunucu tarafı kuralı için testlerdeki kısa oda kodları güncellenmeli ve test çalıştırıcısı yeniden kurulmalı.
- iPhone (Opera, Firefox, WebKit tabanlı): Katılım token'ı alınıyor ama WebSocket açılmıyor veya kısa sürede kapanıyor. Wi-Fi'daki Windows aynı ağda sorunsuz bağlanıyor. Kök neden kesin değil; katılım akışındaki bir JavaScript hatası olabilir. Hata görünürlüğü değişikliği önerildi, onay bekliyor. Sunucu kayıtları oda kopmalarının bir kısmını açıklıyor: 13:46–13:48'de AutoSleep konteynerleri durdurup yeniden başlatmış, bu da bellekteki odaları ve token'ları sıfırladı.
- Oda kodları büyük-küçük harfe duyarlı: `Cc`, `CC`, `cc` ayrı odalar. Kullanıcılar aynı odada olmadığı için birbirini görmedi.
- Bir toplantıda 5 kişi görünüyor ama 4 kutu var. Beşinci kişinin kutusu oluşmuyor. Henüz tekrar üretilemedi.
- Kayıt (MediaRecorder) ekrandaki düzenden bağımsız: sabit düzen yok sayılıyor, videolar hücreye esnetilerek çiziliyor (`startRecording`, app.js ~1172–1210). Düzeltme için ayrı dal önerildi, onay bekliyor.
- Ekran paylaşımı sırasında ekran verimsiz kullanılıyor (üst çubuk, kontrol çubuğu, 180 px kenar çubuğu). Tasarım önerisi verildi, onay bekliyor.
- Zoom benzeri hesaplanmış kutu düzeni (en büyük kutu, 16:9 korunur) önerildi, uygulanmadı.

**Kararlar:**
- Canlıya alma her seferinde açık onayla yapıldı. Her dağıtım öncesi `/opt/nexmeet/src.yedek-<tarih>` yedeği alındı.
- Test ortamı, değişiklikleri canlıya almadan önce doğrulamak için kuruldu. Yeni dallar önce `nexmeet-test` üzerinde denenecek.
- Konuşma geçmişi T3 Code'dan Claude Code'a aktarılamaz. Proje ve notlar bu dosyalar ve repo üzerinden taşınır.

**Sıradaki adım:** Kayıt düzeltmesi ve sabit/paylaşım düzeni için ayrı dallar; `testmeet` üzerinde doğrulama; iPhone WebSocket sorununda hata görünürlüğü değişikliği; PR #47 kararı.

## 2026-12-27 — iPhone bağlantı sorunu (CSP) ve düzeltmesi

**Yapılanlar:**
- PR #51 birleşti ve canlıya dağıtıldı: CSP `connect-src`, `ALLOWED_ORIGINS` adreslerinin `wss://`/`ws://` karşılığını açıkça içerir. Bağlantı açılamazsa neden ekranda gösterilir. 127 test geçti (3 yeni).
- Geri dönüş: `nexmeet:yedek-20261227-1857` imajı ve `src.yedek-20261227-1857`.
- PR #50 (belgeler) birleşti.

**Neden:** iOS 15.3 ve öncesindeki WebKit, `connect-src 'self'` ifadesini `wss://` ile eşleştirmiyor (WebKit bug 201591). CSP 2026-12-17'de (PR #35) eklendi. Denemelerin çoğu iOS 15.1 görünüyor; günlüklerde başarılı iOS WebSocket bağlantısı yok.

**Düzeltilen yanlış notlar:**
- Test çalıştırıcısı kaybolmadı: sunucuda `/tmp/nm-t/run.sh`.
- Test ortamının posta ayarı `file` yazılmıştı; doğru değer `dosya`. `MAIL_DIR=/app/mail_kutusu` (konteyner yeniden oluşunca silinir).

**Sıradaki adım:** Gerçek iPhone'da doğrulama (yapılmadı); ardından kayıt düzeni ve ekran paylaşımı düzeni.

**Aynı gün, kayıt düzeni (dal `fix/kayit-duzeni`):**
- Kayıt artık `#videoGrid` içindeki kutuların ekrandaki yerini her karede okuyup çiziyor; videolar esnemiyor, sabitleme, ekran paylaşımı, avatar ve isimler kayda giriyor. Dikey ekranda 720x1280.
- Mobil alt şeritte PR #49 ile düşen `display: flex` geri eklendi (kutular alt alta diziliyordu).
- Başsız Chromium'da sahte akışlarla denendi (masaüstü ve mobil, ızgara ve ekran paylaşımı). Gerçek toplantıda denenmedi.
- Bulunan, düzeltilmeyen: kayda yalnız yerel mikrofon giriyor; gizli sekmede kayıt donuyor (`task.md`).

## 2026-12-30 — Kayıtta ses karışımı ve arka plan zamanlayıcısı (dal `fix/kayit-duzeni`, PR #52)

**Yapılanlar:**
- Kayda tüm katılımcıların sesi giriyor (Web Audio karışımı); kayıt sırasında giren/çıkan kişinin sesi otomatik eklenir/çıkarılır. Denendi: üç sahte akış (440/880/1320 Hz), biri kayıt ortasında girip biri çıkarken; kayıttaki frekans analizi beklenen kişileri gösterdi.
- Çizim döngüsü `requestAnimationFrame` yerine `frontend/static/js/kayit-zamanlayici.js` Worker'ına taşındı (arka planda kısılmaz). Sitenin CSP'siyle çalıştığı Chrome'da denendi. Sekme arka planda kalıp dönülünce uyarı çıkar.
- Belgeler (README, architect, CLAUDE, backlog, task) ve sunucudaki `/opt/nexmeet/*.md` güncellendi (önceki sürümler `*.yedek-20261230`).

**Denenemeyenler:** Gerçek toplantıda kayıt; arka plandaki sekmede uzak video karelerinin yenilenmesi (tarayıcıya bağlı).

**Sıradaki adım:** testmeet'te iki hesapla gerçek deneme; sonra PR #52 birleştirme ve canlıya alma onayı.

## 2026-12-30 — Ekran paylaşımı düzeni (dal `feat/ekran-paylasimi-duzeni`, PR #52'nin üzerinde)

**Yapılanlar:**
- Başkası ekran paylaşırken paylaşılan kutu büyük alana alınır, diğerleri 164 px'lik kenar şeridine geçer; üst/alt çubuk görüntünün üstüne biner ve 3 sn hareketsizlikte gizlenir. Kendi paylaşımımız büyütülmez (sonsuz ayna olmasın). Elle sabitleme paylaşımın önüne geçer.
- Geç katılan kişi paylaşımı tanımıyordu (`screen-share-started` yalnız o an gönderiliyordu). Düzeltme: backend `media-state` mesajında `screen` alanını aktarır (yalnız gönderen verdiyse); mevcut katılımcılar `peer-joined` üzerine durumlarını yeniden yollar; istemci kutu oluşmadan gelen durumu `state.uzakDurum`'da bekletir. Aynı mekanizma geç katılana mikrofon/kamera durumunu da taşır.
- 128 test geçti (1 yeni: `media-state` `screen` alanı). Düzen Windows Chrome'da (başsız) masaüstü ve telefon boyutunda ekran görüntüsüyle denendi; sınıf durumları (paylaşım başlama/bitiş, elle sabit, kendi paylaşımı, geç katılan, çubuk gizleme/geri gelme) betikle doğrulandı.

**Denenemeyenler:** Gerçek `getDisplayMedia` paylaşımı ve gerçek WebRTC ile karşı taraf; testmeet'e konmadı (orada PR #52 denenecek).

**Not:** Test sırasında Windows C: sürücüsünde boş yer 0 GB'tı (benim geçici Chrome profillerim ~370 MB tutuyordu, silindi). Disk temizliği gerekir.

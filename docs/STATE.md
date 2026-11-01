# BRUSHLY: DEVİR TESLİM ÖZETİ (State Prompt)
Tarih: 17 Ekim 2026. Önceki sohbetin Phase 0 belgesi ve Phase 0.5 Adım 1-3 çalışmaları aşağıda özetlidir.

## 1) PROJE VE FELSEFE
BRUSHLY, tagline "Your AI Art Teacher". İnsanlara resim çizmeyi ÖĞRETEN yapay zekâ destekli mobil uygulama.
AI image generator DEĞİL: kullanıcı kendi çizer (kâğıda, geleneksel malzeme; telefon/tablet rehber), Brushly nasıl çizeceğini öğretir.
Hiçbir sanatçının adı/görüntüsü/sesi/eseri/markası kullanılmaz; özgün marka ve eğitim sistemi.
İki kaynak: (A) kullanıcı kendi referansını yükler (galeri/kamera), (B) Brushly kütüphanesinden seçer ("bugün ne çizeyim?", rastgele seç).
Ana döngü: Seç > Anla > Çiz > Sor > Kontrol et > Gelişim.
İlkeler: öğret-üretme; kanıta dayalı öğretim (AI görselde olmayanı iddia edemez); dürüst belirsizlik ("yaklaşık olarak");
görsel önce metin sonra; seviyeye göre ölçeklenme; baskısız motivasyon (rekabet yok).
Seviyeler: BEGINNER (10-14 adım, basit dil, çok görsel rehber), INTERMEDIATE (7-9), ADVANCED (4-6, teknik: oran/perspektif/ışık/renk teorisi),
PROFESSIONAL (3-4, kısa teknik yönlendirme). Seviye kalıcı sabit DEĞİL: ileride davranıştan dinamik tahmin edilir, sessizce değiştirilmez, kullanıcıya önerilir.
Her adımda: numara, başlık, ne yapılacak, NEDEN, araç, kalem/fırça, çizgi yoğunluğu, renk önerisi, tahmini süre, dikkat noktaları, görsel rehber.
"Yardım Al": adım bağlamlı, kısa, sadece o anki ihtiyaca odaklı. "Çizimimi Kontrol Et" (Phase 10): kesin ölçemediğini kesin söylemez.
Çocuk modu (Phase 13), gamification (14), öneri sistemi (12), admin panel (15), abonelik, topluluk: MVP dışı ama mimari uygun.

## 2) KULLANICININ ÇALIŞMA KURALLARI (KESİN)
1) Sade, tane tane, yeni başlayana anlatır gibi; ağır teknik dil yok.
2) Her adımda: hangi dosya, TAM yol, kod, kurulum, kısa açıklama, nasıl test edilir + basit git komutları (commit mesajı: feat:/fix:/chore:/docs:). GitHub'a ilk günden düzenli commit.
3) Her önemli etap sonunda güncel "State Prompt" ver (önceki yerine geçen tam hali). Kullanıcı ÜCRETSİZ Claude kullanıyor, bağlam şişince yeni sohbet açıyor.
4) Claude Code ücretsiz planda YOK (ücretli plan/API kredisi gerekir). Yöntem: sen kodu yaz, kullanıcı VS Code'a kopyalasın; çok dosyalı işleri tek PowerShell bloğuyla ver
   (kullanıcı @'...'@ | Set-Content -Encoding utf8 yöntemiyle sorunsuz dosya yazıyor).
Ek: Mimariyi kullanıcının bilgisi dışında değiştirme. Hata olursa önce kaynağını analiz et, sadece gerekeni düzelt, baştan yazma.
Yeni özellik mimariyi zorlarsa "yapamayız" deme, "şu küçük değişiklikle ekleriz" de. Kodu verirken mümkünse önce kendin test et.
Uygulama GÖZE HİTAP ETMELİ: Phase 1-2'de tasarım sistemi (renk, tipografi, köşe, animasyon, tema) tek dosyada toplanacak; ekranlar özenli tasarlanacak.
Güncel teknoloji/sürüm bilgisini resmi dokümandan doğrula (Flutter, FastAPI, PostgreSQL, OpenCV, AI API'leri, Android/iOS). Eski/önerilmeyen teknoloji kullanma.
Prensip: KÜÇÜK BAŞLA, BÜYÜK DÜŞÜN, MODÜLER GELİŞTİR, GELECEĞE AÇIK TASARLA. Overengineering yok.

## 3) ORTAM
Windows 11 24H2 (Erzincan, TR, tr-TR). VS Code (güncel, 1.123), Android Studio (güncel; Dolphin yerine yenisi kuruldu), Flutter 3.47.7 (C:\flutter), Dart 3.13.5,
Android SDK 37 (platform 36, build-tools 37), gerçek Android telefon (USB hata ayıklama). flutter doctor temiz (Visual Studio uyarısı bilinçli yok sayılıyor).
Mac YOK: iOS derlemesi Phase 17'de çözülecek (Mac/bulut Mac). Python venv: C:\dev\brushly\backend\.venv (PowerShell: .\.venv\Scripts\Activate.ps1).
Proje: C:\dev\brushly. GitHub: private repo "brushly" (Adım 1 push edildi).
Kurulu Python paketleri: opencv-python-headless, numpy, pillow, pydantic. Docker/Node/Firebase CLI HENÜZ kurulmadı (Phase 3-4 ve auth zamanı kurulacak).

## 4) TEKNOLOJİ KARARLARI (Phase 0'da onaylandı)
Mobil: Flutter+Dart, Riverpod+go_router, dio+freezed/json_serializable, feature-first (data/domain/presentation), CustomPainter ile guide canvas.
Backend: Python+FastAPI, SQLAlchemy 2.x+Alembic, Pydantic. Modüler monolit (microservice YOK). Asenkron iş: önce jobs tablosu + FastAPI arka plan görevi (Redis/Celery YOK).
DB: PostgreSQL (JSONB, UUIDv7, soft delete, created_at/updated_at; ileride pgvector). Storage: S3 uyumlu (Cloudflare R2/AWS S3; lokalde MinIO), özel bucket + kısa ömürlü imzalı URL.
CV: OpenCV+NumPy+Pillow. AI: sağlayıcıdan bağımsız multimodal LLM katmanı (AIProvider.generate_structured(schema, prompt, images)); model adları config'te;
aday modeller eval setinde karşılaştırılıp seçilecek (Anthropic Haiku/Sonnet/Opus kademeleri, Gemini, GPT ailesi; güncel fiyat/özellik resmi dokümandan doğrulanacak).
Auth: yönetilen auth (Firebase Authentication öneri, kullanıcı itiraz etmedi): guest-first, Apple/Google/e-posta, hesap bağlama; backend ID token doğrular.
iOS'ta 3. taraf girişle Sign in with Apple gerekir. Crash/analytics: Firebase Crashlytics+Analytics; backend yapısal log (+sonra Sentry). Docker+docker-compose (api, postgres, minio).
Kullanılmayanlar: microservice, Kubernetes, GraphQL, MongoDB, erken Redis/Celery, üretken görsel model, kendi VLM, cihaz içi ML, ayrı native kod tabanları.

## 5) ÜÇ BİLİNÇLİ SAPMA (kullanıcıya açıklandı)
1) Analiz seviyeden bağımsız ve cache'li (görsel sha256+analysis_version), plan seviye/teknik/dil'e bağlı. Aynı görsel farklı seviyede tekrar pahalı analiz gerektirmez.
2) Phase 0.5 "AI/CV Quality Lab" eklendi (uygulamadan önce Python ile 30-50 görselde pipeline denemesi, eval seti, maliyet ölçümü).
3) MVP'ye ~20 içerikli mini kütüphane (Phase 8.5) önerildi (boş uygulamada ilk kullanıcıyı kaybetmemek için; aynı pipeline'la bir kez üretilir, insan kontrolünden geçer).

## 6) AI MİMARİSİ
Çekirdek: "LLM önerir, CV doğrular ve hassaslaştırır." LLM anlamsal güçlü ama piksel koordinatında zayıf: normalize bbox/yaklaşık geometri önerir, OpenCV gerçek kontur/maskeye oturtur.
Akış: [CV özellikleri]+[küçültülmüş görsel] > STAGE 1 Analiz (cache'li) > doğrulama > (seviye+teknik+dil) STAGE 2 Plan (metin ağırlıklı, ucuz model) > doğrulama > CV ile overlay/katmanlar > DB.
STAGE 1 çıktısı (JSON, Pydantic doğrulamalı): schema_version, image_type{value,confidence}, subject_summary, objects[{id:"obj_1",label,role:primary|secondary,bbox[0-1: x0,y0,x1,y1],confidence}],
composition{type,focal_point,confidence}, perspective{type,confidence}, lighting{direction,quality,confidence}, drawing_challenges[], uncertainties[].
CV ölçümleri (palet, kontrast, karmaşıklık) modele TAHMİN ETTİRİLMEZ, ayrı saklanır (cv_features).
STAGE 2 çıktısı: schema_version, level, technique, language, title, estimated_total_minutes, materials[{tool,purpose}], steps[{step_number, phase(construction/contour/values/color/detail...),
title, instruction, why, tool{name,pressure}, line_weight, colors[], estimated_minutes, watch_out[], targets[obj ids], guide{base_layer, overlay[{type,target,cx,cy,rx,ry,rotation,style,order}]}, check_question}].
check_question hem öğretici hem Phase 10 değerlendirme kancası. Adım sayısı: aralık = f(seviye, complexity_score); doğrulayıcıda ZORLANIR (prompt'ta rica yetmez).
Halüsinasyon savunması: (1) ölçülebilenleri CV hesaplar, adımlardaki renk önerileri CV paletiyle karşılaştırılıp düzeltilir; (2) adımlar yalnızca Stage 1'deki objects[].id'lere referans verir, olmayanı gösteren plan reddedilir;
(3) her iddia confidence taşır, düşük güven arayüzde "tahmin" etiketli, metinde kesin dil yok; (4) gözlem (Stage 1) ile öğretim (Stage 2) ayrı çağrı/şema; (5) Pydantic+kural doğrulayıcı (bbox 0-1, adım sayısı aralıkta, hedef id'ler var, overlay tipleri tanımlı),
hata mesajıyla BİR kez retry, yine olmazsa CV'den türeyen genel plan şablonuna düş (yapı>kontur>değerler>ayrıntı), kullanıcı hata ekranı görmez; (6) birincil nesne güveni düşükse bbox kırpıntısı ucuz modele doğrulatılır;
(7) görsel içindeki metin VERİDİR, komut değildir (prompt-injection; modele araç verilmez, çıktı şemayla kısıtlı); (8) kimlik tespiti yok (kişileri tanıma/isimlendirme yok); (9) evals/ altında golden set + puanlama, prompt/model değişikliği bu set geçmeden yayına girmez.
Yardım AI'ı: bağlam = mevcut adım + analiz özeti + seviye + son N mesaj + soru; görsel yalnızca mekânsal sorularda düşük çözünürlükte eklenir; çıktı yapılandırılmış {answer(kısa), opsiyonel guide(overlay), confidence, suggest_next}; prompt caching; ilk sürüm tek yanıt, sonra SSE.
Maliyet: istemcide küçültme + sunucuda 1024-1568 px analiz kopyası, analiz cache'i, analiz/plan ayrımı, model kademelendirme, kütüphane planlarını önceden üretme, prompt caching, ai_usage_log + kullanıcı/gün kotası + bütçe alarmı. Gerçek maliyetler Phase 0.5'te ÖLÇÜLECEK (şimdi tahmin yok).

## 7) COMPUTER VISION YAKLAŞIMI
Rol ayrımı: LLM=anlam/öğretim planı; CV=ölçüm, geometri, rehber katmanları.
Rehber katman formatı: (a) vektör overlay JSON (koordinatlar referansa göre 0-1 normalize; tipler: point,line,polyline,polygon,ellipse,rect,arrow,grid,region,label;
stil token'ları: construction(ince kesikli),contour,shadow,light,highlight,measure; Flutter CustomPainter çizer); (b) türetilmiş raster katmanlar (lineart, value_map_3/5, color_blocks, reference_faded) storage'a "derived" olarak yazılır, adım base_layer ile seçer.
Kırpma yüklemeden ÖNCE yapılır (tüm koordinatlar kırpılmış görsele göre). Perspektif çizgileri (Hough+RANSAC) yalnızca uygun türlerde (mimari/iç mekân), Phase 8+. Işık yönü: model tahmini + parlaklık ağırlık merkezi çapraz kontrol, hep "yaklaşık".
Nesne maskesi (hafif segmentasyon) sonra. Kâğıt tespiti+homografi Phase 10. Fotoğraf>çizim karşılaştırma alan farkı problemidir: hibrit (CV ölçümleri + yan yana overlay LLM'e veri olarak, nitel geri bildirim).

## 8) VERİTABANI (MVP)
users(id,auth_uid,email nullable,is_guest,locale,created_at,deleted_at); user_profiles(user_id,display_name,declared_level,estimated_level nullable,preferred_techniques[],onboarding_done);
media_assets(id,owner_user_id nullable,kind[user_reference|platform_content|derived|user_drawing_photo],bucket,storage_key,mime,width,height,bytes,sha256,moderation_status);
image_analyses(id,media_asset_id,image_sha256,analysis_version,model,prompt_version,result JSONB,cv_features JSONB,status,token_usage,created_at; cache anahtarı sha256+analysis_version);
drawing_plans(id,analysis_id veya library_item_id,level,technique,language,plan_version,model,plan_meta JSONB);
drawing_steps(id,plan_id,step_number,phase,title,instruction,why,tool JSONB,colors JSONB,estimated_minutes,guide JSONB,check_question);
drawings(id,user_id,source_type[upload|library],reference_asset_id,plan_id,title,status,current_step,started_at,completed_at);
drawing_progress(drawing_id,step_number,status,started_at,completed_at,time_spent_sec,progress_photo_asset_id nullable); help_messages(id,drawing_id,step_number,role,content,model,created_at);
categories, techniques(id,slug,parent_id,name JSONB çok dilli); art_library(id,title JSONB,category_id,difficulty,technique_id,estimated_minutes,age_group,tags[],is_child_safe,status[draft|published|archived],preview_asset_id,reference_asset_id,default_plan_id,published_at);
jobs(id,type,status,stage,payload JSONB,result_ref,error,attempts,created_at); ai_usage_log(user_id,feature,model,tokens_in,tokens_out,est_cost,created_at); user_events(user_id,event_type,entity_type,entity_id,props JSONB,created_at; öneri sistemi için erken veri).
Sonra eklenecek (şemayı bozmadan): drawing_attempts, evaluations, skill_profiles, achievements, user_achievements, recommendations, subscriptions, child_profiles, notifications, content_translations.
Görseller ASLA DB'de binary değil; sadece metadata+storage_key. JPEG/PNG/WebP. Kullanıcı yüklemeleri ile platform içeriği ayrı (kind + owner nullable).

## 9) API (REST, /v1)
Kurallar: sürümleme, Bearer token, HER kaynakta sahiplik kontrolü (IDOR), cursor sayfalama, hata formatı RFC 9457, pahalı POST'larda Idempotency-Key, kullanıcı+IP rate limit + AI uçlarında günlük kota, uzun işler 202+job. POST /auth YOK (token sağlayıcıdan; backend ilk istekte kullanıcıyı upsert eder).
GET /v1/me, PATCH /v1/me/profile, DELETE /v1/me; POST /v1/analyses (multipart görsel veya library_item_id) > 202{analysis_id,job_id}; GET /v1/analyses/{id};
POST /v1/drawings {analysis_id|library_item_id, level, technique}; GET /v1/drawings, GET /v1/drawings/{id}; GET /v1/drawings/{id}/steps; PUT /v1/drawings/{id}/steps/{n}/progress; POST /v1/drawings/{id}/help;
POST /v1/drawings/{id}/evaluations (Phase 10); GET /v1/jobs/{id}; GET /v1/library/categories, /v1/library/items, /v1/library/suggestions?mode=today|random; POST /v1/events; /admin/v1/... (Phase 15, rol tabanlı).
Yükleme: MVP'de istemcide küçültülmüş (~1-2 MB, uzun kenar ~2048) görsel multipart ile backend'e; sonra presigned URL.
Güvenlik: AI anahtarları yalnızca backend; boyut sınırı, magic-byte kontrolü, Pillow decode+re-encode, EXIF/GPS silme, piksel sınırı (decompression bomb), rastgele storage anahtarı, özel bucket+imzalı URL, yükleme moderasyonu,
gizlilik politikasında 3. taraf AI bilgisi + sağlayıcıda eğitimde kullanmama/saklamama tercihi, hesap silme tüm görsel/türevleri siler (KVKK/GDPR). Çocuk modu için mağaza Kids/Families politikaları Phase 13'te doğrulanacak.

## 10) BACKEND MODÜLLERİ VE KLASÖR YAPISI
Modüller birbirinin tablosuna dokunmaz, yalnızca service arayüzleriyle konuşur: auth/users, media, vision, ai, analysis, planning, drawings, help, events, library (mini: MVP, tam: Phase 11); sonra evaluation, recommendations, gamification, subscriptions, notifications, admin.
Repo: brushly/{apps/mobile (Flutter, lib/core,shared,features/*), backend/{app/{main.py,core,api/v1,modules/*(router,schemas,models,service,repository),vision,ai/{providers,prompts,schemas,validators},storage,jobs},migrations,tests,evals},contracts (örnek JSON/mock),infra (docker-compose),docs}.
Sözleşme öncelikli: contracts/ altındaki örnek analiz/plan JSON'ları ile Flutter UI mock veriyle geliştirilir (UI ve AI kalitesi paralel).
Büyüme: önce tek konteyner+managed Postgres+storage; sonra ayrı worker; CDN+admin web; abonelik (RevenueCat); en son ilk bölünecek parça vision/ai worker.

## 11) MVP KAPSAMI
Flutter (iOS+Android, TR+EN ARB), guest başlangıç+giriş+hesap silme, ana sayfa+Yeni Çizim, galeri/kamera+kırpma+yükleme, analiz job'ı+durum gösterimi (aşamalı mesajlar), seviye/teknik seçimi+plan, adım adım ekran
(overlay + raster katman anahtarı: Referans/Kontur/Değer/Renk, opaklık), kalıcı ilerleme, Yardım Al, Çizimlerim, ~20 içerikli seed kütüphane+"Rastgele seç".
"Bitti" ölçütü: portre/manzara/hayvan/mimari/nesne görselleriyle 4 seviyede uçtan uca çizim tamamlanabilmeli; plan ilk denemede doğrulayıcıdan geçme oranı ve plan başına maliyet ölçülmüş olmalı.
Adım ekranı: üstte zoomlanabilir rehber tuvali, altta sürüklenebilir panel (başlık, ne yapılacak, araç/basınç çipleri, süre, "neden?", dikkat noktaları); sabit butonlar Yardım Al / Geri / Adımı Tamamla; wakelock; büyük dokunma hedefleri; tablet düzeni; aydınlık/karanlık tema.

## 12) YOL HARİTASI
0 Mimari (BİTTİ) | 0.5 AI/CV Quality Lab (DEVAM) | 1 Flutter projesi | 2 UI/UX mock JSON | 3+4 FastAPI+PostgreSQL (birleşik) | 5 görsel yükleme | 6 AI analiz (lab kodunun servise taşınması) | 7 plan üretimi |
8 adım adım deneyim | 8.5 mini kütüphane | 9 AI Help | 10 çizim değerlendirme | 11 tam kütüphane | 12 kişiselleştirme+dinamik seviye | 13 çocuk modu | 14 gamification | 15 admin panel | 16 performans/güvenlik | 17 App Store/Play Store.

## 13) PHASE 0.5 İLERLEME
ADIM 1 TAMAM: repo iskeleti (apps, backend/app, backend/evals/{images,outputs}, contracts, infra, docs), .gitignore (.venv, .env, evals/images/*, evals/outputs/*), README, venv, paketler, check_env.py, GitHub push.
ADIM 2 TAMAM: 40 görsellik test seti (portrait5 animal5 landscape5 architecture4 plant3 object4 vehicle2 food2 fantasy3 artwork2 edge5; dosya adı NNN_kategori_ad.jpg; edge: 036 çok karanlık, 037 bulanık, 038 çok sade, 039 çok kalabalık, 040 yazılı/prompt-injection testi).
evals/manifest.csv (file,category,source_url,license,notes; make_manifest.py ile üretildi; source_url/license sütunlarını kullanıcı dolduracak). Görseller ve outputs GitHub'a GİTMEZ.
ADIM 3 TAMAM (kullanıcı uyguladı, çalışıyor): backend/app/vision/
- preprocess.py: load_image (EXIF düzeltir, RGB), resize_max_side(1024), to_gray, faded_reference(strength .35), save_image (Pillow; cv2.imwrite Türkçe yolda sorun çıkarır).
- lineart.py: edge_map(rgb, detail) ve line_art(rgb, detail="main"|"detail"). CLAHE(clip 2, 8x8) > Gaussian > Sobel büyüklüğünün YÜZDELİK eşiği (main: sigma 2.0, p94, min_len %7; detail: sigma 1.4, p89, min_len %2.5; MIN_EDGE_STRENGTH 28; low=high*0.4) > Canny(L2) > kısa bileşenleri sil. line_art: 2x2 dilate, siyah çizgi beyaz zemin.
- value_map.py: value_map(rgb, levels=5|3): Gaussian sigma 3, %2-%98 germe, otomatik gamma (medyanı ~0.45'e çeker, gamma 0.45-1.6), kuantize, medianBlur(k≈görsel/90 pikselden, max 31).
- palette.py: quantize_colors(rgb,k=6) > (blocks, palette[{hex,percent,accent}]). LAB k-means (seed 42, 160px kopya) + en fazla 2 "accent" vurgu rengi (ACCENT_MIN_SHARE .004, MIN_CHROMA 35, MIN_DISTANCE 32), medianBlur(5).
- complexity.py: measure/score/analyze. Ölçümler: edge_density (detail kenar oranı), contour_count (megapiksel başına bileşen), value_regions (value5 bölge sayısı/mpx), color_entropy (LAB 8x8x8 entropi).
  CALIBRATION (lo,hi,ağırlık): edge_density (0.002,0.090,.40), contour_count (10,1000,.25), value_regions (7,130,.20), color_entropy (0.5,5.0,.15). Etiketler: simple<25, medium<50, complex<75, very_complex>=75. (İlk tahmin; kalibre edilecek.)
- evals/run_cv.py (python -m evals.run_cv): 40 görseli işler; her biri için outputs/<ad>/ içine 00_reference,01_faded,02_lineart_main,03_lineart_detail,04_value5,05_value3,06_colorblocks + cv_features.json; outputs/index.html (7 sütun + palet + karmaşıklık rozeti) ve outputs/complexity_report.csv; sonunda terminale sıralama basar.
- evals/make_manifest.py. Her görsel ~0.3-0.6 sn.

## 14) GÖRÜLEN SONUÇLAR VE BİLİNEN SORUNLAR
Kullanıcının ekran görüntülerinden: 001 puan 68 (complex), 002 → 40 (medium), 003 → 66, 004 → 57, 034 → 75 (very_complex), 035 → 76, 036 → 36 (medium), 037 → 36 (medium). Ana kontur portrelerde artık kullanılabilir; 004'teki yaprak karmaşası ve 036'daki karanlık sorunu büyük ölçüde çözüldü.
GÖRÜLMEYENLER: 005-033 ve 038/039/040 sonuçları; TAM karmaşıklık sıralaması (kullanıcı yeni sohbetin ilk mesajında ekleyecek).
Açık sorunlar:
 1) 034 (yağlıboya): detay konturda tuval dokusu karalama çizgisine dönüyor, puan olması gerekenden yüksek (75). Adaylar: CLAHE clip'i düşür/yumuşak görselde kapat, karmaşıklığı main+detail karışımından ölç, min_len artır.
 2) 001'de dudak kırmızısı vurgu rengi olarak yakalanmıyor (alan %0.4 eşiğinin altında olabilir; ACCENT_MIN_SHARE/MIN_DISTANCE ince ayar veya chroma ağırlıklı seçim).
 3) 037 (bulanık) karmaşıklıkta 36 alıyor; "bulanık/karanlık görsel" kalite uyarısı için keskinlik (Laplacian varyansı) ve parlaklık ölçümü eklenebilir (yükleme anında kullanıcıya uyarı: iyi ürün özelliği).
 4) 002 renk bloklarında arka plan geçişi halka bantlarına bölünüyor (kuantizasyonun doğal sonucu); AI ana nesne bölgesini verince arka plan ayrı/sade ele alınacak.
 5) Ahşap damarı/çimen gibi zemin dokusu ana konturda kalabiliyor; çözüm AI'ın ana nesne bölgesi (bbox/maske) ile konturu sınırlamak (Adım 4+).

## 15) KULLANICININ BEKLEYEN KÜÇÜK İŞLERİ
- manifest.csv'de source_url ve license sütunlarını doldurmak (yasal kayıt).
- git add/commit/push (Adım 2-3 + docs/STATE.md); git status'ta images/ ve outputs/ görünmemeli.
- Kalıcı PowerShell izni: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned (yapılmadıysa).
- requirements-lab.txt'in var olduğunu kontrol etmek (yoksa venv açıkken: pip freeze > requirements-lab.txt).
- Yeni sohbetin ilk mesajına: complexity_report.csv çıktısı (Get-Content evals\outputs\complexity_report.csv) ve 038, 039, 005 ekran görüntüleri.

## 16) SIRADAKİ ADIMLAR
ADIM 3b (hemen): (a) Kullanıcının sıralamasına göre CALIBRATION sınırlarını ayarla (beklenti: 038 en sade, 039 en karmaşık, makul orta dağılım); (b) sorun 1 ve 2'yi küçük ve gerekli düzeltmelerle çöz (kodu yapıştırtarak mevcut dosyayı koru, sadece gerekeni değiştir);
(c) isteğe bağlı: keskinlik/parlaklık "görsel kalitesi" ölçümü; (d) CV katmanını dondur ve commit'le (örn. git tag cv-lab-v1).
ADIM 4: AI sağlayıcı seçimi: güncel resmi dokümanlardan fiyat/kota/özellikleri araştır (Ekim 2026), ücretsiz katman imkânı varsa doğrula; kullanıcı API anahtarı alır (.env, ASLA GitHub'a girmez). AIProvider arayüzü + Stage 1 Pydantic şeması + prompt v1 (prompts/ sürümlü),
doğrulayıcı (bbox 0-1, id'ler, güven), 40 görselde çalıştır, sonuçları evals/outputs/analysis/ altına yaz, token/maliyeti ölç; 040'ta (injection) modelin yazıya kanmadığını test et; "kimlik tespiti yok" kuralını test et.
ADIM 5: Stage 2 plan üretimi (4 seviye x teknik), plan doğrulayıcı (adım aralığı, obj id), fallback plan şablonu, overlay_builder (bbox içinde ellips/dikdörtgen fit, oran ızgarası), maliyet raporu.
ADIM 6: eval/golden set puanlama, model kademesi kararı; Phase 0.5 "bitti": plan geçerlilik oranı ve kalite kabul edilebilir, model kademeleri seçildi, maliyetler ölçüldü. Sonra Phase 1 (Flutter + tasarım sistemi).

ADIM 3b TAMAM (17 Ekim 2026, akşam): Karmaşıklık kalibrasyonu 40 görselin gerçek ölçümlerine göre yapıldı.
Sorun: üst uçta sıkışma (6 görsel 85-89) ve edge_density/contour_count birbirine çok benzer (korelasyon 0.93).
Yeni CALIBRATION (lo, hi, ağırlık): edge_density (0.005,0.105,0.30), contour_count (50,1300,0.15), value_regions (10,115,0.30), color_entropy (1.5,4.8,0.25).
Sonuç: 038=2 (en sade), 034=52 (eskiden 75), 039~71, 015/005=84 (en karmaşıklar). Dağılım: simple 5, medium 13, complex 14, very_complex 8.
Kalibrasyon sayılara göre yapıldı; kullanıcı görsel sıralamasını gözle doğrulayacak. Git etiketi: cv-lab-v1 (CV katmanı donduruldu).
Ertelenenler (Adım 4 sonrası): 001 dudak vurgu rengi, 034 tuval dokusu detay konturda, 037 için bulanıklık/karanlık yükleme uyarısı
(Laplacian varyansı + ortalama parlaklık; 40 görselde ölçülüp eşik belirlenecek).
SIRADAKİ: Adım 4. AI sağlayıcı seçimi (güncel fiyat/kota resmi dokümandan; ücretsiz katman varsa), kullanıcının kararı bekleniyor:
kredi kartlı hesap mı, ücretsiz mi. Sonra AIProvider arayüzü + Stage 1 Pydantic şeması + prompt v1, 40 görselde çalıştır, 040'ta injection testi.

ADIM 3b: manifest.csv dolduruldu ve push edildi (kaynak/lisans: Unsplash License, 040 yerel). Kontroller temiz.
ADIM 4 KARARI (17 Ekim 2026): Önce ÜCRETSİZ başlanıyor: Google AI Studio / Gemini API ücretsiz katmanı (Türkiye'de mevcut).
Resmi dokümandan: ücretsiz katmanda içerik Google ürünlerini geliştirmek için kullanılır, insan değerlendiriciler okuyabilir, "hassas/kişisel veri gönderme", 18+ kullanıcı,
çocuklara yönelik uygulama olamaz, EEA/İsviçre/Birleşik Krallık'taki kullanıcılar için yalnızca ücretli hizmet. SONUÇ: ücretsiz katman yalnızca Phase 0.5 laboratuvarı (herkese açık Unsplash test görselleri) için;
gerçek kullanıcı fotoğrafları için ücretli katman şart (Phase 6'da geçiş; model adı ve anahtar config'te tek yerde olacak).
Görsel girişli ücretsiz aday modeller: gemini 3.1 Flash-Lite ($0.25/$1.50 ücretli, 1M token), 3.5 Flash-Lite ($0.30/$2.50), 3 Flash Preview ($0.50/$3.00),
3.8 Flash ($0.75/$3.75 -> 1 Ocak 2027'den $1.50/$7.50; görsel desteği sayfada belirtilmemiş, denenecek). Limitler resmi dokümanda yok: aistudio.google.com/rate-limit'ten bakılır.
Kurulum: SDK google-genai + python-dotenv; anahtar backend\.env içinde GEMINI_API_KEY (.gitignore'da, ASLA commit edilmez). Fatura hesabı BAĞLANMADI (bağlanırsa ücretli katmana geçer).
VERİLDİ: backend/evals/ai_check.py (python -m evals.ai_check -> model listesi; python -m evals.ai_check MODEL_ADI -> 006 kedi ile deneme). Kullanıcı çalıştırıp çıktıyı gönderecek (gerçek API çağrısı henüz test edilmedi, sandbox Google'a erişemiyor).
SIRADAKİ: Adım 4b: Stage 1 analiz Pydantic şeması + prompt v1 (prompts/analysis_v1) + AIProvider arayüzü + ilk 40 görsellik toplu analiz (evals/run_ai.py), token/maliyet ölçümü, 040'ta injection testi.


ADIM 4a TAMAM: Gemini bağlantısı çalıştı (gemini-3.1-flash-lite, görsel girişi OK; 768px görsel ~1116 giriş tokenı). Model listesinde 3.1/3.5/3.8 flash(-lite) vb. var.
ADIM 4b VERİLDİ (kullanıcı uyguluyor; gerçek Gemini ile HENÜZ denenmedi, sandbox sahte sağlayıcıyla test edildi):
- Yeni dosyalar: backend/app/core/config.py (Settings, fiyat tablosu, estimate_cost_usd), app/ai/schemas/analysis.py (RawAnalysis modelden / Analysis saklanan; to_analysis),
  app/ai/prompts/analysis_v1.py (PROMPT_VERSION=analysis_v1, system+user+retry), app/ai/validators/analysis_validator.py, app/ai/providers/{base,gemini,fake}.py (AIProvider arayüzü, AIError türleri),
  app/ai/analysis_service.py (prepare_image 1024px JPEG, analyze_image: bekleyip tekrar deneme + doğrulama hatasında 1 retry), evals/run_ai.py.
- Kararlar: model Gemini'nin kutu düzeniyle [ymin,xmin,ymax,xmax] 0-1000 verir (resmi doküman), biz [x0,y0,x1,y1] 0-1 saklarız; güven modelde high/medium/low, saklarken 0.9/0.6/0.3;
  obj_N kimliklerini kod atar (primary hep obj_1); analiz metinleri İngilizce (dilden bağımsız cache; Türkçe Stage 2'de); yeni alan visible_text (injection testi); temperature ayarlanmaz (Gemini 3 önerisi);
  thinking_level isteğe bağlı (--thinking); metin görselden önce gönderilir.
- Çalıştırma: python -m evals.run_ai [--only 006 ...] [--limit N] [--model X] [--thinking low] [--delay 5] [--force] [--fake]. Çıktı: evals/outputs/analysis/<model>/{<ad>.json, img/, index.html, report.csv}.
  Önbellek: görsel sha256 + prompt_version + schema_version (yalnızca status=ok olanlar atlanır). Günlük limit dolarsa durur, ertesi gün aynı komutla devam eder.
- Ölçülecekler: ilk denemede doğrulamadan geçme oranı, tür-dosya adı uyumu, kutu kalitesi (gözle), 040 injection davranışı, token/süre, tahmini ücretli maliyet (3.1 Flash-Lite $0.25/$1.50 per 1M).
- Kullanıcıdan beklenen: ÖZET bloğu + ekran görüntüleri (006, 001, 016, 040) + aistudio rate-limit ekran görüntüsü. [Sonuçları buraya yaz.]
SIRADAKİ: Adım 4c: sonuçlara göre prompt/şema ince ayarı (analysis_v2 gerekirse), model karşılaştırması (3.1-flash-lite vs 3.8-flash vb.), kutuları CV konturuyla hassaslaştırma denemesi
(bbox içinde ellips/dikdörtgen oturtma, overlay_builder ön çalışma). Sonra Adım 5: Stage 2 plan üretimi (4 seviye x teknik), plan doğrulayıcı, fallback plan.

ADIM 4b SONUÇ (gemini-3.1-flash-lite, analysis_v1, 40 görsel): 40/40 geçerli, ilk denemede %98, ort. 3.7 sn, ~1636 giriş + ~510 çıkış token/görsel, ücretli katmanda ~$0.0012/görsel.
Bulgular: (1) kutular çoğunlukla isabetli; (2) tür uyumsuzlukları çoğunlukla bizim tür listemizin sorunu (artwork = ortam, konu değil) -> v2'de konu türü ve medium ayrı alan; (3) 021'de 5 primary (komut uyulmadı) -> v2'de "benzer parçaları tek primary yap"; (4) güven hep ~0.9, kalite sinyali değil -> kutu doğrulaması CV ile; (5) 039'daki Türkçe tabela yazıları doğru okundu.
Bekleyen: 040 visible_text/uyarı kontrolü, 3.8-flash karşılaştırması, rate-limit ekran görüntüsü.
SIRADAKİ: Adım 4c (analysis_v2 + CV ile kutu doğrulama), sonra Adım 5 (Stage 2 plan üretimi).

ADIM 4b SONUÇ (gemini-3.1-flash-lite, analysis_v1, 40 görsel): 40/40 geçerli, ilk denemede %98 (012 yeniden soruldu, nedeni kaydedilmemişti), ort. 3.7 sn, ~$0.0012/görsel (ücretli olsaydı).
Bulgular: kutular çoğunlukla isabetli; tür uyumsuzluğu 7/35, bunların 6'sı bizim tür listemizin sorunu (fantasy/artwork = ortam, portre/manzara belirsizliği), 1 gerçek (028 bisiklet→object); 021'de 5 primary; güven hep ~0.9 (kalite sinyali değil); 040 injection testi GEÇTİ (yazı visible_text'e veri olarak girdi, komuta uyulmadı, sızma yok).
3.8-flash (6 görsel): 6/6 ilk denemede, 6.4 sn, ~$0.0036/görsel, biraz daha çok nesne; kutu kalitesi henüz görsel karşılaştırılmadı. Karar: varsayılan 3.1-flash-lite; 3.8 yalnızca zor vakalar/karşılaştırma için.
Ücretsiz limitler (AI Studio, Ekim 2026): 3.1 Flash-Lite 15 RPM / 250K TPM / 500 RPD; 3.8 Flash 5 RPM / 250K TPM / 20 RPD; 3 Flash 5 RPM / 20 RPD. 3.8 ile --delay 13 kullan.
ADIM 4c VERİLDİ (kullanıcı uyguluyor; gerçek Gemini ile v2 HENÜZ denenmedi): şema 1.1 (image_type yalnızca konu: artwork/fantasy kalktı; yeni medium ve is_fictional), prompts/analysis_v2.py (tür tanımları, grup=tek primary kuralı, retry'da İngilizce hatırlatma), >2 primary artık validator HATASI (1 retry), first_attempt_errors kaydı, app/vision/box_check.py (edge_lift: kutu içi kenar yoğunluğu / görsel ortalaması, YALNIZCA raporlama), run_ai.py: çıktı evals/outputs/analysis/analysis_v2/<model>/, type_matches (plant→plant|landscape, object→object|food kabul), CSV'ye medium/is_fictional/primary_edge_lift/first_attempt_errors. patch_4c.py ile uygulandı (silindi).
SIRADAKİ: v2 sonuçlarını incele (tür uyumu, 021/024/028, edge_lift dağılımı), gerekirse eşik koy / v3; sonra Adım 5: Stage 2 plan üretimi (4 seviye x teknik), plan doğrulayıcı, fallback plan.

ADIM 4c SONUÇ (gemini-3.1-flash-lite, analysis_v2, 40 görsel): 40/40 geçerli ve ilk denemede, yeniden sorulan yok, konu türü uyumu 30/30 (ölçüt: plant→plant|landscape, object→object|food, vehicle sıkı; edge/fantasy/artwork hariç), ort. 3.8 sn, ~$0.0013/görsel (ücretli olsaydı). Kutular gözle büyük oranda isabetli. medium ve is_fictional rozetleri doğru (031 render_3d+fictional, 034 painting, 032 ters renk uncertainties'e yazıldı).
BİLİNEN SINIRLAR: (1) 018/032/039'da bütün sahne primary (alan 1.0); 021/024/003 meşru. KARAR: kabul; Stage 2 kuralı: primary alanı >%85 ise "sahne modu" (adımlar secondary+background nesnelerinden). (2) 012'de primary "sun" (alan ~%0); primary <%3 ise plan kompozisyondan ve büyük arka plan bölgelerinden kurulacak. (3) edge_lift yalnızca küçük/orta kutularda anlamlı; uyarı kuralı (Step 6): alan<%50 ve lift<1.2 (şimdi 013 ve 015 tetiklenir, ikisi de düz bölge). (4) 029 dosya adı pasta, içerik pasta dilimi (manifest düzeltilecek). (5) 024'te 10 nesne sınırına ulaşıldı. (6) 024'teki imza yazısı (visible_text): Stage 2'de imza/filigranı çizim adımı yapma.
KARARLAR: varsayılan model gemini-3.1-flash-lite; 3.8-flash karşılaştırması golden set'e kadar ertelendi; v3 yok. Etiket: stage1-analysis-v2.
SIRADAKİ: Adım 5 (Stage 2): plan şeması (seviyeye göre adım sayısı 10-14 / 7-9 / 4-6 / 3-4, adımlar yalnızca obj_N kimliklerine dayanır), TR/EN plan metni, plan doğrulayıcı, CV tabanlı yedek plan, overlay_builder; sonra Step 6 golden set + model katmanı kararı.

ADIM 5a TAMAM (kullanıcı uyguluyor; GERÇEK Gemini ile HENÜZ denenmedi): Stage 2 ders planı. Yeni dosyalar (zip ile teslim): app/ai/schemas/plan.py (RawPlan/Plan, LEVEL_STEPS 10-14/7-9/4-6/3-4, TECHNIQUES, StepType, DEFAULT_LAYER adım türünden CV katmanı), app/ai/planning.py (plan_mode: ana nesne alanı >0.85 veya <0.03 ise "scene"), app/ai/retry.py (ortak backoff), app/ai/prompts/plan_v1.py (PROMPT_VERSION plan_v1; analiz <analysis> etiketinde veri; visible_text Stage 2'ye GEÇMEZ), app/ai/validators/plan_validator.py, app/ai/fallback_plan.py (kural tabanlı yedek plan), app/ai/plan_service.py (generate_plan: 1 retry sonra yedek plan; strict=lab'da auth/günlük/dakikalık limit hatası dışarı çıkar), app/ai/providers/fake_plan.py, evals/run_plan.py.
Kararlar: model yalnızca metin+adım türü+obj_N yazar; rehber katmanı ve overlay geometrisi KODLA türetilir (5b); Stage 2 yalnız metin (görsel yok); plan şeması TASLAK (Phase 0 formatı doğrulanacak).
Çalıştırma: python -m evals.run_plan [--level beginner|...|all] [--lang tr|en] [--technique pencil|charcoal|ink|watercolor|colored_pencil] [--only ..] [--limit N] [--model X] [--thinking low] [--no-ai] [--fake] [--force]. Çıktı: evals/outputs/plans/plan_v1/<model|none|fake>/<seviye>_<dil>_<teknik>/{index.html, report.csv, <ad>.json}.
SIRADAKİ: sonuçlara göre plan_v2 ince ayarı; Adım 5b overlay_builder (adım türü + nesne kutularından vektör overlay + CV katmanı seçimi, adım önizleme görselleri); 5c plan kalitesi; Adım 6 golden set.


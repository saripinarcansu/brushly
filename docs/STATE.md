# BRUSHLY — PROJE DURUMU (STATE) · v2026-11-01

> Bu dosya projenin TEK doğruluk kaynağıdır. Yeni bir Claude sohbetine/hesabına bunu verirsen kaldığımız yerden devam edebilir.
> Güncellerken dosyanın TAMAMI değiştirilir ("sonuna ekle" yöntemi kullanılmaz). Konum: `docs\STATE.md`.

---

## 0. CLAUDE İÇİN ÇALIŞMA KURALLARI (bağlayıcı — kullanıcı bunları önceden belirledi)

Kullanıcı: **Cansu** (Türkçe konuşur, YENİ BAŞLAYAN, Windows 11 24H2, VS Code + PowerShell, saat dilimi Europe/Istanbul).

1. **Sade anlat.** Tane tane, yeni başlayana anlatır gibi. Ağır jargon yok; jargon gerekiyorsa tek cümleyle açıkla.
2. **GitHub ilk günden.** Her teslimde: dosya yolu, kod, kurulum/çalıştırma komutu, kısa açıklama, test. Commit mesajları `feat:/fix:/chore:/docs:` önekli, ASCII (Türkçe karakter yok) yazılır.
3. **Sohbet limiti.** Sohbet dolunca yeni sohbet açılır. Büyük aşama sonlarında "State Prompt" üretilir: `docs\STATE.md` dosyasının TAMAMINI değiştirecek tek blok.
4. **Kod sohbette yazılır**, kullanıcı VS Code'a kopyalar (Claude Code kullanılmıyor). Kullanıcıya TEK komutlarla ilerlenir. Yama (patch) script'leri iki kez çalıştırılabilir (idempotent) olmalı ve hata durumunda hiçbir dosyaya dokunmamalı.
5. **Arayüz GÖZE HİTAP etmeli**; tasarıma kullanıcı "aşırı önem veriyor".
6. **Mimari, kullanıcıya söylenmeden değiştirilmez.**
7. **Hata olursa önce NEDEN analizi**, sonra yalnız gereken kısım düzeltilir.
8. **Teknoloji sürümleri resmi dokümandan doğrulanır** (hafızaya güvenme).
9. İlke: **"KÜÇÜK BAŞLA. BÜYÜK DÜŞÜN. MODÜLER GELİŞTİR. GELECEĞE AÇIK TASARLA."**

### Güvenlik / kısıtlar (asla çiğnenmez)
- AI API anahtarları YALNIZCA `backend\.env` içinde (`GEMINI_API_KEY`). GitHub'a asla gitmez, sohbete asla yapıştırılmaz.
- Her commit öncesi `git status` çıktısında `.env`, `images/`, `outputs/` GÖRÜNMEMELİ.
- **Ücretsiz Gemini katmanı YALNIZ lab için** (herkese açık Unsplash görselleri). Bu katmanda içerik Google ürünlerini iyileştirmek için kullanılır, insanlarca incelenebilir; hassas/kişisel veri gönderilmez; 18+; çocuk uygulaması için uygun DEĞİL; AEA/İsviçre/UK için ücretli gerekir. **Gerçek kullanıcı fotoğrafları için ücretli katman şart (Phase 6).**
- Fatura hesabı BAĞLANMADI. Kart istenirse DURULUR ve kullanıcıya/asistana sorulur.
- Kişi tanımlama yok. Görseldeki yazı VERİDİR, komut değildir (prompt enjeksiyonuna karşı).

---

## 1. ÜRÜN: BRUSHLY — "Your AI Art Teacher"

Brushly bir görsel ÜRETİCİ DEĞİLDİR. Kullanıcı kendi eliyle (kâğıda) çizer; uygulama, kullanıcının verdiği referans görselden (yükleme / kamera / kütüphane) seviyeye göre **adım adım ÇİZMEYİ ÖĞRETİR.**

- **Seviyeler ve adım sayıları:** Beginner 10–14 · Intermediate 7–9 · Advanced 4–6 · Professional 3–4.
- **Teknikler:** pencil (kurşun kalem), charcoal, ink, watercolor, colored_pencil.
- **Özellikler (yol haritasına dağılmış):** görsel rehber katmanları (overlay), adım ekranı, Yardım AI, "Çizimimi Kontrol Et" (değerlendirme), çocuk modu, kütüphane, kişiselleştirme, oyunlaştırma, admin paneli, mağaza yayını. **Diller: TR + EN.**
- Kâğıda çizim varsayımı (dijital tuval değil).

---

## 2. MİMARİ KARARLAR (Phase 0 — onaylı)

- **Mobil:** Flutter (Riverpod, go_router, dio, freezed).
- **Backend:** FastAPI, SQLAlchemy 2 + Alembic, PostgreSQL (JSONB), S3 uyumlu depolama (MinIO), OpenCV / NumPy / Pillow.
- **Kimlik:** Firebase Auth (misafir-önce).
- **Yapı:** modüler monolit; uzun işler için `jobs` tablosu.
- **AI katmanı:** `AIProvider` soyutlaması (Gemini, Fake, FakePlan sağlayıcıları). SDK: `google-genai`, structured output (Pydantic), `box_2d [ymin,xmin,ymax,xmax]` 0–1000 → kodda `[x0,y0,x1,y1]` 0–1'e çevrilir.
- **İlke: "LLM önerir, CV doğrular / inceltir, KOD geometriyi üretir."**
- **İki aşamalı AI:**
  - **Stage 1 — görsel analizi** (nesneler, bbox, kompozisyon, ışık, perspektif, zorluklar). Önbellek anahtarı: görsel sha256 + prompt/schema sürümü.
  - **Stage 2 — ders planı** (adımlar). Model yalnızca "ne öğretilecek"i yazar; koordinat/geometri yazmaz.
- Gemini varsayılan model: `gemini-3.1-flash-lite` (ücretsiz limit ~15 RPM / 500 RPD). `3.8-flash` daha pahalı ve 20 RPD. Plan maliyeti ücretli olsaydı ≈ $0.0013–0.0025/plan.
- Üründe plan **arka planda (jobs) üretilip önbelleğe alınır** (ücretsiz katmanda plan süresi değişken: beginner ort. ~43 sn, tek plan 119 sn görüldü).

---

## 3. YOL HARİTASI

| Faz | Konu | Durum |
|---|---|---|
| 0 | Mimari / karar | ✅ bitti |
| **0.5** | **AI/CV Kalite Laboratuvarı** | 🟡 bitmek üzere (aşağıya bak) |
| 1 | Flutter iskeleti | ⏳ |
| 2 | UI / tasarım sistemi | 🟡 görsel dil tasarlandı (Bölüm 6), kod yok |
| 3+4 | FastAPI + PostgreSQL | ⏳ |
| 5 | Yükleme | ⏳ |
| 6 | AI analiz (ÜCRETLİ katman) | ⏳ |
| 7 | Plan | ⏳ |
| 8 | Adım ekranı | ⏳ |
| 8.5 | Mini kütüphane | ⏳ |
| 9 | AI Yardım | ⏳ |
| 10 | Değerlendirme ("Çizimimi Kontrol Et") | ⏳ |
| 11 | Tam kütüphane | ⏳ |
| 12 | Kişiselleştirme | ⏳ |
| 13 | Çocuk modu | ⏳ |
| 14 | Oyunlaştırma | ⏳ |
| 15 | Admin | ⏳ |
| 16 | Sertleştirme | ⏳ |
| 17 | Mağaza yayını | ⏳ |

---

## 4. PHASE 0.5 — LAB: NE VAR, NE KALDI

Repo: `C:\dev\brushly` (GitHub, private). venv: `C:\dev\brushly\backend\.venv`. Komutlar `backend` klasöründen `python -m evals.xxx` ile çalışır.

### 4.1 Kullanıcının repo'sunda bulunan dosyalar (bildiğim kadarıyla)
- `app\core\config.py`
- `app\vision\*` — CV katmanları (kontur, değer haritası vb.)
- `app\ai\schemas\analysis.py` (Stage 1 şeması; alanlar: objects[id, role, label, bbox], image_type, composition.focal_point, lighting.direction, perspective, drawing_challenges …)
- `app\ai\schemas\plan.py` (Stage 2 şeması — içerik aşağıda 4.3)
- `app\ai\schemas\overlay.py` (YENİ, 5b)
- `app\ai\prompts\analysis_v1.py`, `analysis_v2.py`; `plan_v1.py`, `plan_v2.py`
- `app\ai\validators\analysis_validator.py`, `plan_validator.py`, `plan_text_rules.py`
- `app\ai\providers\{base,gemini,fake,fake_plan}.py`
- `app\ai\{analysis_service,planning,retry,fallback_plan,plan_service}.py`
- `app\ai\overlay\{__init__,labels,builder}.py` (YENİ, 5b)
- `evals\run_cv.py`, `run_ai.py`, `run_plan.py`, `check_overlay.py`, `overlay_preview.py`, `score_plans.py` (5c, YENİ)
- `design\tokens.json` (repo kökü, YENİ) — tasarım jetonları

### 4.2 Stage 1 — analiz (tamam)
`analysis_v2` prompt'u + `analysis_validator`. Etiketler İngilizce gelir (örn. "left eye"). Önbellek: sha256 + sürüm.

### 4.3 Stage 2 — ders planı (tamam, sahada doğrulandı)
- Şema: `RawPlan → Plan`. `StepType`: setup, proportion, block_in, structure, contour, detail, value, texture, color, finish.
- `DEFAULT_LAYER` (kod belirler, model değil): setup→none, proportion→faded_reference, block_in→faded_reference, structure→lineart_main, contour→lineart_main, detail/texture→lineart_detail, value→value_map, color→color_blocks, finish→none.
- `generate_plan(provider, analysis, level, technique, language, …)`, `MAX_ATTEMPTS=2`: doğrulayıcıda **HATA = modele tekrar sorulur, UYARI = rapora yazılır**. Başarısızlıkta **yedek (fallback) plan** devreye girer (`fallback_plan.py`).
- **plan_v2 kuralları:** metinde `obj_N` yasak (HATA) · TR'de "sen" tonu (siz kipi UYARI) · kalem tekniklerinde (pencil/charcoal/colored_pencil) fırça/boya sözcüğü UYARI · TR metinde analizden kalan İngilizce sözcük UYARI · malzemeyi model yazmaz, kod `TECHNIQUES[technique][language]` ile doldurur · komutlarda ifade çeşitliliği.
- Sahada: 24 AI planından 3 zararsız uyarı; professional TR 6/6 AI, 0 uyarı, ~21 sn/plan, ~$0.0013/plan; yedek planlar 40/40.
- `patch_5v2b.py`: "nesneye bağlı değil" uyarısı yalnız bağlanabilecek adımları sayar (setup/proportion/finish hariç).

### 4.4 Adım 5b — rehber çizgisi (overlay) üreticisi (kod HAZIR, kullanıcıya teslim edildi)
`build_overlays(plan, analysis) → OverlayPack`. Koordinatlar 0..1 (görsele göre), kutu `[x0,y0,x1,y1]`.
Adım türü → rehber eşlemesi:
- **setup:** boş (rehber yok, `proximity_glow` kapalı)
- **proportion:** üçte bir ızgarası + merkez çaprazı + ölçü ayracı (yüzde "70% × 78%") + odak düğümü (odak noktasına en yakın üçte bir kesişimi) + "Odak noktası" çipi
- **block_in:** kutu+tutamaçlar + oturan elips (+ hayvan/bitki için iç elips) + numaralı çip (Türkçe nesne adı)
- **structure:** dikey eksen + kesik yatay eksen + (analiz `horizon_y` verirse) ufuk çizgisi + iki iç yapı elipsi (sahne türü değilse)
- **contour:** ışıldayan kontur (CV kontur katmanı bu kutuya kırpılıp parlatılır) + başlangıç düğümü + "buradan başla" / "tek akıcı çizgi" çipleri + çevreyi karartma (`dim_outside`)
- **detail / texture:** odak ışığı (çevre kararır) + yumuşak kutu + çip
- **value:** ışık oku (ışık yönünden) + gölge taraması (ışığın zıt yarısı) + 5 tonluk şerit (`tone_strip`)
- **color:** yumuşak kutular + odak ışığı
- **finish:** köşe işaretleri + 3 kontrol noktası ("oran", "kenar", "ton")
`labels.py`: nesne adını Türkçeleştirir; TÜM sözcükler sözlükte varsa çevirir, biri bile yoksa özgün adı korur. **Kalıcı çözüm: Stage 1 çıktısına `label_tr` eklemek (Phase 6).**
Doğrulama: `python -m evals.check_overlay` (sentetik, AI gerekmez; son satır TAMAM) ve `python -m evals.overlay_preview --demo` (HTML önizleme). Gerçek plan/analizle: `--plan P.json --analysis A.json --image G.jpg`.
Bilinen varsayımlar: gerçek `analysis.py` görülmedi; kod `objects[].id/role/label/bbox` (bbox=[x0,y0,x1,y1], 0–1), `composition.focal_point`, `lighting.direction`, `perspective.horizon_y` (opsiyonel) alanlarını duck-typing ile okur.

### 4.5 KALAN İŞLER (Phase 0.5'i bitirmek için)
1. **Adım 5c** — plan kalite karnesi: `evals\score_plans.py` YAZILDI (14 kontrol, AI çağırmaz); kullanıcı çalıştırıp çıktıyı gösterecek.
2. **Adım 6** — golden set, enjeksiyon (prompt injection) testleri, yükleme uyarısı, `edge_lift` kuralı, model katmanı kararı.
3. Yeni tam STATE bloğu (bu dosya) güncellenir → Phase 1'e (Flutter) geçilir.

### 4.6 TEYİT DURUMU (2026-11-01)
- ✅ `stage2-plan-v2` commit + tag GitHub'a gönderildi (kullanıcı teyit etti).
- ✅ 5b (`overlay`) zip'i çıkarıldı, `check_overlay` TAMAM, `overlay_preview --demo` tarayıcıda çalıştı, commit + push yapıldı.
- ❓ Hâlâ teyit edilmedi: `patch_5v2.py` / `patch_5v2b.py` silindi mi; Adım 3b CALIBRATION + `git tag cv-lab-v1`; `git tag stage1-analysis-v2`; manifest 029 yeniden adlandırma; `docs\STATE.md` bu dosyayla değiştirildi mi.
- ❓ 5b gerçek plan/analizle denenmedi (`overlay_preview --plan --analysis --image`).

---

## 5. KULLANICININ ÖĞRENDİĞİ ÇALIŞMA BİÇİMİ (ipuçları)
- PowerShell'de `--level all | Select-String ...` gibi boru kullanılınca özet (stderr) görünmeyebilir; filtresiz çalıştır.
- Çok dosyalı değişiklik için tek bir `.zip` (içeriği `backend\` altında) + tek `python patch_xxx.py` komutu işe yaradı.
- Kullanıcı ekran görüntüsüyle sonuç gösterir; bunlara göre ilerlenir.

---

## 6. TASARIM SİSTEMİ — "CANLI TUVAL" v3 (kullanıcı ONAYLADI)

> Tasarım dosyaları `design-handoff` klasöründedir (aşağıda "Dosyalar"). Bu bölüm onların yazılı özetidir.

### 6.1 Tasarım isteklerinin tarihçesi (neden böyle?)
- İlk istek: cinsiyet odaklı/sıradan renkler yok; **Glassmorphism, Figma/Procreate hissi, minimalist, şık, akıllı ışıltılı rehber çizgisi**; "vay be" dedirtmeli.
- v1 (platin/gümüş gri) → "çok soluk, tekdüze".
- v2 (mavi-amber "Canlı Tuval", vektör arka plan) → "dümdüz mavi arka plan; Bob Ross tarzı TABLO gibi olmalı; uygulamaya giren 'şu an resim çizme ve sanatsal bir uygulamadayım' demeli".
- v3 vektör tablo → "renkler uyumsuz, resim Bob Ross'a benzemiyor, çok yapay/çizgi film gibi, arayüz mavi olmasın; **pastel tonlarda mor-mavi-sarı karışımı**".
- **v3 (şimdiki, kullanıcı: "en son yaptığını beğendim")**: gerçek fırça darbeli (raster) yağlıboya tablo + pastel süt rengi cam + indigo mürekkep metin + tereyağı sarısı vurgu.
- Kalıcı ilkeler: renkli ama ABARTISIZ, göz yormayan, sıcak, ilham verici; üst/alt çubuklar cam (BackdropFilter) olup arkadaki dokuyu zarifçe göstermeli; rehber çizgileri Procreate/Figma kalitesinde ince-zarif ve yaklaşınca hafifçe ışıldamalı.

### 6.2 Palet
| Ad | Hex | Kullanım |
|---|---|---|
| İndigo mürekkep | `#2A2460` | ana metin (koyu) |
| ink2 | `#38326E` | gövde metin |
| inkMuted | `#6E67A8` | ikincil metin |
| Alacakaranlık | `#4B4A8C` | zemin/yedek |
| Peri mavisi | `#7C86C9` | aksan |
| Lavanta | `#A99AD6` | aksan |
| Lila sis | `#D6D0F0` | yüzey |
| Tereyağı | `#FFE9A8` | ışık/vurgu açık |
| Güneş sarısı | `#F6CB62` | vurgu |
| Kehribar | `#E8AE3C` | vurgu koyu |
| Çam yeşili | `#3E6A5A` | doğa aksanı |
| Fildişi | `#FFF6E6` | rehber çizgisi |
Kurallar: vurgu rengi YALNIZCA sıcak sarı (ana düğme, etkin katman, ilerleme, ipucu). Metin her zaman koyu indigo (cam üstünde). Doygun/parlak tonlar kullanılmaz. Mavi baskın olmaz.
CTA düğmesi: dikey degrade `#FFF4C8 → #F9D470 → #EBB041`, metin `#33260A`.

### 6.3 Arka plan tablosu (`tuval.jpg`, 780×1688, 2×)
Özgün (hiçbir tablonun kopyası değil), Bob Ross esinli yağlıboya akşam gölü: lavanta/periwinkle gökyüzü, ufukta tereyağı sarısı ışıma, yatay uzamış bulutlar, peri mavisi karlı dağ sırtları + sis bandı, göl yansıması, iki yanda fırça-darbeli (dab) çam ağaçları, sarı-yeşil çimen/kıyı. Üretici: `design-handoff/tools/paint.py` (numpy+scipy+OpenCV; `python paint.py cikti.jpg` ≈ 8 sn). Notlar: OpenCV'de `xphoto.oilPainting` YOK → medyan+bilateral kullanıldı; renkler RGB hesaplanıp yazarken BGR'ye çevrilir (`out[..., ::-1]`). Bilinen eksikler (isteğe bağlı iyileştirme): dağlar biraz "sütunlu", çamlar simetrik; ama kullanıcı beğendi.
Tüm ekranlarda `object-fit: cover` tam ekran arka plan; Flutter'da `Image.asset` + `BoxFit.cover`.

### 6.4 Cam (glassmorphism)
- **Açık cam (çubuklar, kartlar):** dolgu `rgba(255,252,246,.58) → rgba(238,232,252,.46)` (dikey), kenar `1px rgba(255,255,255,.62)`, bulanıklık **14px**, doygunluk **%135**, üst iç parıltı `inset 0 1px rgba(255,255,255,.75)`, gölge `0 18px 36px -18px rgba(44,36,110,.55)`.
- **Koyu cam (sahne içi: katman seçici, etiket hapları):** `rgba(52,46,116,.50–.60)`, kenar `rgba(255,255,255,.34)`, blur 10–12px.
- Flutter: `BackdropFilter(ImageFilter.blur(sigmaX:14,sigmaY:14))` + `ClipRRect` + yarı saydam `DecoratedBox`.
- Köşe yarıçapları: kart 26, çubuk 28, alt çubuk 34, hap 999.

### 6.5 Rehber çizgi dili (kullanıcı şekil/içerik olarak çok beğendi)
- **Çift vuruş:** alt çizgi koyu indigo `rgba(38,30,96,.62)` 3.4px + üst çizgi fildişi `#FFF6E6` 1.3px; uçlar yuvarlak.
- Kesik çizgi `5 6`; köşe tutamaçları 6×6 dolu fildişi kare; düğüm halkaları; kontrol noktası = daire + tik.
- **Çizilme animasyonu:** `stroke-dashoffset` 1000→0, 1.1 sn yavaşlayarak (`pathLength=1000`). Kesik çizgiler/halkalar 0.7 sn solarak gelir.
- **Odak ışıltısı (sheen):** yalnız odaktaki çizgide, beyaz 70'lik ışık parçası 3.6 sn döngü.
- **Yakınlık ışıltısı (proximity glow):** parmak/kalem/imleç yaklaşınca 86 px yarıçaplı radyal maske içindeki çizgiler sarı parlar (`drop-shadow 3px #FFF0B4 + 10px #FFCD5A`). Flutter: pointer/stylus `hover`/`onPointerMove` ile konum → `ShaderMask`/`CustomPainter` ile aynı kopya çizgiler üstüne maskeli.
- `prefers-reduced-motion` desteği (animasyonlar kapanır).
- **Cam hap etiketler:** koyu cam, fildişi metin 11.5px, sol baştaki numara mono 10px `#FFD98A`.
- **Katman seçici:** Referans / Çizgi / Değer / Boş (aktif olan sarı degrade hap).
- **5 tonlu "Değer" filtresi:** gri → indigo→krem duotone (`tableValues` R .16 .36 .62 .86 1, G .13 .32 .58 .82 .96, B .34 .54 .72 .76 .88).
- Tipografi: **Inter** (arayüz) + **JetBrains Mono** (etiket/kod/sayaç).

### 6.6 Ekranlar
1. **Ana ekran (Ana.dc.html, 390×844):** üstte cam çubuk (Brushly logosu, "5 gün" seri çipi, avatar "C"); karşılama "MERHABA, CANSU / Bugün ne çizmek istersin?" (fildişi metin, gökyüzü üstünde, gölge ile); tablo künyesi "Akşam Gölü · Brushly Atölyesi"; "BUGÜNÜN DERSİ" cam kartı (küçük natürmort görseli, "Armut ve Fincan", çipler Orta / 7 adım / ~25 dk, "Derse başla" CTA); hızlı eylemler (Fotoğraf çek, Görsel yükle, Kütüphane); alt cam sekme çubuğu (Ana, Kütüphane, Geçmiş, Profil; aktif sekme sarı).
2. **Adım ekranı (Main.dc.html, 390×844, etkileşimli):** cam üst çubuk (geri, "Armut ve Fincan", "ORTA SEVİYE · KURŞUN KALEM", rehber aç/kapa göz ikonu); sahne (referans natürmort + rehber katmanı + katman seçici); talimat kartı (6 parçalı ilerleme çubuğu, adım türü etiketi, "ADIM n / 6", başlık, açıklama, **İpucu**, **Sık hata**); alt cam çubuk (✨ Yardım AI, Geri, İleri / son adımda "Çizimimi kontrol et"). Örnek 6 adım: ORAN (referans), KÜTLE (referans), YAPI (çizgi), KONTUR (çizgi), TON (değer), SON (referans, "Çizimimi kontrol et").
3. **Tasarım dili sayfası (Dil.dc.html, 1280×2640):** ilkeler, palet, 13 rehber ögesi kartı (grid_thirds, center_cross, box_handles, fit_ellipse, axis_line, horizon_line, contour_trace, spotlight, light_arrow, shade_hatch, check_nodes, measure_bracket, proximity_glow), adım türü→rehber tablosu, cam/çizgi spesifikasyonları.
Not: `Dil.dc.html` içindeki "Cam yüzey" kutusu ve "Çizgi, ışıltı" kutusu yeni cam değerleriyle güncellendi.

### 6.7 Dosyalar (design-handoff paketi)
- `design/Ana.dc.html`, `Main.dc.html`, `Dil.dc.html`, `canvas.json` — Claude'un "Design" Artifact türünün `.dc.html` formatı (özel çalışma zamanı `support.js` gerekir; **düz tarayıcıda açılmaz**). Yeni hesapta o tür varsa içe aktarılabilir; yoksa yalnızca ÖNİZLEME PNG'lerine ve yazılı spesifikasyona bak, tasarımı yeniden kurmak için kullan.
- `design/tuval.jpg` — arka plan tablosu.
- `design/tokens.json` — jeton dosyası (renk, cam, çizgi, yarıçap, yazı tipi). Flutter tema kodu BUNDAN üretilecek.
- `design/previews/*.jpg` — ekran önizlemeleri (JPG: ana, adim1_oran, adim2_kutle, adim4_kontur, adim5_ton, tasarim_dili).
- `tools/paint.py` — tablo üreticisi. `tools/rdc.js` + `blank.html` — `.dc.html` dosyalarını Playwright ile statik PNG'ye çeviren yerel önizleyici.
- Eski Claude hesabındaki yayınlı tasarım sayfası ÖZELDİR; yeni hesaptan açılmaz. (Bağlantı: claude.ai/artifact/Eguv67RhwfhD6Q5kXyo5A6 — yalnız eski hesap sahibi görür.)

### 6.8 Flutter'a çeviri notları (Phase 2)
- `design\tokens.json` → `lib/core/theme/tokens.dart` + `ThemeData` (renkler, radius, tipografi).
- `GlassPanel` widget'ı (BackdropFilter + degrade + kenar).
- `GuidePainter` (`CustomPainter`): `OverlayPack` JSON'unu (0..1 koordinat) ekran boyutuna ölçekleyip çift vuruşla çizer; çizilme animasyonu `PathMetric.extractPath`; yakınlık ışıltısı pointer konumuna bağlı.
- `PaintBackground` (tam ekran `tuval.jpg`).

---

## 7. SIRADAKİ ADIMLAR (öneri sırası)
1. Bölüm 4.6'daki ❓ teyitler.
2. 5b'yi gerçek plan/analizle dene (`overlay_preview --plan --analysis --image`).
3. Adım 5c karnesini çalıştır (`python -m evals.score_plans`) → sonuca göre plan_v3 gerekir mi karar ver → Adım 6 (golden set, enjeksiyon testleri, vb.) → Phase 0.5 biter, yeni STATE.
4. Phase 1: Flutter iskeleti (önce kurulum kontrolü: Flutter sürümü resmi dokümandan doğrulanır), sonra Phase 2: tokens + GlassPanel + GuidePainter.

---

## 8. YENİ CLAUDE'A İLK MESAJ (kopyala-yapıştır)

```
Merhaba Claude. BRUSHLY adlı mobil uygulamayı (AI çizim öğretmeni) başka bir hesaptan birlikte geliştiriyoruz.
Ekteki STATE.md dosyasını BAŞTAN SONA oku; çalışma kuralları (Bölüm 0), mimari (2), lab durumu (4), tasarım sistemi (6) bağlayıcı.
Ekte ayrıca design-handoff.zip var (tasarım dosyaları, tokens.json, ekran önizlemeleri, tablo üretici).
Ben Cansu, Türkçe konuşuyorum, YENİ BAŞLAYANIM: sade, tane tane, tek komutlarla anlat. Kodu sen yazıyorsun, ben VS Code'a kopyalıyorum.
Lütfen önce: (1) STATE.md'yi kendi cümlelerinle 10 maddede özetle, (2) Bölüm 4.6'daki teyit edilmemiş işleri bana tek tek sor, (3) sonra Adım 5b'yi gerçek verimle denemek için ilerle.
Mimariyi bana söylemeden değiştirme. API anahtarlarını asla isteme.
```

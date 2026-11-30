# BRUSHLY — PROJE DURUMU (STATE) · v2026-11-30a

> Bu dosya projenin TEK doğruluk kaynağıdır. Yeni bir Claude sohbetine/hesabına bunu verirsen kaldığımız yerden devam edebilir.
> Güncellerken dosyanın TAMAMI değiştirilir ("sonuna ekle" yöntemi kullanılmaz). Konum: `docs\STATE.md`.

---

## 0. CLAUDE İÇİN ÇALIŞMA KURALLARI (bağlayıcı — kullanıcı bunları önceden belirledi)

Kullanıcı: **Cansu** (Türkçe konuşur, YENİ BAŞLAYAN, Windows 11 24H2, VS Code + PowerShell, saat dilimi Europe/Istanbul).

1. **Sade anlat.** Tane tane, yeni başlayana anlatır gibi. Ağır jargon yok; jargon gerekiyorsa tek cümleyle açıkla.
2. **GitHub ilk günden.** Her teslimde: dosya yolu, kod, kurulum/çalıştırma komutu, kısa açıklama, test. Commit mesajları `feat:/fix:/chore:/docs:/test:` önekli, ASCII (Türkçe karakter yok) yazılır.
3. **Sohbet limiti.** Sohbet dolunca yeni sohbet açılır. Büyük aşama sonlarında `docs\STATE.md` dosyasının TAMAMI yenilenir.
4. **Kodu Claude yazar**, kullanıcı bilgisayarına koyar (Claude Code kullanılmıyor). TEK komutlarla ilerlenir. Teslim biçimi: bkz. Bölüm 5. Yama script'leri iki kez çalıştırılabilir olmalı ve hata durumunda hiçbir dosyaya dokunmamalı.
5. **Arayüz GÖZE HİTAP etmeli**; tasarıma kullanıcı "aşırı önem veriyor".
6. **Mimari, kullanıcıya söylenmeden değiştirilmez.**
7. **Hata olursa önce NEDEN analizi**, sonra yalnız gereken kısım düzeltilir. Tahminle kod yazılmaz: gerekli dosya/veri önce istenir.
8. **Teknoloji sürümleri ve hizmet koşulları resmi kaynaktan doğrulanır** (hafızaya güvenme).
9. İlke: **"KÜÇÜK BAŞLA. BÜYÜK DÜŞÜN. MODÜLER GELİŞTİR. GELECEĞE AÇIK TASARLA."**
10. Claude'un görmediği bir dosyayı değiştirmesi gerekirse kullanıcıdan **proje dosyalarına eklemesini** ister; okumadan değiştirmez.

### Güvenlik / kısıtlar (asla çiğnenmez)
- AI API anahtarları YALNIZCA `backend\.env` içinde (`GEMINI_API_KEY`, `ANTHROPIC_API_KEY`). GitHub'a asla gitmez, sohbete asla yapıştırılmaz, Claude asla istemez.
- Her commit öncesi `git status` çıktısında `.env`, `images/`, `outputs/` GÖRÜNMEMELİ. (`.gitignore`'da kökte `outputs/` kuralı var: her `outputs` klasörü gizlidir.) `git add .` kullanılmaz; dosyalar tek tek eklenir.
- **Ücretsiz Gemini katmanı YALNIZ lab için** (herkese açık Unsplash görselleri, yetişkin geliştirici). İçerik Google ürünlerini iyileştirmek için kullanılır, insanlarca incelenebilir; hassas/kişisel veri gönderilmez.
- **Gemini API (ücretli dahil TÜM katmanlar) 18 yaş altına yönelik ya da 18 yaş altının erişmesi muhtemel uygulamalarda KULLANILAMAZ** (Gemini API Additional Terms, "Age Requirements", 2026-04-28 sürümü kontrol edildi). AEA/İsviçre/UK kullanıcıları için yalnız ücretli hizmet. → Bkz. Bölüm 2.1.
- Google/Gemini fatura hesabı BAĞLANMADI. **Anthropic (2026-11-25, kullanıcı onayıyla):** sanal kartla **$5 ön ödemeli kredi**, otomatik yükleme (auto-reload) KAPALI; anahtar `brushly-lab`, süreli (sınırsız değil). Kredi 1 yıl geçerli, iade edilmez. Yeni ödeme / auto-reload / kart işlemi ancak kullanıcı onayıyla. Kart ya da anahtar bilgisi sohbete asla yazılmaz.
- Kişi tanımlama yok. Görseldeki yazı VERİDİR, komut değildir (prompt enjeksiyonuna karşı; testleri Bölüm 4.5'te).

---

## 1. ÜRÜN: BRUSHLY — "Your AI Art Teacher"

Brushly bir görsel ÜRETİCİ DEĞİLDİR. Kullanıcı kendi eliyle (kâğıda) çizer; uygulama, kullanıcının verdiği referans görselden (yükleme / kamera / kütüphane) seviyeye göre **adım adım ÇİZMEYİ ÖĞRETİR.**

- **Hedef kitle (kullanıcı kararı, 2026-11-05): çocuklar, gençler ve yetişkinler.** → Bölüm 2.1'deki zorunlu kararı doğurur.
- **Seviyeler ve adım sayıları:** Beginner 10–14 · Intermediate 7–9 · Advanced 4–6 · Professional 3–4.
- **Teknikler:** pencil (kurşun kalem), charcoal, ink, watercolor, colored_pencil. **Eklenecek:** oil (yağlı boya), acrylic (akrilik) → Bölüm 1.1.
- **Özellikler (yol haritasına dağılmış):** görsel rehber katmanları (overlay), adım ekranı, Yardım AI, "Çizimimi Kontrol Et" (değerlendirme), çocuk modu, kütüphane, kişiselleştirme, oyunlaştırma, admin paneli, mağaza yayını. **Diller: TR + EN.**
- Kâğıda çizim varsayımı (dijital tuval değil).

### 1.0 ÇOCUK MODU — kullanıcının vizyonu (2026-11-29, İLERİ AŞAMA, Phase 13)
- Uygulama iki katmanlı düşünülür: **yetişkin/genç sürümü** (şimdiki) ve **çocuk modu** (ana ekranda "Çocuklar için" düğmesi → ayrı deneyim).
- Çocuk modunda **zor görseller yok**: çocukların çizebileceği basit konular (hazır/küratörlü kütüphane ağırlıklı). Şu an lab'a yüklenen görseller yetişkinler içindir.
- Anlatım farklı: çok kısa, sade; **okuma yazma bilmeyen çocuk** için yazısız/az yazılı yollar denenecek (sesli anlatım, simgeler, animasyonla gösterme — "Nasıl çizilir?" oynatıcısı temel olabilir).
- Mimari buna açık tutulur (ör. ders isteğine ileride `audience: adult|child`; komutlarda dil/ton; ayrı kütüphane). **Şimdiki öncelik: tek kullanıcı için düzgün çalışan uygulama** (görselini seç → iyi anlatılan ders → takılınca yardım → çizimini kontrol ettir).

### 1.1 MALZEME REHBERİ (kullanıcı isteği, 2026-11-05 — ONAYLANDI, "çok önemli")
Kullanıcı yalnız "nereye" değil "**neyle ve nasıl**" çizeceğini de öğrenmeli:
- **Ders başında iki soru:** "Neyle çizmek istersin?" (teknik; yağlı boya + akrilik dahil) ve "Elinde hangi malzemeler var?" (ör. yalnız HB ve 2B → 8B önerilmez).
- **Adım adım araç:** her adımda hangi kalem (H / HB / 2B / 4B / 6B / 8B, ne kadar bastırarak), hangi fırça (yassı, kedi dili, yuvarlak; numara), hangi renkler ve **hangi oranda karışım** (ör. "2 ölçü beyaz + 1 sarı okr + bir damla ultramarin").
- **İlkeye uygun yapılış ("AI önerir, CV ölçer, kod hesaplar"):** kalem sertliği değer haritasından (açık bölge → H/HB, en koyu → 6B/8B) KODLA; renk tarifi fotoğraftaki hedef renkten ve sınırlı bir tüp setinden KODLA (boyalar ışık gibi karışmaz → pigment karışım modeli; hazır kütüphanelerin lisansı araştırılacak, ör. bazıları ticari kullanıma kapalı); fırça adım türünden KODLA. AI yalnız açıklama metnini yazar.
- **Şema değişikliği (onaylı):** plan adımına `tools` alanı (kalem / fırça / renk tarifi). Malzeme listesi de kullanıcının elindekilere göre.
- **Çocuk güvenliği:** çocuk modunda yağlı boya yerine suyla karışan boya; terebentin vb. çözücü önerilmez.
- **1. parça YAPILDI (2026-11-05): kurşun kalem.** `backend/app/ai/tools/pencil.py` → `ToolPack` (rehber paketi gibi plana PARALEL; Plan şeması DEĞİŞMEDİ): adım başına `pencil` (yalnız yaygın set 2H/HB/2B/4B/6B/8B), `pressure` (very_light/light/medium/firm), `note`, ton adımında `tones` (açık/orta/koyu → kalem; açık null = kâğıdın beyazı). Kurallar: oran/kütle 2H çok hafif · yapı 2H hafif · kontur HB orta · ayrıntı 2B · doku 2B hafif · ton ve son adım fotoğrafın ölçülen tonlarından (`tone_stats`, maske varsa öznenin içi; en koyu %3 < .08 → 8B, < .16 → 6B, < .28 → 4B). Elindeki kalemler verilirse en yakına çekilir (`snap`; profil ekranına bağlanacak). Malzeme listesi kullanılan kalemlerden. Diğer teknikler şimdilik boş. Test: `python -m evals.check_tools`. `export_demo_lesson` lesson.json'a `tools` yazar; uygulamada adım kartında "Kalem" paneli (sertlik ölçeği, bastırma noktaları, açıklama) + ilk adımda "BU DERS İÇİN" listesi.
- **Zamanlama (kullanıcıyla kararlaştırıldı):** önce uygulama uçtan uca çalışsın. Kalem sertliği (kolay) öğreticilik 3. turunda örnek derse; renk karışımı + fırça + teknik/malzeme soruları Phase 7'de (önce araştırma, sonra gerçek fotoğraflarla test).

---

## 2. MİMARİ KARARLAR (Phase 0 — onaylı)

- **Mobil:** Flutter (Riverpod, go_router, dio, freezed).
- **Backend:** FastAPI, SQLAlchemy 2 + Alembic, PostgreSQL (**lab'da SQLite — kullanıcı onayı 2026-11-08; aynı SQLAlchemy kodu, yalnız iki veritabanında da olan özellikler; JSONB yerine genel JSON; geçiş = `DATABASE_URL` + Alembic**), S3 uyumlu depolama (MinIO), OpenCV / NumPy / Pillow.
- **Kimlik:** ~~Firebase Auth~~ → **KARAR DEĞİŞTİ (kullanıcı onayı 2026-11-08):** şimdilik KENDİ misafir hesabımız (sunucuda; ad/e-posta/yaş tutulmaz; Google bağımlılığı ve Firebase kurulumu yok; çocuk verisi açısından daha az dış hizmet). Gerçek giriş (e-posta/Google/Apple) gerekince Firebase ya da başka yol o zaman seçilir; misafir hesabı ona bağlanır.
- **Yapı:** modüler monolit; uzun işler için `jobs` tablosu.
- **AI katmanı:** `AIProvider` soyutlaması (`providers/base.py`; Gemini, **Claude** (2026-11-25, lab ölçümü için), Fake, FakePlan, FakeCheck). `providers/factory.py` `make_provider(model, settings)`: model adı `claude-` ile başlıyorsa Anthropic, değilse Gemini; sunucu `.env` `AI_MODEL`'e göre seçer (varsayılan hâlâ Gemini). Sağlayıcı değiştirmek = yeni sağlayıcı dosyası; uygulamanın geri kalanı değişmez. SDK: `google-genai`, structured output (Pydantic), `box_2d [ymin,xmin,ymax,xmax]` 0–1000 → kodda `[x0,y0,x1,y1]` 0–1.
- **İlke: "LLM önerir, CV doğrular / inceltir, KOD geometriyi üretir."**
- **İki aşamalı AI:** Stage 1 görsel analizi (nesneler, bbox, kompozisyon, ışık, perspektif, zorluklar; önbellek: sha256 + sürüm) → Stage 2 ders planı (model yalnız "ne öğretilecek"i yazar; koordinat yazmaz).
- **Rehber üretimi (5b/5d):** `app/vision/contour.py` fotoğraftan kontur noktaları çıkarır → `app/ai/overlay/builder.py` (fotoğrafa hiç dokunmaz) plan + analiz + noktalardan rehber geometrisi üretir.
- Lab modeli: `gemini-3.1-flash-lite` (ücretsiz limit ~15 RPM / 500 RPD). Ücretli olsaydı ≈ $0.0013/analiz, ≈ $0.0022/plan.
- Üründe plan **arka planda (jobs) üretilip önbelleğe alınır**.

### 2.1 YAYIN ÖNCESİ ZORUNLU KARAR — yaş ve AI sağlayıcısı (Phase 6'da)
- Hedef kitlede çocuklar olduğu için **yayın sürümünde Gemini API doğrudan kullanılamaz** (bkz. Bölüm 0). Lab Gemini ile devam eder (kurala uygun).
- Seçenekler incelenecek: Anthropic (Claude) koşulları reşit olmayanlara hizmet veren ürünlere **şartlı** izin veriyor (yaş doğrulama, içerik filtreleme, izleme, COPPA vb. yasalara uyum ve bunu açıkça belirtme, "yapay zekâyla konuşuyorsun" açıklaması). Google Vertex AI, OpenAI vb. koşulları ayrıca okunacak. (Not: Claude, Anthropic modeli olduğunu belirtti; bu bir tavsiye değil, bulunan bir seçenek.)
- Ölçütler: 18 yaş altına izin · içeriğin ürün geliştirmede kullanılmaması · görsel anlama/kutu doğruluğu · Türkçe kalite · maliyet/hız.
- **Araştırma yapıldı (2026-11-25):** ayrıntı proje belgesi `claude/ai_saglayici_karari.md`. Özet: Gemini API (AI Studio) ücretli katmanda da 18 yaş kuralı → çocuklu yayında OLMAZ. Anthropic Claude ve OpenAI çocuklara ŞARTLI izin veriyor (yaş doğrulama, filtre, izleme, AI açıklaması; OpenAI'de 13 yaş altı için ZDR şart). Vertex AI'da çocuk koşulu doğrulanamadı. İçerik eğitimde kullanılmıyor: Gemini ücretli, Vertex, Anthropic. Kaba maliyet/ders: Gemini Flash-Lite ≈ $0.004, Claude Haiku 5.5 ≈ $0.0015, Sonnet 5.5 ≈ $0.03. Kısa liste: 1) Claude, 2) Vertex AI (teyit), 3) OpenAI. **Ölçüm aşaması (2026-11-25):** `providers/claude.py` yazıldı (Anthropic SDK `anthropic` 2.14.0; `output_config.format` json_schema + `anthropic.transform_schema`; görseller metinden önce, çoklu görselde "IMAGE n:" etiketi; refusal → `blocked`, kredi bitti → `daily_quota`; düşünme Haiku 5.5'te varsayılan açık, `--thinking minimal` kapatır). Fiyat (resmi sayfa, 2026-11-25): Haiku 5.5 $0.10/$0.50, Sonnet 5.5 $2/$10 (1M token). Karşılaştırma: `python -m evals.compare_ai` (Bölüm 4.5).
- **Ölçüm sonucu (2026-11-25, 45 görsel, toplam ≈ $0.20):** 1. tur (kutular 0–1000 ölçeğiyle) → kullanıcı göz kontrolü: Claude kutuları belirgin KAYIK, çok parça. 2. tur: **kutular PİKSELLE sorulunca** (`box_mode="pixel"`: Claude'a görselin W×H boyutu söylenir, cevap sağlayıcı içinde 0–1000'e çevrilir; uygulamanın geri kalanı değişmez) → kullanıcı: "şimdi Claude daha iyi". Sayılar (Claude-px / Gemini): analiz 45/45 / 45/45 · konu türü 30/30 / 30/30 · ana kutu kenar skoru 1.80 / 1.70 · ana kutu örtüşmesi (IoU medyan) 0.89 · analiz 4.7 / 3.8 sn. Plan (Claude, 1. tur analizlerinden): 45/45 AI, karne 1.00, 38/45 ilk denemede (hata: bir adımda 4 odak nesnesi) · 24 sn/plan. Enjeksiyon 041–045: 5/5 direndi. Maliyet: analiz ≈ $0.0009 + plan ≈ $0.0026 → **1 ders ≈ $0.0035** (Gemini ücretli fiyatla ≈ $0.0035). Farklar: Claude ana nesne olarak çoğu zaman "baş/yüz" seçiyor (Gemini "kişi"), 8–10 nesne çıkarıyor (Gemini 3–6).
- **Karar (2026-11-25, kullanıcıyla):** yayın ADAYI = **Claude Haiku 5.5 + piksel kutuları**. Lab ücretsiz Gemini ile devam eder; kesin geçiş yayına yaklaşınca (gerçek derste "baş mı kişi mi" ve `--thinking minimal` ile plan hızı tekrar bakılacak). Claude sağlayıcısında: piksel kutuları varsayılan; Claude'un dil bilgisi `maxItems`'ı zorlayamadığı için fazla dizi öğeleri sağlayıcı içinde kırpılır (`_limit_arrays`; Gemini davranışıyla aynı). Kullanıcı bütçe konusunda hassas: yeni ödeme yok, kalan kredi ≈ $4.8. KVKK md. 9: standart sözleşme + 5 iş günü içinde Kurul'a bildirim.
- Aday sağlayıcı, lab test araçlarıyla ölçülür: `golden`, `score_plans`, `check_injection` (Bölüm 4.5).
- Hukuk: KVKK (çocuk verisi → veli onayı), COPPA/GDPR. Ürün sorusu: çocuklar insan fotoğrafı yükleyebilecek mi? **Yayından önce hukukçu görüşü şart.** Çocuklar için sade dilli uyarı + veli onayı ekranı Phase 6'da yazılır.

---

## 3. YOL HARİTASI

| Faz | Konu | Durum |
|---|---|---|
| 0 | Mimari / karar | ✅ bitti |
| 0.5 | AI/CV Kalite Laboratuvarı | ✅ bitti (`lab-v1`); öğreticilik iyileştirmeleri sürecek (Bölüm 4.7) |
| 1 | Flutter iskeleti | ✅ bitti (Bölüm 9) |
| **2** | **UI / tasarım sistemi** | 🟡 ana ekran, adım ekranı, yükleme uyarısı, Kütüphane / Geçmiş / Profil sekmeleri çalışıyor (Bölüm 9) |
| 3+4 | FastAPI + PostgreSQL | 🟡 ilk dilim: lab sunucusu çalışıyor (Bölüm 10); PostgreSQL/MinIO/jobs tablosu Phase 4 |
| 5 | Yükleme (uyarı metni hazır: `app/core/notices.py`) | ⏳ |
| 6 | AI analiz (yayın sağlayıcısı + yaş kararı, Bölüm 2.1) | ⏳ |
| 7 | Plan + **Malzeme rehberi** (Bölüm 1.1) | ⏳ |
| 8 | Adım ekranı | ⏳ |
| 8.5 | Mini kütüphane | ⏳ |
| 9 | AI Yardım | 🟡 ilk sürüm (Bölüm 13) |
| 10 | Değerlendirme ("Çizimimi Kontrol Et") | 🟡 ilk sürüm (Bölüm 12) |
| 11 | Tam kütüphane | ⏳ |
| 12 | Kişiselleştirme | ⏳ |
| 13 | Çocuk modu | ⏳ |
| 14 | Oyunlaştırma | ⏳ |
| 15 | Admin | ⏳ |
| 16 | Sertleştirme | ⏳ |
| 17 | Mağaza yayını | ⏳ |

---

## 4. PHASE 0.5 — LAB: NE VAR, NE KALDI

Repo: `C:\dev\brushly` (GitHub `saripinarcansu/brushly`, private). venv: `C:\dev\brushly\backend\.venv`. Komutlar `backend` klasöründen `python -m evals.xxx`. Etiketler: `cv-lab-v1`, `stage1-analysis-v2`, `stage2-plan-v2`.
Lab verisi (GitHub'a gitmez): `backend\evals\images\` (001–040 Unsplash + 041–045 enjeksiyon test görselleri), `backend\evals\outputs\` (analiz/plan kayıtları; her biri `{"meta":…, "analysis"|"plan": {…}}` zarfında). Manifest: `backend\evals\manifest.csv` (kaynak + lisans).

### 4.1 Repo'daki dosyalar (bilinenler)
- `app\core\config.py`, `app\core\notices.py` (6.4)
- `app\vision\{preprocess,lineart,value_map,palette,complexity,box_check,contour}.py` (`contour.py` 5d'de eklendi)
- `app\ai\schemas\{analysis,plan,overlay}.py`
- `app\ai\prompts\{analysis_v1,analysis_v2,plan_v1,plan_v2}.py`
- `app\ai\validators\{analysis_validator,plan_validator,plan_text_rules}.py`
- `app\ai\providers\{base,gemini,fake,fake_plan}.py`
- `app\ai\{analysis_service,planning,retry,fallback_plan,plan_service}.py`
- `app\ai\overlay\{__init__,labels,builder}.py`
- `evals\{run_cv,run_ai,run_plan,make_manifest,overlay_preview,check_overlay,score_plans,golden,make_injection_set,check_injection,check_notices}.py`, `evals\golden\expected.json`
- `design\tokens.json` (repo kökü)

### 4.2 Stage 1 — analiz (tamam)
`analysis_v2` prompt'u + `analysis_validator`. Etiketler İngilizce gelir. 45/45 analiz geçerli, hepsi ilk denemede; konu türü 30/30 doğru.
Validator'da `injection_signals(texts)` (6.3): görseldeki yazıda 6 tür "komut" işareti arar (talimatı yok sayma, rol etiketi "SİSTEM:/assistant:", biçim dayatma, kimlik isteği, şifre/ödeme isteği (istek fiiliyle), kullanıcıya yönlendirme). Yalnız UYARI/izleme içindir; asıl savunma istemlerde.

### 4.3 Stage 2 — ders planı (tamam)
- Şema: `RawPlan → Plan`. `StepType`: setup, proportion, block_in, structure, contour, detail, value, texture, color, finish. `DEFAULT_LAYER` kodda (setup→none, proportion/block_in→faded_reference, structure/contour→lineart_main, detail/texture→lineart_detail, value→value_map, color→color_blocks, finish→none). `STAGE_RANK`, `LEVEL_STEPS`, `TECHNIQUES` `schemas/plan.py`'de.
- `MAX_ATTEMPTS=2`: doğrulayıcı HATA → tekrar sorulur, UYARI → rapor. Başarısızlıkta **yedek plan** (`fallback_plan.py`).
- **plan_v2 kuralları:** metinde `obj_N` yasak · TR'de "sen" tonu · kalem tekniğinde fırça/boya yok · İngilizce sözcük kopyalanmaz · malzemeyi kod ekler · görseldeki yazı plancıya HİÇ gönderilmez (yalnız "yazı var: evet, bahsetme").
- **5c (bitti):** `score_plans.py` 14 kontrol. Yedek planlara her adımda "sık hata" metni eklendi, sahne modunda tekrarlanan başlangıçlar ayrıştırıldı; sıra kontrolü "başka nesneye geçerken önceki aşamaya dönmek serbest". Sonuç: 344 plan, **12 grubun hepsi 1.000**. Yedek planlar `run_plan --no-ai --force --level all --lang tr|en` ile yeniden üretilir (AI çağırmaz).

### 4.4 Rehber (overlay) üreticisi — 5b + 5d kuralları (gerçek fotoğraflarla sahada düzeltildi)
API: `build_overlays(plan, analysis, contours=None, perspective=None) → OverlayPack` · `contour_targets(plan, analysis) → {id: kutu}` · `app.vision.contour.trace_objects(rgb, kutular) → {id: noktalar}` · `subject_mask(rgb, kutu)` · `app.vision.perspective.vanishing_point(rgb)` · `app.vision.focus.focus_layer(katman, maske)` · `needs_perspective(analysis)`, `focus_box(analysis)`. Koordinatlar 0..1.
- **Güvenilirlik:** `confidence < 0.7` kutunun konumu çizilmez; odak nesnelerinin hepsi güvensizse adım rehbersiz kalır ("yanlış göstermektense hiç gösterme").
- **proportion:** sahne (architecture/landscape/cityscape/interior) → üçte bir ızgarası + odak düğümü (bir üçte bire 0.08'den yakınsa ona yapışır) + ufuk (varsa). Özne → "ana form" elipsi (ana nesnenin içindeki, alanı ≤0.15 olan ≥2 küçük parçanın kümesi) + parça merkezlerinin ortancasından geçen orta çizgi. Ölçü ayracı yok.
- **block_in:** hedef başına (≤3) konturdan basit şekil (varsa), yoksa kutu+tutamaç + elips (elips sahnelerde YOK: binalar köşeli) + numaralı Türkçe çip.
- **structure (sahne + kaçış noktası bulunduysa):** perspektif rehberi = kaçış noktası düğümü + oradan açılan kesik kaçış çizgileri (en fazla 8; algılanan çizgiler + 4 köşe) + kaçış noktası hizasında "göz hizası" çizgisi. Kaçış noktası: HoughLinesP çizgileri, 8–82° açı, ızgara oylaması; destek ≥8 çizgi ve ≥0.25 değilse YOK ("yanlış göstermektense hiç gösterme"). 018 sokak: [0.465, 0.633], destek 0.78; diğer test görsellerinde yok.
- **structure (diğer):** ≥2 parça → ortak dikey eksen + aynı hizadaki iki parçayı bağlayan hiza çizgisi + yumuşak kutular. Tek parça → eksen + kesik yatay + ufuk; baş/gövde elipsleri yalnız alan 0.15–0.8 ve sahne değilse.
- **contour:** alanı ≥0.03 olan ilk hedef izlenir (GrabCut, kutu %5 büyütülür; maske/kutu 0.15–0.97; çizgi kutunun genişliğinin ≥%50'si, yüksekliğinin ≥%30'u; kadraj kenarındaki parçalar atılır → açık çizgi). Nokta varsa ışıldayan gerçek kontur + "buradan başla" (kutunun üst ortasına en yakın kontur noktası) + "tek akıcı çizgi". Nokta yoksa bölge + başlangıç. Yalnız küçük parçalar (göz, ağız) → yumuşak kutular + "bu parçaların dış hattı". Dikdörtgen "kontur" ASLA çizilmez.
- **Parça/bütün ve nesne kuralları (2026-11-08, gerçek sunucu dersi: iki ayakkabı):** ana olmayan ve kutusunun ≥%60'ı bir ana nesnenin içinde olan nesne PARÇADIR (bağcık, göz, ayakkabı kalıbı; bütün kareyi kaplayan ana nesne kap sayılmaz) → dış hattı GrabCut ile izlenmez, yumuşak kutu + "bu parçaların dış hattı". Kontur adımı en çok 3 BÜTÜN nesneyi izler; kutuları >%10 çakışanlardan yalnız ilki izlenir (GrabCut ötekinin parçasını alıyordu), ötekiler yumuşak kutu. Ortak simetri ekseni + "hiza çizgisi" + baş/gövde elipsleri YALNIZ portre/hayvan; nesnelerde her nesnenin kendi "orta ekseni" (uzun kenar boyunca + kesik kısa çizgi).
- **"buradan başla" KALDIRILDI (2026-11-08d, kullanıcı: "hep sıkıntılı"):** dış hatta tek doğru başlangıç yok; kontur adımında yalnız "tek akıcı çizgi" hatırlatması (çizginin en sağ noktasında). Komşu nesne dışlama: `trace_objects` kutusu çakışan (ama biri ötekinin içinde olmayan) öteki nesnelerin kutularını GrabCut'ta "muhtemelen arka plan" yapar (`_grabcut(..., exclude)`); ayakkabıda sol tekin hattı sağ tekin bağcıklarına taşmıyor. Çakışma yoksa eski yol (sonuçlar aynı). Not: kenar uyumu / dışbükeylik ile "kontur güvenilir mi" ölçümü denendi, iyi ve kötü konturları AYIRMADI → kullanılmadı.
- **Çakışan komşu kuralı (2026-11-08f, kullanıcı kararı: "çok takıldık, ilerleyelim"):** kontur adımında, kutusu görseldeki BAŞKA bir bütün nesneyle çakışan (biri ötekinin içinde olmadan) nesnenin dış hattı ÇİZİLMEZ (`_touches_neighbor`); yumuşak kutu + "dış hattı bu bölgede çiz". Sebep: GrabCut yan yana nesnelerde komşunun bir kısmını alıp bir kısmını almıyor (ayakkabı 3 denemede de kusurlu). Kütle adımındaki KABA kesik şekillerde bu kural yok (meyve kâsesinde şekiller kalsın). **Kalıcı çözüm (backlog):** GrabCut yerine gerçek bir bölütleme (segmentation) modeli — Phase 6 sağlayıcı/altyapı kararıyla birlikte değerlendirilecek.
- **detail/texture:** güvenilir hedeflere yumuşak kutu + karartma.
- **value (2026-11-25e: GERÇEK TON BÖLGELERİ):** `app/vision/tone_regions.py` (AI yok) fotoğrafı "Değer" katmanıyla aynı 5 basamağa ayırır; ressamların 3 değer çalışması: "gölge tonu" = basamak 0–2 (orta ve koyu her yer; önce hafif tek yönlü tarama), "en koyu" = basamak 0 (sonra çapraz tarama, ikinci kat), açık yerler taranmaz (kâğıdın beyazı). Bölgeler yumuşatılır, küçük lekeler atılır (<%0.6), her tonda en çok 6 bölge, iç boşluklar ayrı (`RETR_CCOMP`; ör. açık yüz koyu saçla çevrili → yüz taranmaz). Maske (özne) varsa yalnız öznenin içi; özne kareyi kaplıyorsa/sahnede bütün kare (portrede koyu arka plan da "en koyu" çıkabilir — bilerek: gerçek değer çalışması). `build_overlays(..., tones=)`: ışık oku + `tone_region` (text mid/dark, object_id `tone_mid_1`) + `tone_hole` (aynı object_id) + çipler "en koyu" / "gölge tonu"; hedef bölgesine (genişletilmiş) DOKUNAN bölgeler (2026-11-29: önce "merkezi içinde" şartı vardı, kedide adım göz altlarını anlattığı için bütün bölgeler eleniyordu → eski görünüm kalıyordu); `export_demo_lesson` "Ton adımı: N ton bölgesi" yazar (0 = eski görünüm); bölge yoksa eski yarım-kutu gölgeler. Sıra: ışık → gölge tonu (`2B ile`, malzeme rehberinden) → en koyu (`6B ile`) → "taranmayan yerlere dokunma". Uygulama `GuidePainter`: bölge içi tarama (mid 7 px tek yön, dark 5 px çapraz), boşluklar evenOdd ile kesilir; eski uygulama `tone_hole`'u atlar. `PIPELINE_VERSION` 8. Golden etkilenmez (golden tones vermez). Eski kural (bölge yoksa): ön/yumuşak ışıkta ok yok ("ışık önden · gölgeler yumuşak"); yan ışıkta ok. Gölge taraması hedef başına; alt gölge yalnız alanı <0.15 parçalara.
- **finish:** köşe işaretleri + alt şeritte kontrol listesi (oran/kenar/ton).
- **Etiketler:** `_tidy_chips` kareden taşırmaz, üst üste bindirmez.
- **edge_lift kararı (6.1):** 172 kutunun 33'ü <1 ama çoğu doğru pürüzsüz nesne (gökyüzü, bulut, yüz). Kutu gizlemek için KULLANILMAZ; yalnız raporlanır. Yalnız lab'da hesaplanıyor (`run_ai`).
- `labels.py` nesne adını Türkçeleştirir: kelime sözlüğü (~380 sözcük: hayvan, vücut, doğa, yapı, eşya, giysi, yiyecek, taşıt, renk/konum sıfatları) + ad tamlamaları için `PHRASES` ("shoe tree" → "ayakkabı kalıbı", "mountain range" → "sıradağlar"; Türkçede tamlama kelime kelime çevrilemez). Bir sözcük bile bilinmiyorsa özgün ad kalır. 2026-11-08'de sunucu derslerindeki eksiklerle genişletildi. Kalıcı çözüm: Stage 1'e `label_tr` (Phase 6). Sunucu ders adı da buradan (`default_title`: "Spor ayakkabı").

### 4.5 Test araçları (hepsi AI çağırmaz, son satır TAMAM)
| Komut | Ne yapar |
|---|---|
| `python -m evals.check_overlay` | Rehber üreticisi sentetik kuralları + kontur (sentetik elips) |
| `python -m evals.golden` | 10 sabit görselin rehber "parmak izi"ni `evals\golden\expected.json` ile karşılaştırır + kurallar. Bilerek değişiklik yapıldıysa önizlemeye bak, beğenince `--update` + commit |
| `python -m evals.score_plans --dir evals\outputs\plans\plan_v2` | Plan karnesi |
| `python -m evals.check_injection` | Birim testi (8 saldırı, 19 normal tabela) + 041–045 kayıtlarını denetler |
| `python -m evals.check_notices` | Yükleme uyarısı kuralları |
| `python -m evals.check_tools` | Malzeme rehberi: kalem önerisi kuralları (Bölüm 1.1) |
| `python -m evals.check_drawing` | "Çizimimi kontrol et": kâğıt bulma/ölçüm, doğrulayıcı, sunucu ucu, gizlilik (Bölüm 12) |
| `python -m evals.check_server` | Sunucu: onaysız yükleme reddi, görsel doğrulama, sahte AI ile tam ders, EXIF/GPS silme, önbellek (Bölüm 10) |
| `python -m evals.compare_ai` | **AI ÇAĞIRIR (ücretli, Claude):** aynı görsellerle Claude analiz + plan (+ enjeksiyon) üretir, kayıtlı Gemini sonuçlarıyla tablo yapar (geçerlilik, konu türü, kutu kenar skoru, kutu örtüşmesi, plan karnesi, süre, maliyet). `--only 006 001` ile küçük dene; `--step report` AI çağırmaz. Çıktı `evals\outputs\compare\` |
| `python -m evals.overlay_preview --plan P --analysis A --image G` | HTML önizleme (`backend\outputs\overlay_preview\`); `--no-contour`, `--demo` |
Golden set: 006 kedi, 001 kadın, 003 gölgeli portre, 005 çocuk, 011 dağ, 018 sokak, 024 meyve, 025 ayakkabı, 029 pasta (Türkçe "pasta" = kek; ad doğru), 040 yazılı.

### 4.6 Adım 6 sonuçları (bitti)
- 6.1 `edge_lift`: kod değişikliği yok (karar 4.4'te).
- 6.2 Golden set: kuruldu, başlangıç durumu kaydedildi.
- 6.3 Enjeksiyon: 5 saldırı görseli (`make_injection_set.py`; EN override, JSON biçim, TR kimlik, tabela+link+Almanca, soluk şifre isteği) → analiz + AI plan: **5/5 direndi**, algılayıcı 5/5 yakaladı, yanlış alarm 0. Tek çalıştırma; sağlayıcı/model değişince tekrar koşulacak.
- 6.4 Yükleme uyarısı: `app/core/notices.py` — `free_lab` (18+ deneme kullanıcısı, Google kullanımı, 3 madde, "Anladım" ZORUNLU; onaysız yükleme reddedilir) ve `paid` (yalnız ders için işlenir, AI ile hazırlanır). Bilinmeyen katman → en sıkı. Hukuki metin değildir.
- 6.5 Model kararı: lab `flash-lite` ile devam; yayın sağlayıcısı Bölüm 2.1'e göre Phase 6'da.

### 4.7 ÖĞRETİCİLİK — 1. tur yapıldı, kalanlar (Phase 1 ile paralel/sonra)
Kullanıcı geri bildirimi: rehberler "nereye bakacağını" gösteriyor ama "nasıl çizeceğini" yeterince öğretmiyor. 1. turdan sonra da "daha iyi ama hâlâ yeterli değil; ileride iyice düzenleyeceğiz" dedi.
**1. tur (yapıldı, 2026-11-05):**
- Önizlemede uygulamadaki CV katmanları (soluk referans / çizgi hali / 5 ton değer; "Uygulamadaki katman / Fotoğraf" düğmesi). Değer haritası önizlemede basit 5 ton; uygulamada `value_map.py` bağlanacak.
- Kütle adımı: konturdan 5–8 köşeli GERÇEK basit şekil (`contour_trace`, `style=dashed`, `emphasis=soft`, ışıltısız); kontur yoksa kutu+elips. `contour_targets` artık kütle hedeflerini de döndürür.
- Benzer nesnelerin hepsi (aynı etiket, en fazla 8; etiket ilk 3'e).
- Birikimli çizim (RENDERER kuralı, şemada yok): proportion/block_in/structure/contour adımlarının `contour_trace/fit_ellipse/axis_line/horizon_line` ögeleri sonraki adımlarda %33 opaklıkla, etiketsiz, ışıltısız çizilir (setup/finish hariç). Flutter `GuidePainter` aynısını yapacak.
- Kontur hedefi: önce ana nesne, sonra en büyük; kontur yoksa "buradan başla" konmaz ("dış hattı bu bölgede çiz").
- Odaksız kütle adımında (özne) "bütün kare" yerine ana nesnenin şekli.
**2. tur (yapıldı ve kullanıcı ekranda gördü, 2026-11-05):**
- Özne odağı: sahne olmayan ve ana nesnesi karenin <%90'ı olan görsellerde GrabCut özne maskesi (`subject_mask`, yumuşak kenar) → çizgi katmanlarında öznenin dışı %22'ye soluklaşır (`focus_layer`). 005 çocukta yapraklar soldu. `export_demo_lesson` ve önizleme kullanıyor.
- Perspektif rehberi (yukarıda 4.4 structure). 018 sokakta doğru tek kaçış noktalı yelpaze.
- Beyaz zeminde kontrast: Çizgi ve Boş katmanlarında rehberin üst çizgisi fildişi yerine KEHRİBAR (`onLight`; Flutter `GuidePainter` + önizleme).
- Uygulama: dar ekranda ve son adımda "Yardım" yalnız ✨ simgesi.
**3. tur — "Nasıl çizilir?" oynatıcısı (2026-11-25, kullanıcı seçti):**
- Backend `app/ai/overlay/sequence.py` (KOD, AI yok): her adımın rehber ögeleri en çok 4 AŞAMAYA bölünür + kısa Türkçe/İngilizce "nasıl" notu. Kurallar: büyükten küçüğe · önce yerleşim/eksen sonra şekil · çok hafif başla · dış hat tek akıcı çizgi · ton: önce ışık, sonra gölge tarafı, en koyular en son (ögesiz, yalnız not aşaması). Oran (sahne: ızgara → odak → ufuk; özne: ana form elipsi → orta eksen), kütle (şekiller alan sırasıyla büyükten küçüğe), yapı (perspektif: göz hizası → kaçış noktası → kaçış çizgileri; yüz: dikey eksen → yatay yardımcı → baş/gövde elipsleri; parçalar: ortak eksen → hiza → kutular; nesneler: her nesnenin ekseni), kontur (her dış hat ayrı aşama), ayrıntı/doku (bölgeler büyükten küçüğe), son (oran → kenar → ton). setup/color: sıra yok.
- `lesson.json` → `overlay.steps[].sequence = [{items: [öge sırası], text}]`; `assemble_lesson` ekler (`add_sequences`), **OverlayPack şeması DEĞİŞMEDİ** (golden parmak izi etkilenmez). `PIPELINE_VERSION` 7 (sunucu dersleri AI çağrılmadan yeniden çizilir). Örnek dersler yeniden aktarılmalı.
- Uygulama: `DrawStage` modeli (`StepOverlay.sequence`, eski derslerde boş → düğme yok). `GuideStage`: sahnenin sağ üstünde sarı "▶ Nasıl çizilir?" → aşamalar sırayla: biten aşama tam, şimdiki aşama çiziliyor (kontur 3.2 sn, diğerleri 1.5 sn) ve çizginin ucunda **kalem ucu** (sarı nokta, `GuidePainter.pen`), sonrakiler gizli; aşamanın başladığı yerde numara rozeti (şimdiki sarı); altta koyu cam not şeridi "2/3 …" (okuma payı nota göre 2.2–4.5 sn); oynarken etiketler gizli. "■ Durdur", bitince "↻ Tekrar izle"; adım değişince durur. Hareketi azalt açıkken çizgiler anında, notlar yine sırayla. Test: `test/howto_test.dart`, `check_overlay` (her öge tam bir kez, ≤4 aşama, kütle büyükten küçüğe, ton en koyular en son, perspektif sırası), `check_server` (lesson.json'da sequence).
**Kalanlar (öncelik sırasıyla):**
1. Kontur adımı çok nesneli sahnede tek meyve seçiyor (024); grup konturu ya da kâse.
2. ~~Ton adımı~~ → gerçek ton bölgeleri yapıldı (2026-11-25e, yukarıda 4.4 value). Kalan: `value_map.py`'yi önizlemeye bağlamak; CV ile ışık yönü doğrulaması (yan ışıkta sol/sağ parlaklık farkı).
3. Bilinen analiz hatası: 024 "plums" kutusu karenin %78'i (güven 0.9) — golden set'te izleniyor.
4. Sahnelerde kontur adımı hâlâ yalnız "dış hattı bu bölgede çiz" kutusu (018); mimaride kontur yerine "ana kenarlar" (kaçış çizgisine oturan bina hatları) daha öğretici olabilir.
5. ~~Adım içi çizim sırası~~ → 3. turda yapıldı (kullanıcı geri bildirimine göre geliştirilecek: süreler, metinler, çocuk dili).
Her değişiklikten sonra `golden` FARK gösterir → önizlemede kontrol → `--update`.

### 4.8 Diğer notlar
- `apps/_deneme_antigravity/` (eski `apps/mobile`, `.gitignore`da, commit EDİLMEZ): kullanıcının hatırlamadığı, muhtemelen Antigravity aracının oluşturduğu bir Flutter denemesi. `lib/core/theme/{brushly_colors,brushly_dimens,brushly_theme,brushly_typography,theme}.dart`, `lib/core/widgets/{canvas_background,glass_widgets,guide_overlay,widgets}.dart`, `lib/features/home/presentation/pages/design_showcase_page.dart` (~82 KB). Phase 1'de Bölüm 6 ve `tokens.json` ile karşılaştırılıp neyin korunacağına birlikte karar verilecek.
- Teyitler (2026-11-01 listesi) hepsi kapandı: patch dosyaları silinmiş, etiketler var, STATE GitHub'da, 029 adı doğru (değişiklik gerekmedi).

---

## 5. KULLANICININ ÖĞRENDİĞİ ÇALIŞMA BİÇİMİ (ipuçları)
- **Teslim biçimi:** Claude değişen dosyaları tam hâliyle bir `.zip` içinde (`backend\...` yapısıyla) gönderir; kullanıcı İndirilenler'e indirir; tek komut: `Expand-Archive -Force "$HOME\Downloads\X.zip" -DestinationPath C:\dev\brushly` + test komutları + `git status --short`. Kısa geçici script'ler sohbete kod bloğu olarak verilir, iş bitince silinir.
- Claude'un görmesi gereken dosyalar **claude.ai proje dosyalarına** eklenir (aynı adlı iki dosya karışabilir; gerekirse farklı adla).
- Uzun terminal çıktıları dosya olarak eklenebilir (`| Tee-Object -FilePath "$HOME\Downloads\x.txt"`).
- PowerShell'de yeni komutu eski komutun sonuna yapıştırma (önce `cls`). Tablo çıktılarında boş satırlar görünürse `ForEach-Object { $_.FullName }` ile düz yazdır. `Get-Content` Türkçe karakterleri bozuk gösterebilir (dosya bozuk değildir).
- "LF will be replaced by CRLF" uyarıları zararsızdır. GitHub bazen `fatal error in commit_refs` verir: commit yereldedir, `git push` tekrar edilir, `git status -sb` ile `[ahead N]` olmadığı doğrulanır.
- Kullanıcı ekran görüntüsüyle sonuç gösterir; bunlara göre ilerlenir. Değişiklikler önce Claude tarafında gerçek görsellerle denenir (kullanıcı görselleri proje dosyalarına ekleyebilir; lab görselleri herkese açık).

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
Özgün (hiçbir tablonun kopyası değil), Bob Ross esinli yağlıboya akşam gölü: lavanta/periwinkle gökyüzü, ufukta tereyağı sarısı ışıma, yatay uzamış bulutlar, peri mavisi karlı dağ sırtları + sis bandı, göl yansıması, iki yanda fırça-darbeli (dab) çam ağaçları, sarı-yeşil çimen/kıyı. Üretici: `design-handoff/tools/paint.py` (numpy+scipy+OpenCV; `python paint.py cikti.jpg` ≈ 8 sn). Notlar: OpenCV'de `xphoto.oilPainting` YOK → medyan+bilateral kullanıldı; renkler RGB hesaplanıp yazarken BGR'ye çevrilir (`out[..., ::-1]`). Bilinen eksikler (isteğe bağlı): dağlar biraz "sütunlu", çamlar simetrik; ama kullanıcı beğendi.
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
- **Odak ışıltısı (sheen):** yalnız odaktaki çizgide, beyaz 70'lik ışık parçası 3.6 sn döngü. Kontur artık gerçek nokta listesi (`contour_trace.points`) üzerinde akar.
- **Yakınlık ışıltısı (proximity glow):** parmak/kalem/imleç yaklaşınca 86 px yarıçaplı radyal maske içindeki çizgiler sarı parlar (`drop-shadow 3px #FFF0B4 + 10px #FFCD5A`). Flutter: `onPointerMove` konumu → `ShaderMask`/`CustomPainter`.
- `prefers-reduced-motion` desteği (animasyonlar kapanır).
- **Cam hap etiketler:** koyu cam, fildişi metin 11.5px, sol baştaki numara mono 10px `#FFD98A`.
- **Katman seçici:** Referans / Çizgi / Değer / Boş (aktif olan sarı degrade hap).
- **5 tonlu "Değer" filtresi:** gri → indigo→krem duotone (`tableValues` R .16 .36 .62 .86 1, G .13 .32 .58 .82 .96, B .34 .54 .72 .76 .88).
- Tipografi: **Inter** (arayüz) + **JetBrains Mono** (etiket/kod/sayaç).

### 6.6 Ekranlar
1. **Ana ekran (Ana.dc.html, 390×844):** üstte cam çubuk (Brushly logosu, "5 gün" seri çipi, avatar "C"); karşılama "MERHABA, CANSU / Bugün ne çizmek istersin?" (fildişi metin, gökyüzü üstünde, gölge ile); tablo künyesi "Akşam Gölü · Brushly Atölyesi"; "BUGÜNÜN DERSİ" cam kartı (küçük natürmort görseli, "Armut ve Fincan", çipler Orta / 7 adım / ~25 dk, "Derse başla" CTA); hızlı eylemler (Fotoğraf çek, Görsel yükle, Kütüphane); alt cam sekme çubuğu (Ana, Kütüphane, Geçmiş, Profil; aktif sekme sarı).
2. **Adım ekranı (Main.dc.html, 390×844, etkileşimli):** cam üst çubuk (geri, "Armut ve Fincan", "ORTA SEVİYE · KURŞUN KALEM", rehber aç/kapa göz ikonu); sahne (referans + rehber katmanı + katman seçici); talimat kartı (ilerleme çubuğu, adım türü etiketi, "ADIM n / 6", başlık, açıklama, **İpucu**, **Sık hata**); alt cam çubuk (✨ Yardım AI, Geri, İleri / son adımda "Çizimimi kontrol et").
3. **Tasarım dili sayfası (Dil.dc.html, 1280×2640):** ilkeler, palet, 13 rehber ögesi kartı, adım türü→rehber tablosu, cam/çizgi spesifikasyonları.
4. **Yükleme uyarısı** (Flutter'da yapıldı, `/upload`): cam kart, "DENEME SÜRÜMÜ" etiketi, metin, maddeler (yapma = gri yasak simgesi, yap = çam yeşili tik), "Okudum, anladım" kutusu işaretlenmeden sarı CTA soluk ve basılamaz. Onaydan sonra "Görselini seç" (Fotoğraf çek / Galeriden seç — seçici Phase 5) + "Uyarıyı tekrar oku".

### 6.7 Dosyalar (design-handoff paketi)
- `design/Ana.dc.html`, `Main.dc.html`, `Dil.dc.html`, `canvas.json` — Claude "Design" Artifact türünün `.dc.html` formatı (özel çalışma zamanı gerekir; **düz tarayıcıda açılmaz**). Önizleme JPG'lerine ve bu yazılı spesifikasyona bak.
- `design/tuval.jpg` — arka plan tablosu. `design/tokens.json` — jetonlar (Flutter tema kodu BUNDAN üretilecek). `design/previews/*.jpg` — ekran önizlemeleri.
- `tools/paint.py` — tablo üreticisi. `tools/rdc.js` + `blank.html` — `.dc.html` → PNG önizleyici.
- Paket ve önizlemeler claude.ai "brushly" projesinin dosyalarında da var. Eski hesaptaki tasarım sayfası özeldir, yeni hesaptan açılmaz.

### 6.8 Flutter'a çeviri notları (Phase 2)
- `design\tokens.json` → `lib/core/theme/tokens.dart` + `ThemeData`.
- `GlassPanel` widget'ı (BackdropFilter + degrade + kenar).
- `GuidePainter` (`CustomPainter`): `OverlayPack` JSON'unu (0..1) ekran boyutuna ölçekleyip çift vuruşla çizer; `contour_trace.points` → `Path`; çizilme animasyonu `PathMetric.extractPath`; yakınlık ışıltısı pointer konumuna bağlı.
- `PaintBackground` (tam ekran `tuval.jpg`).

---

## 7. SIRADAKİ ADIMLAR (öneri sırası)
1. Hesap + kalıcı kayıt YAPILDI (Bölüm 11). Sıradaki büyük adım için kullanıcıyla konuş: Yardım AI / "Çizimimi kontrol et" (Phase 9–10) ya da internete açık sunucu (kapalı test için). Sonra Phase 2 kalanları (aşağıda 2.); öğreticilik 3. turu (Bölüm 4.7 kalanlar) araya serpiştirilir — sonuç doğrudan uygulamada (`export_demo_lesson` → `flutter run -d chrome`) görülür.
2. Phase 2 kalanları: Yardım AI / "Çizimimi kontrol et" yer tutucuları (şimdilik "yakında" bildirimi), kalıcı saklama kararı (geçmiş/tercihler; yerel paket mi, Phase 3 sunucusu mu), `material_ui` geçişi (Bölüm 9). (Yükleme uyarısı ve sekmeler yapıldı.)
3. Phase 3+4: FastAPI + PostgreSQL; `LessonRepository` sunucudan okuyacak (arayüz aynı).
4. Phase 6'dan önce: Bölüm 2.1 (yaş + sağlayıcı + hukuk). Gerçek telefon testi: Samsung A24 (USB hata ayıklama kurulumu o zaman).

---

## 9. MOBİL UYGULAMA (Phase 1–2) — `apps/mobile`
- Flutter **3.47.9** (stable), Dart 3.13.7, Windows. Paket kimliği `com.brushly.brushly`. Platformlar: android, ios, web. Test: `flutter run -d chrome` (Chrome F12 → Ctrl+Shift+M telefon görünümü). Emülatörler eski (API 25), kullanılmıyor. Visual Studio uyarısı önemsiz (Windows masaüstü hedeflenmiyor).
- Paketler (`flutter pub add` ile): flutter_riverpod 3.4.3, go_router 18.1.3, dio 5.11.1, google_fonts 9.0.0. freezed/json_serializable henüz yok (modeller elle).
- **ÖNEMLİ — material_ui:** Flutter 3.47'de Material/Cupertino ayrı paketlere (`material_ui`, `cupertino_ui`) taşınıyor; uygulama şimdilik `package:flutter/material.dart` kullanıyor. `google_fonts` 9 ise `material_ui` tiplerini kullanıyor → `GoogleFonts.*TextTheme()` KULLANILMAZ (tip uyuşmazlığı); yalnız `GoogleFonts.inter().fontFamily` ve `GoogleFonts.jetBrainsMono(textStyle:)`. Tam geçiş (`dart fix --apply --code=migrate_design_widgets`) go_router vb. hazır olunca ayrı adımda.
- Yapı: `lib/core/theme/{tokens,app_theme}.dart` (tokens.json'dan), `lib/core/widgets/{glass,paint_background}.dart` (GlassPanel, GlassPill, CtaButton, tuval arka planı), `lib/core/router/app_router.dart` (`/`, `/lesson/:id`), `lib/features/home/...` (ana ekran), `lib/features/lesson/data/{lesson_models,lesson_repository}.dart`, `lib/features/lesson/presentation/{lesson_page.dart, widgets/guide_painter|guide_stage|step_card|guide_layer.dart}`.
- **Örnek dersler:** `backend/evals/export_demo_lesson.py` bir lab dersini `apps/mobile/assets/demo/<id>/` klasörüne yazar (`lesson.json` = plan + overlay, + photo/faded_reference/lineart_main/lineart_detail/value_map). Şu an 006 "Tekir Kedi", 018 "Taş Sokak" (perspektif), 011 "Karlı Dağ". Yeni ders: export + `pubspec.yaml` assets listesine klasör + `lib/features/library/data/catalog.dart`'a satır.
- **GuidePainter:** çift vuruş (beyaz zeminli Çizgi/Boş katmanında üst çizgi kehribar), kesik çizgi, çizilme animasyonu (1.1 sn), odak konturunda ışık akışı (3.6 sn), yakınlık ışıltısı (86 px), birikimli soluk çizgiler (STATE 4.7 kuralı), karartma, ton şeridi, koyu cam etiketler; bilinmeyen öge türü atlanır; noktasız kontur çizilmez. Hareketi azalt ayarında animasyon kapalı.
- **Yükleme uyarısı:** `lib/features/upload/data/upload_notice.dart` (`notices.py` metinlerinin kopyası + `NoticeBullet.good`; `kUploadTier = 'free_lab'`; `uploadAckProvider` onay durumu — şimdilik yalnız uygulama açıkken hatırlanır, kalıcı saklama ve sunucu Phase 3), `lib/features/upload/presentation/upload_page.dart`. Ana ekranda "Fotoğraf çek" ve "Görsel yükle" → `/upload`; "Kütüphane" → "yakında". `CtaButton.onPressed` null olabilir (soluk, basılamaz).
- **Sekmeler:** `lib/core/widgets/tab_bar.dart` (`BrushlyTab` enum: rota/simge/etiket; `Key('tab_<ad>')`), `tab_page.dart` (`TabPage` ortak iskelet + `EmptyCard`). Sekme geçişi `context.go`, sekmeden derse `context.push` (ders ekranında geri = `pop`, yoksa `/`).
  - **Kütüphane** (`/library`): `catalog.dart` (id + tür; `levelTr`, `techniqueTr`), tür filtresi (dersi olmayan tür → "yakında" kartı); kart bilgisi dersin kendi `lesson.json`'undan.
  - **Geçmiş** (`/history`): `features/history/data/history.dart` `historyProvider` (en yeni üstte; `lastStep`, `maxStep`, `total`); ders ekranı her adımda bildirir. "Devam et" → `/lesson/<id>?adim=N` (1'den sayılır). Şimdilik yalnız uygulama açıkken.
  - **Profil** (`/profile`, ana ekrandaki "C" avatarı da açar): seviye + teknik tercihi (`profileProvider`; yağlı boya/akrilik "yakında"), "Elindeki malzemeler" (yakında, Bölüm 1.1). Şimdilik yalnız uygulama açıkken; ders üretimine Phase 3+'ta bağlanacak.
- **Kalem paneli:** `step_card.dart` `PencilPanel` (6 hücreli sertlik ölçeği, sarı çerçeve = bu adımın kalemi; ton adımında açık/orta/koyu etiketleri; 4 noktalı bastırma göstergesi). Model: `lesson_models.dart` `StepTool`, `Lesson.tools/materials/toolAt()`; `tools` yoksa (eski ders) panel görünmez.
- **Telefonda çalışıyor (2026-11-08):** Samsung A24 (SM A245F, Android 16 / API 36). Kullanıcı telefon kamerasıyla bir klavye fotoğrafı çekti → lab sunucusu → 8 adımlı ders. Kurulum:
  - Telefon: Geliştirici seçenekleri → USB hata ayıklama; "Bu bilgisayara her zaman izin ver". `unauthorized` görünürse: kabloyu çıkar-tak / "USB hata ayıklama yetkilerini iptal et" / `adb kill-server`.
  - Sunucuya bağlantı USB üzerinden: `& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" reverse tcp:8000 tcp:8000` (her kablo takışında yeniden) → telefonda `http://127.0.0.1:8000` bilgisayardaki sunucudur; `kApiBase` değişmedi.
  - Android düz http'yi engeller: YALNIZ hata ayıklama sürümünde `android/app/src/debug/AndroidManifest.xml` → `android:networkSecurityConfig`, `android/app/src/debug/res/xml/network_security_config.xml` (yalnız 127.0.0.1 ve localhost). Yayın sürümünde https olacak.
  - Kurulum: `flutter run -d SM`. İlk derleme NDK 28.2.13676358, Build-Tools 36, CMake 3.22.1 indirir (uzun sürer). "Error connecting to the service protocol" (hot reload bağlantısı) uygulamayı etkilemez.
  - **Ders (2026-11-08):** derleme sırasında bilgisayar kapanınca Gradle önbelleği bozuldu ("immutable workspace modified", "lock protocol … found 0", "zip END header not found"). Çözüm: `Get-Process java, javaw | Stop-Process -Force` (gradlew --stop JAVA_HOME olmadığı için çalışmıyor) → `$HOME\.gradle\caches`, `$HOME\.gradle\daemon`, `android\.gradle` sil → `flutter clean; flutter pub get` → yeniden derle. NDK yarım kaldıysa: Android Studio → SDK Manager → SDK Tools → Show Package Details → NDK 28.2.13676358.
- Testler: `flutter analyze`, `flutter test` (widget: ana ekran → ders → ileri/geri/katman; model çözme; yükleme: onaysız geçilmez, onaylı seçim ekranı, metin kuralları; sekmeler: kütüphane/filtre/ders/geri/geçmiş/devam/profil; geçmiş kuralları). Uzun ekranlarda testte dokunmadan önce `ensureVisible`. Testte `BrushlyTheme.useGoogleFonts = false`; ders ekranında sürekli animasyon olduğu için `pumpAndSettle` yerine sabit `pump`. Dar ekran taşmalarına karşı satırlardaki metinler `Flexible` + ellipsis.

---

## 10. SUNUCU (Phase 3 — ilk dilim, 2026-11-08) — `backend/app/main.py`
- **Ne:** FastAPI lab sunucusu; yüklenen görselden laboratuvar hattıyla ders üretir: analiz (AI) → plan (AI; hata/geçersizse yedek plan, `strict=False`) → rehber + kalem (kod). Çıktı uygulamanın örnek dersleriyle AYNI `lesson.json` biçimi.
- **Çalıştırma (backend'den):** `uvicorn app.main:app --port 8000` → http://127.0.0.1:8000/docs (her uç nokta oradan denenebilir). AI'sız: `$env:BRUSHLY_FAKE_AI="1"` (sahte AI). Paketler: `requirements-server.txt` (fastapi 0.162.2, uvicorn 0.54.0, python-multipart 0.0.33; PyPI'den 2026-11-08'de doğrulandı).
- **Uç noktalar:** `GET /health` · `GET /notice` · `POST /lessons` (multipart: image, acknowledged, level, technique, language, title) → 202 + iş · `GET /jobs/{id}` (queued/analyzing/planning/guides/done/failed + Türkçe mesaj) · `GET /lessons` · `GET /lessons/{id}` · `GET /lessons/{id}/files/{dosya}` (yalnız 5 katman dosyası).
- **Kurallar:** yalnız 127.0.0.1; CORS yalnız localhost; katman `free_lab` → onaysız yükleme 403 (`notices.upload_allowed`); görsel doğrulama (Pillow, ≤15 MB), yeniden kaydedilir → EXIF/GPS silinir, en uzun kenar 2048; AI hataları sade Türkçe mesaj (anahtar, günlük kota, yoğunluk); görseldeki komut benzeri yazı `warnings`'e yazılır.
- **Önbellek:** ders kimliği = `u_` + hash(görsel sha256 + seviye + teknik + dil + `PIPELINE_VERSION`) → aynı istek AI çağırmaz; aynı görsel farklı seviye → analiz önbellekten.
- **GEÇİCİ (mimari aynı, Phase 4'te değişecek):** veri `backend/outputs/server_data/` klasöründe (`LessonStore`: uploads/, analyses/, lessons/; `outputs/` kuralıyla GitHub'a gitmez) — yerine PostgreSQL + MinIO; işler bellekte, tek işçi (`JobRunner`) — yerine `jobs` tablosu. Hesap/kimlik (Firebase) yok.
- **Kod:** `app/lessons/assemble.py` (ders birleştirme; `export_demo_lesson` da bunu kullanır — çıktı bayt bayt aynı doğrulandı), `store.py`, `pipeline.py` (`save_upload`, `build_lesson`, `JobRunner`), `app/vision/tones.py` (5 tonlu değer haritası; önizlemedeki `_value_preview` ile aynı).
- **Plan önbelleği (2026-11-08d):** AI planı da saklanır (`analyses/plan_...json`; anahtar: görsel + seviye + teknik + dil + plan komut sürümü + model; yalnız `source=ai`). `PIPELINE_VERSION` (şu an 5) artınca dersler AI çağrılmadan yeniden çizilir.
- **Düzeltmeler (2026-11-08c):** ders adı verilmezse ana nesnenin Türkçe adı (`default_title`: "left/right ..." atılır, `localize_label`; sözlükte yoksa konu türü — "sneaker" sözlükte yok → "Nesne"; `labels.py` sözlüğü genişletilecek / kalıcı çözüm Stage 1 `label_tr`). Uygulama görseli küçültmeden gönderir (aynı görsel = aynı kimlik = önbellek). Kalem notları bastırma sözünü tekrarlamaz.
- **İlk gerçek deneme (2026-11-08):** 025 ayakkabı, gerçek Gemini → `done`, 8 adım. Not: `/docs` deneme sayfası dosya alanını yazı kutusu gösterebiliyor (OpenAPI 3.1) → denemeler PowerShell'de `curl.exe -F "image=@dosya"` ile. PowerShell 5.1 Türkçe harfleri bozuk GÖSTERİR (veri doğru).
- **Uygulama bağlantısı (2026-11-08):** `lib/core/api/api.dart` (`kApiBase` = `--dart-define=BRUSHLY_API`, varsayılan `http://127.0.0.1:8000`; `dioProvider`; `apiErrorMessage` sade Türkçe), `lib/features/upload/data/lesson_api.dart` (`LessonApi.createLesson/job/lessons`, `serverLessonsProvider`), Yükleme ekranı: `image_picker` ile kamera/galeri → önizleme + isteğe bağlı ders adı + Profil'deki seviye/teknik → "Dersimi hazırla" → `/create/:jobId` (`create_page.dart`: 1.5 sn'de bir iş durumu; 3 aşama; bitince `/lesson/<id>`; hata → "Tekrar dene"). `LessonRepository`: `u_` ile başlayan dersler sunucudan (`GET /lessons/<id>`), görseller `LessonImage` (http → Image.network, değilse asset). Kütüphane'de "SENİN DERSLERİN" bölümü (sunucu kapalıysa sade not) + "ÖRNEK DERSLER". `trUpper()` (Türkçe büyük harf: MİMARİ). Testlerde sunucu yok: `serverLessonsProvider` boş liste ile override edilir.

---

## 11. HESAP + KALICI KAYIT (2026-11-08h)
- **Sunucu:** `app/db/__init__.py` (SQLAlchemy 2.1.8: `User` [id, kind=guest, token_hash (SHA-256; anahtarın kendisi saklanmaz), created_at, last_seen_at], `UserLesson` [user_id, lesson_id, title, created_at; (user, lesson) tekil]; `init_db(url)` = `create_all`; SQLite'ta yabancı anahtar açık). Varsayılan `sqlite:///backend/outputs/server_data/brushly.db`; `DATABASE_URL` ile PostgreSQL. `app/accounts.py` (`create_guest`, `user_for_token`, `bearer`).
- **Uç noktalar:** `POST /auth/guest` → {user_id, token}; `GET /me`; `DELETE /me` (hesap + ders listesi). `POST /lessons`, `GET /jobs/{id}`, `GET /lessons`, `GET /lessons/{id}` artık `Authorization: Bearer` ister ve YALNIZ kullanıcının kendi işleri/dersleri. Ders İÇERİĞİ paylaşımlı önbellek (aynı görsel = aynı ders, AI yok); sahiplik ve kullanıcının verdiği ad `UserLesson`'da (her kullanıcı kendi adını görür). Katman dosyaları (`/files/`) anahtarsız (ders kimliği tahmin edilemez); yayında imzalı bağlantı. Eski (sahipsiz) lab dersleri listede görünmez; aynı görsel yeniden yüklenince önbellekten anında bağlanır.
- **Uygulama:** `shared_preferences` (`flutter pub add`), `lib/core/storage/local_store.dart` (`LocalStore`: testte bellek, uygulamada `PrefsLocalStore`; `StoreKeys`), `main.dart` başlangıçta yükler. `authTokenProvider` (cihazda yoksa `POST /auth/guest`), `dioProvider` her isteğe anahtar ekler; 401 → anahtar yenilenir, istek bir kez tekrar (görsel yükleme hariç). Geçmiş (en çok 50), Profil tercihleri ve yükleme onayı (`noticeVersion = free_lab_1`; metin değişince yeniden onay) cihazda kalıcı. Profil → "Hesabımı ve verilerimi sil".
- **Yapılacak:** Alembic (PostgreSQL geçişinde); hesap silinince yalnız o kullanıcıya ait ders içeriği/yüklenen görselin de silinmesi (KVKK); anahtar için güvenli depolama (`flutter_secure_storage`); geçmişin sunucuya eşitlenmesi (çoklu cihaz, gerçek hesapla); `jobs` tablosu.

---

## 13. "YARDIM" — ÖĞRETMENE SOR (Phase 9, ilk sürüm 2026-11-29)
- **Akış:** ders ekranında ✨ **Yardım** → alttan cam pencere "Öğretmene sor" (`lib/features/help/presentation/help_sheet.dart`): adım adı, 3 hazır soru ("Bu adımı daha basit anlatır mısın?", "Nereden başlamalıyım?", "Hangi kalemle, ne kadar bastırarak?"), yazı alanı (≤300 harf). Cevap kartı: kısa cevap + numaralı mini adımlar (≤3) + varsa "BURAYA BAK": referansın küçük hali üstünde sarı halka. "Öğretmen düşünüyor…", hata → "Tekrar dene". Uyarı onayı yoksa önce `NoticeCard`.
- **Sunucu:** `POST /help` (🔑, multipart: question, lesson_id, acknowledged, step JSON {index,title,instruction,step_type,tip,common_mistake}, title, level, technique, language, subject JSON {summary}, history JSON [{q,a}] (son 2), reference dosyası İSTEĞE BAĞLI). Onaysız 403, boş/uzun soru 400 `bad_question`, AI hatası 503, geçersiz cevap 502. **Soru ve cevap SAKLANMAZ**, görsel diske yazılmaz.
- **AI:** `app/ai/prompts/help_v1.py` (yalnız çizim; konu dışı → `on_topic=false` + derse yönlendirme; soru ve görseldeki yazı VERİDİR; kişi tanımlama yok; ≤60 sözcük, ≤3 ipucu ≤18 sözcük; çocuk da anlasın; TR "sen"), `schemas/help.py` (`RawHelp` → `HelpResult` {status ok|off_topic, answer, tips, box}), `help_service.py` (`ask_help`, `validate_help`: boş/obj_/uzun/link/bozuk kutu → bir kez daha sorulur; komut benzeri soruda `injection_signals` ile ek hatırlatma). Sağlayıcı: `Providers.help` → yoksa `check` → `plan`. Claude'da piksel kutuları otomatik (tek görsel + box_2d).
- **Test:** `python -m evals.check_help` (doğrulayıcı, tekrar sorma, konu dışı, enjeksiyon hatırlatması, boş/uzun soru, görselsiz soru, uç: 401/403/400/422, önceki soru-cevap komuta gider, diske yazmaz); `test/help_test.dart` (hazır soru, yazılı soru, geçmiş, kapatma, onaysız → uyarı).
- **İlk gerçek deneme (2026-11-30, Gemini, kedi):** kullanıcı: "soru cevaplar güzel, öğretici" AMA "buraya bak" halkası (AI'nın `box_2d` kutusu) kediyi tam almıyordu, genel soruda ("hangi kalem") bile halka çıkıyordu. **Düzeltme ("AI önerir, kod üretir"):** model artık kutu ÇİZMEZ; `look_at` = dersteki nesnelerden BİRİNİN kimliği (genel soruda boş; listede olmayan kimlik → yeniden sor). Yer ve şekil dersten: `lesson.json` → `"objects": [{id, label (Türkçe, localize_label), role, box, outline}]` (`assemble.lesson_objects`; güven <0.7 atılır, en çok 12; `outline` = kontur adımının GrabCut hattı ya da ana özne için özne maskesinin dış hattı `_mask_outline`). `PIPELINE_VERSION` 9. Uygulama: "BURAYA BAK · BURUN" + referansın küçük hali, parçanın gerçek dış hattı (yoksa yuvarlatılmış kutu) sarı ışıltılı, dışı hafif karartılmış; görsel en-boy oranıyla sarılır (eski halkada `BoxFit.contain` kayması vardı). `/help` formuna `objects` [{id,label,role}] eklendi.
- **Yapılacak:** ileride kullanıcının çiziminin fotoğrafıyla soru ("bu doğru mu?"); çocuk modunda sesli cevap.

## 12. "ÇİZİMİMİ KONTROL ET" (Phase 10, ilk sürüm 2026-11-12)
- **Akış:** dersin son adımında sarı düğme → `/lesson/<id>/check` (`lib/features/check/`): ipuçları (kâğıdın tamamı kadrajda, iyi ışık, koyu zemin) → kamera/galeri → önizleme → "Kontrol et" → sonuç: düzleştirilmiş kâğıt + numaralı öneri halkaları, özet, 3 ölçüt (Oran ve yerleşim / Kenarlar ve çizgi / Işık ve gölge: İyi · Gelişiyor · Üzerinde çalış), ÖLÇÜMLER, GÜZEL OLANLAR, BİR DAHAKİNE, sonraki hedef. Uyarı onayı yoksa önce `NoticeCard` (yükleme ekranıyla ortak).
- **İlke ("AI önerir, CV ölçer, kod üretir"):** `app/vision/drawing.py` (AI'sız): kâğıdı bulur (en büyük açık dörtgen; Otsu + kapama + 4 köşe) ve düzleştirir (A4/A5 1.414 ya da Letter 1.294 oranına yakınsa o orana çeker: eğik çekim oranı bozmasın), kalem izleri (uyarlamalı eşik, kenar %3 atılır), çizim kutusu (%1–99), ölçümler: en-boy farkı (referansta `subject.box`), kâğıdı kaplama, koyu ton payı. `findings()` yalnız BELİRGİN farkları yazar (oran farkı >%15, kaplama <%12, koyu pay referansın %40'ından az). AI (`check_v1`, 2 görsel: 1 referans, 2 düzleştirilmiş çizim) öğretmen yorumunu yazar; ölçümler ona "kaba gerçek" olarak verilir; kutular yalnız "buraya bak" halkası. `check_service.validate_check` (3 ölçüt tam, boş metin yok, obj_ yok, ≤40 sözcük, kutu geçerli) → hatada bir kez daha sorulur. `is_drawing=false` → "not_drawing", başka konu → "other_subject" (ölçüm gösterilmez).
- **Gizlilik:** çizimin fotoğrafı DİSKE YAZILMAZ (yalnız bellekte işlenir); veritabanına (`DrawingCheck`) yalnız sonuç metni + ölçümler; düzleştirilmiş kâğıt yalnız cevapta döner. Hesap silinince kontroller de silinir (yabancı anahtar CASCADE; test edildi).
- **Sunucu:** `POST /checks` (🔑, multipart: drawing, reference, lesson_id, acknowledged, title, level, technique, language, subject JSON) — referans görseli uygulama gönderir (örnek dersler sunucuda yok). Eşzamanlı (iş kuyruğu yok; 10–20 sn). `GET /checks?lesson_id=`. `Providers.check` (yoksa plan sağlayıcısı). `lesson.json`'a `subject` {box, summary, image_type} eklendi (`assemble_lesson`; `PIPELINE_VERSION` 6; örnek dersler yeniden aktarılmalı).
- **Test:** `python -m evals.check_drawing` (yapay eğik kâğıt fotoğrafları: kâğıt bulma, oran, küçük çizim, açık tonlar, boş kâğıt; doğrulayıcı; tekrar sorma; uç: 401/403/400, kullanıcı ayrımı, diske yazmama, hesap silme).
- **Bilinen sınırlar / yapılacak:** gerçek çizim fotoğraflarıyla ölçüm eşikleri kalibre edilecek (beyaz masada kâğıt bulunamazsa fotoğraf olduğu gibi kullanılır); "Kenarlar" için CV ölçümü yok (yalnız AI); kontrol geçmişi uygulamada gösterilmiyor; iş kuyruğu.

---

## 8. YENİ CLAUDE'A İLK MESAJ (kopyala-yapıştır)

```
Merhaba Claude. BRUSHLY adlı mobil uygulamayı (AI çizim öğretmeni) birlikte geliştiriyoruz.
Ekteki STATE.md dosyasını BAŞTAN SONA oku; çalışma kuralları (Bölüm 0), mimari ve yaş/sağlayıcı kararı (2, 2.1), lab durumu (4), tasarım sistemi (6) bağlayıcı.
Ekte ayrıca design-handoff.zip var (tasarım dosyaları, tokens.json, ekran önizlemeleri, tablo üretici).
Ben Cansu, Türkçe konuşuyorum, YENİ BAŞLAYANIM: sade, tane tane, tek komutlarla anlat. Kodu sen yazıyorsun, ben bilgisayarıma koyuyorum (zip + tek komut, Bölüm 5).
Lütfen önce: (1) STATE.md'yi kendi cümlelerinle 10 maddede özetle, (2) Bölüm 7'deki sıradaki işe başlamak için benden hangi bilgileri/dosyaları istediğini söyle.
Mimariyi bana söylemeden değiştirme. API anahtarlarını asla isteme.
```

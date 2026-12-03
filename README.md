# Brushly — Yapay Zekâ Destekli Çizim Öğretmeni

> **Durum:** geliştirme aşamasında (2026). Flutter mobil uygulama + Python/FastAPI sunucu.
> *English summary below.*

Brushly bir görsel **üretici değildir**. Kullanıcı bir fotoğraf seçer; uygulama o fotoğrafı **kâğıda, kendi elinle, adım adım çizmeyi** öğretir.

![Brushly ekranları: adım adım ders, öğretmene sor, çizimimi kontrol et](docs/img/ekranlar.png)

## Özellikler
- **Fotoğraftan ders:** görsel analiz edilir, seviyeye göre (başlangıç → ileri) adım adım ders planı hazırlanır.
- **Rehber çizgiler ve "Nasıl çizilir?":** her adımda fotoğrafın üstünde oran, eksen, dış hat ve ton bölgeleri gösterilir; çizgiler sırayla, kalem ucuyla animasyonlu çizilir.
- **Malzeme rehberi:** her adımda hangi kurşun kalemle (2H–8B), ne kadar bastırarak çizileceği.
- **Öğretmene sor:** adımda takılınca soru sorulur; cevap ilgili parçayı resimde gösterir.
- **Çizimimi kontrol et:** çizimin fotoğrafı referansla karşılaştırılır; oran, kenar ve ton için geri bildirim verilir.

## Nasıl çalışıyor?
İlke: **yapay zekâ önerir, görüntü işleme ölçer, kod çizer.**

```
Fotoğraf ─► Görsel analizi (AI: nesneler, parçalar, ışık)
         ─► Ölçümler ve kontur (OpenCV: oranlar, dış hat, ton bölgeleri)
         ─► Ders planı (AI: adımlar + mini adımlar)
         ─► Rehber geometrisi (kod) ─► Flutter uygulaması
```
Yapay zekâ koordinat çizmez; yerleri ve şekilleri kod hesaplar. Böylece rehberler tutarlı ve test edilebilir kalır.

## Teknolojiler
| Katman | Kullanılanlar |
|---|---|
| Mobil | Flutter, Riverpod, go_router, dio |
| Sunucu | Python, FastAPI, SQLAlchemy (SQLite → PostgreSQL) |
| Görüntü işleme | OpenCV, NumPy, Pillow |
| Yapay zekâ | Gemini API ve Claude API (sağlayıcıdan bağımsız katman, yapılandırılmış JSON çıktı) |

## Öne çıkan mühendislik kararları
- **Sağlayıcıdan bağımsız AI katmanı:** Gemini ve Claude aynı arayüzle çalışır; iki model aynı 45 görselle doğruluk, maliyet ve güvenlik açısından karşılaştırıldı.
- **Doğrula–onar–yedekle:** AI cevapları şemayla ve kurallarla doğrulanır; küçük kusurlar onarılır, olmazsa yedek plan devreye girer.
- **Gizlilik:** yüklenen görsellerden konum bilgisi (EXIF/GPS) silinir; çizim fotoğrafı diske yazılmaz; misafir hesap ad/e-posta tutmaz.
- **Prompt enjeksiyonuna karşı:** görseldeki yazılar ve kullanıcı soruları talimat değil veri sayılır; özel test setiyle sınanır.
- **Testler:** sunucu ve AI kuralları için AI çağırmayan otomatik testler (`backend/evals/check_*.py`), uygulama için Flutter widget testleri.

## Çalıştırma (geliştirici)
```bash
# Sunucu
cd backend
python -m venv .venv && .venv/Scripts/activate     # macOS/Linux: source .venv/bin/activate
pip install -r requirements-lab.txt -r requirements-server.txt
echo GEMINI_API_KEY=... > .env                      # anahtar yalnız yerelde; repoya girmez
uvicorn app.main:app --port 8000                    # AI'sız deneme: BRUSHLY_FAKE_AI=1

# Uygulama
cd apps/mobile
flutter pub get
flutter run -d chrome
```

© 2026 Cansu Sarıpınar — Tüm hakları saklıdır. Kod incelenebilir; izin alınmadan kopyalanamaz ve kullanılamaz.

---

### English summary
**Brushly** is an AI drawing teacher (work in progress). Pick a photo and the app teaches you to draw it **by hand, on paper, step by step**: level-based lessons with animated guide lines, pencil and pressure advice, an in-lesson "ask the teacher" assistant, and "check my drawing" feedback. Principle: *AI proposes, computer vision measures, code draws.* Stack: Flutter · Python/FastAPI · OpenCV · Gemini & Claude APIs.

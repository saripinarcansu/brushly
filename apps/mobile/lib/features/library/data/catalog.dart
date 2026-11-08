/// Kütüphanedeki dersler. ŞİMDİLİK uygulamanın içindeki örnek dersler (`assets/demo/<id>/`,
/// `backend/evals/export_demo_lesson.py` ile üretilir). Phase 3'te liste sunucudan gelecek.
/// Yeni örnek ders: export et + pubspec.yaml assets listesine klasörü ekle + buraya bir satır ekle.
class CatalogEntry {
  const CatalogEntry(this.id, this.category);

  final String id;
  final String category; // kütüphane filtresi
}

const demoCatalog = [
  CatalogEntry('006', 'Hayvanlar'),
  CatalogEntry('018', 'Mimari'),
  CatalogEntry('011', 'Manzara'),
];

/// Filtre sırası ("Tümü" her zaman ilk). Henüz dersi olmayan türler de görünür, "yakında" yazar.
const libraryCategories = ['Tümü', 'Hayvanlar', 'Mimari', 'Manzara', 'Portre', 'Natürmort'];

const levelTr = {'beginner': 'Başlangıç', 'intermediate': 'Orta', 'advanced': 'İleri', 'professional': 'Profesyonel'};
const techniqueTr = {
  'pencil': 'Kurşun kalem',
  'charcoal': 'Kömür',
  'ink': 'Mürekkep',
  'watercolor': 'Suluboya',
  'colored_pencil': 'Renkli kalem',
  'oil': 'Yağlı boya',
  'acrylic': 'Akrilik',
};

/// Türkçe büyük harf: Dart'ın toUpperCase'i "i"yi "I" yapar ("MIMARI"); Türkçede "İ" olmalı ("MİMARİ").
String trUpper(String s) => s.replaceAll('i', 'İ').replaceAll('ı', 'I').toUpperCase();

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/storage/local_store.dart';

/// Görsel yükleme uyarısı (STATE 4.6 / 6.4).
///
/// KAYNAK: backend/app/core/notices.py (metinler orada da aynı). Phase 3'te bu metin sunucudan gelecek
/// (sunucu da onaysız yüklemeyi reddeder: `upload_allowed`). O zamana kadar uygulama kendi kopyasını kullanır.
/// Bir metni değiştirirsen ikisini birlikte değiştir.
/// DİKKAT: Hukuki metin değildir; yayından önce hukukçu görüşü şart (STATE 2.1).

/// Şimdilik uygulama yalnız lab/deneme katmanında çalışıyor.
const kUploadTier = 'free_lab';

class NoticeBullet {
  const NoticeBullet(this.text, {this.good = false});

  final String text;
  final bool good; // true = "bunu yap" (yeşil tik), false = "bunu yapma"
}

class UploadNotice {
  const UploadNotice({
    required this.tier,
    required this.ackRequired,
    required this.title,
    required this.body,
    required this.bullets,
    required this.confirm,
  });

  final String tier;
  final bool ackRequired;
  final String title, body, confirm;
  final List<NoticeBullet> bullets;
}

const _texts = <String, Map<String, UploadNotice>>{
  'free_lab': {
    'tr': UploadNotice(
      tier: 'free_lab',
      ackRequired: true,
      title: 'Yüklemeden önce bir bilgi',
      body: "Bu deneme sürümü yalnızca 18 yaş üstü test kullanıcıları içindir. Görselin, Google'ın yapay zekâ "
          "hizmetiyle analiz edilir. Google bu hizmette gönderilen görselleri ürünlerini geliştirmek için "
          'kullanabilir ve görseller insanlarca incelenebilir.',
      bullets: [
        NoticeBullet('Kendi ya da başkalarının yüzünü içeren, kişisel veya hassas fotoğraf yükleme.'),
        NoticeBullet('Belge, ekran görüntüsü, kimlik ya da adres içeren görsel yükleme.'),
        NoticeBullet('Çizmek istediğin manzara, nesne, hayvan ya da telifsiz referans görselleri kullan.', good: true),
      ],
      confirm: 'Anladım, devam et',
    ),
    'en': UploadNotice(
      tier: 'free_lab',
      ackRequired: true,
      title: 'Before you upload',
      body: "This test version is only for testers aged 18 or over. Your image is analyzed by Google's AI "
          'service. Google may use images sent to this service to improve its products, and people may '
          'review them.',
      bullets: [
        NoticeBullet("Do not upload personal or sensitive photos, including your own or other people's faces."),
        NoticeBullet('Do not upload documents, screenshots, IDs or anything showing an address.'),
        NoticeBullet('Use landscapes, objects, animals or royalty-free reference images you want to draw.', good: true),
      ],
      confirm: 'I understand, continue',
    ),
  },
  'paid': {
    'tr': UploadNotice(
      tier: 'paid',
      ackRequired: false,
      title: 'Görselin nasıl kullanılır?',
      body: 'Görselin yalnızca sana özel çizim dersini hazırlamak için işlenir ve yapay zekâ hizmetini '
          'geliştirmek için kullanılmaz. Dersler yapay zekâ yardımıyla hazırlanır.',
      bullets: [],
      confirm: 'Devam et',
    ),
    'en': UploadNotice(
      tier: 'paid',
      ackRequired: false,
      title: 'How is your image used?',
      body: 'Your image is processed only to prepare your personal drawing lesson and is not used to improve '
          'the AI service. Lessons are prepared with the help of AI.',
      bullets: [],
      confirm: 'Continue',
    ),
  },
};

/// Bilinmeyen katman -> en sıkı olan (free_lab); bilinmeyen dil -> İngilizce. (notices.py ile aynı kural)
UploadNotice uploadNotice(String tier, String language) {
  final byLang = _texts[tier] ?? _texts['free_lab']!;
  return byLang[language] ?? byLang['en']!;
}

/// Kullanıcı uyarıyı onayladı mı? Cihazda saklanır; her yüklemede sunucuya da "onaylandı" gönderilir.
class UploadAck extends Notifier<bool> {
  /// Uyarı metni önemli ölçüde değişirse bu sürümü artır: herkes yeni metni yeniden onaylar.
  static const noticeVersion = '${kUploadTier}_1';

  @override
  bool build() => ref.watch(localStoreProvider).getString(StoreKeys.uploadAck) == noticeVersion;

  void accept() {
    state = true;
    ref.read(localStoreProvider).setString(StoreKeys.uploadAck, noticeVersion);
  }

  void reset() {
    state = false;
    ref.read(localStoreProvider).remove(StoreKeys.uploadAck);
  }
}

final uploadAckProvider = NotifierProvider<UploadAck, bool>(UploadAck.new);

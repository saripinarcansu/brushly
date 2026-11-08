import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:brushly/core/storage/local_store.dart';
import 'package:brushly/features/history/data/history.dart';
import 'package:brushly/features/profile/data/profile_settings.dart';
import 'package:brushly/features/upload/data/upload_notice.dart';

void main() {
  test('Geçmiş, tercihler ve uyarı onayı uygulama kapanıp açılınca kalır', () {
    final store = MemoryLocalStore(); // "cihaz"
    final c1 = ProviderContainer(overrides: [localStoreProvider.overrideWithValue(store)]);
    c1.read(historyProvider.notifier).visit(id: '006', title: 'Tekir Kedi', step: 3, total: 8);
    c1.read(profileProvider.notifier).setLevel('beginner');
    c1.read(profileProvider.notifier).setTechnique('charcoal');
    c1.read(uploadAckProvider.notifier).accept();
    c1.dispose(); // uygulama kapandı

    final c2 = ProviderContainer(overrides: [localStoreProvider.overrideWithValue(store)]);
    addTearDown(c2.dispose);
    final h = c2.read(historyProvider);
    expect(h.single.id, '006');
    expect(h.single.lastStep, 3);
    expect(c2.read(profileProvider).level, 'beginner');
    expect(c2.read(profileProvider).technique, 'charcoal');
    expect(c2.read(uploadAckProvider), isTrue);
  });

  test('Bozuk ya da bilinmeyen kayıtlar uygulamayı bozmaz', () async {
    final store = MemoryLocalStore();
    await store.setString(StoreKeys.history, '{bozuk json');
    await store.setJson(StoreKeys.profile, {'level': 'uzman', 'technique': 'oil'});
    await store.setString(StoreKeys.uploadAck, 'eski_surum');
    final c = ProviderContainer(overrides: [localStoreProvider.overrideWithValue(store)]);
    addTearDown(c.dispose);
    expect(c.read(historyProvider), isEmpty);
    expect(c.read(profileProvider).level, 'intermediate');
    expect(c.read(profileProvider).technique, 'pencil'); // yağlı boya henüz hazır değil
    expect(c.read(uploadAckProvider), isFalse); // uyarı metni sürümü değişince yeniden onay
  });
}

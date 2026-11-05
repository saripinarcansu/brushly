import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:brushly/app.dart';
import 'package:brushly/core/theme/app_theme.dart';
import 'package:brushly/features/upload/data/upload_notice.dart';

Future<void> _settle(WidgetTester tester) async {
  await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 200)));
  for (var i = 0; i < 10; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

/// Kart uzun: testteki kare yazı tipiyle düğme ekranın altında kalabiliyor. Önce görünür yere kaydır, sonra dokun.
Future<void> _tap(WidgetTester tester, String text) async {
  final f = find.text(text);
  await tester.ensureVisible(f);
  await tester.pump();
  await tester.tap(f);
  await _settle(tester);
}

void main() {
  setUp(() => BrushlyTheme.useGoogleFonts = false);

  test('Uyarı metni kuralları (notices.py ile aynı)', () {
    final lab = uploadNotice('free_lab', 'tr');
    expect(lab.ackRequired, isTrue);
    expect(lab.body, contains('18 yaş'));
    expect(lab.bullets.length, 3);
    expect(lab.bullets.where((b) => b.good).length, 1);
    expect(uploadNotice('bilinmeyen', 'tr').tier, 'free_lab'); // bilinmeyen katman -> en sıkı
    expect(uploadNotice('paid', 'de').title, 'How is your image used?'); // bilinmeyen dil -> İngilizce
    expect(uploadNotice('paid', 'tr').ackRequired, isFalse);
  });

  testWidgets('Görsel yükle -> uyarı -> onaysız geçilmez -> onaylı seçim ekranı', (tester) async {
    tester.view.physicalSize = const Size(1170, 2532);
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(const ProviderScope(child: BrushlyApp()));
    await _settle(tester);

    await tester.tap(find.text('Görsel yükle'));
    await _settle(tester);
    expect(find.text('Yüklemeden önce bir bilgi'), findsOneWidget);

    // Kutu işaretlenmeden düğme çalışmaz.
    await _tap(tester, 'Anladım, devam et');
    expect(find.text('Yüklemeden önce bir bilgi'), findsOneWidget);
    expect(find.text('Görselini seç'), findsNothing);

    await _tap(tester, 'Okudum, anladım');
    await _tap(tester, 'Anladım, devam et');
    expect(find.text('Görselini seç'), findsOneWidget);

    // Uyarıyı tekrar okuyabilir.
    await _tap(tester, 'Uyarıyı tekrar oku');
    expect(find.text('Yüklemeden önce bir bilgi'), findsOneWidget);
  });
}

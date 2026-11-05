import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:brushly/app.dart';
import 'package:brushly/core/theme/app_theme.dart';

/// Ders ekranında sürekli dönen ışıltı animasyonu var; bu yüzden pumpAndSettle yerine sabit süre ilerletilir.
Future<void> _settle(WidgetTester tester) async {
  await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 300))); // asset okuma
  for (var i = 0; i < 15; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  setUp(() => BrushlyTheme.useGoogleFonts = false); // testte internetten yazı tipi indirilmez

  testWidgets('Ana ekran -> Derse başla -> adım ekranında ileri/geri', (tester) async {
    tester.view.physicalSize = const Size(1170, 2532); // telefon boyutu (390x844)
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(const ProviderScope(child: BrushlyApp()));
    await _settle(tester);
    expect(find.text('Brushly'), findsOneWidget);
    expect(find.text('Derse başla'), findsOneWidget);

    await tester.tap(find.text('Derse başla'));
    await _settle(tester);
    expect(find.text('ADIM 1 / 8'), findsOneWidget);
    expect(find.text('Referans'), findsOneWidget); // katman seçici

    await tester.tap(find.text('İleri'));
    await _settle(tester);
    expect(find.text('ADIM 2 / 8'), findsOneWidget);

    await tester.tap(find.text('Çizgi'));
    await _settle(tester);
    expect(find.text('ADIM 2 / 8'), findsOneWidget); // katman değişince adım değişmez

    await tester.tap(find.byTooltip('Önceki adım'));
    await _settle(tester);
    expect(find.text('ADIM 1 / 8'), findsOneWidget);
  });
}

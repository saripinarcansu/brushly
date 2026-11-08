import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:brushly/app.dart';
import 'package:brushly/core/theme/app_theme.dart';
import 'package:brushly/features/history/data/history.dart';
import 'package:brushly/features/library/data/catalog.dart';
import 'package:brushly/features/upload/data/lesson_api.dart';

Future<void> _settle(WidgetTester tester) async {
  await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 400))); // ders dosyalarını okuma
  for (var i = 0; i < 15; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

/// Önce görünür yere kaydır, sonra dokun (testteki kare yazı tipiyle içerik uzun olabilir).
Future<void> _tap(WidgetTester tester, Finder f) async {
  await tester.ensureVisible(f);
  await tester.pump();
  await tester.tap(f);
  await _settle(tester);
}

void main() {
  setUp(() => BrushlyTheme.useGoogleFonts = false);

  test('Geçmiş: en yeni üstte, en ileri adım korunur', () {
    final c = ProviderContainer();
    addTearDown(c.dispose);
    final h = c.read(historyProvider.notifier);
    h.visit(id: '006', title: 'Tekir Kedi', step: 4, total: 8);
    h.visit(id: '018', title: 'Taş Sokak', step: 0, total: 8);
    h.visit(id: '006', title: 'Tekir Kedi', step: 1, total: 8); // geri dönmüş
    final list = c.read(historyProvider);
    expect(list.map((v) => v.id), ['006', '018']);
    expect(list.first.lastStep, 1);
    expect(list.first.maxStep, 4);
    expect(list.first.reachedEnd, isFalse);
  });

  test('Türkçe büyük harf', () {
    expect(trUpper('Mimari'), 'MİMARİ');
    expect(trUpper('Işık ve gölge'), 'IŞIK VE GÖLGE');
  });

  testWidgets('Sekmeler: Kütüphane -> ders -> geri -> Geçmiş -> Profil', (tester) async {
    tester.view.physicalSize = const Size(1170, 2532);
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.reset);

    // Testte sunucu yok: "Senin derslerin" boş gelsin.
    await tester.pumpWidget(ProviderScope(
      overrides: [serverLessonsProvider.overrideWith((ref) async => const <ServerLessonSummary>[])],
      child: const BrushlyApp(),
    ));
    await _settle(tester);

    // Geçmiş başta boş.
    await _tap(tester, find.byKey(const Key('tab_history')));
    expect(find.text('Henüz ders açmadın'), findsOneWidget);

    // Kütüphane: üç örnek ders.
    await _tap(tester, find.byKey(const Key('tab_library')));
    expect(find.text('Tekir Kedi'), findsOneWidget);
    expect(find.text('Taş Sokak'), findsOneWidget);
    expect(find.text('Karlı Dağ'), findsOneWidget);

    // Filtre: dersi olmayan tür -> "yakında".
    await _tap(tester, find.text('Portre'));
    expect(find.text('Portre dersleri yakında'), findsOneWidget);
    await _tap(tester, find.text('Tüm dersleri göster'));

    // Derse gir, bir adım ilerle, geri dön -> kütüphanedeyiz.
    await _tap(tester, find.text('Tekir Kedi'));
    expect(find.text('ADIM 1 / 8'), findsOneWidget);
    await _tap(tester, find.text('İleri'));
    expect(find.text('ADIM 2 / 8'), findsOneWidget);
    await _tap(tester, find.byTooltip('Geri'));
    expect(find.text('Taş Sokak'), findsOneWidget);

    // Geçmiş: kaldığı adım görünür; "Devam et" o adımdan açar.
    await _tap(tester, find.byKey(const Key('tab_history')));
    expect(find.text('Adım 2 / 8'), findsOneWidget);
    await _tap(tester, find.byTooltip('Devam et'));
    expect(find.text('ADIM 2 / 8'), findsOneWidget);
    await _tap(tester, find.byTooltip('Geri'));

    // Profil: seviye seçimi.
    await _tap(tester, find.byKey(const Key('tab_profile')));
    expect(find.text('Seviyen'), findsOneWidget);
    expect(find.text('Yeni derslerde 7–9 adım olur.'), findsOneWidget);
    await _tap(tester, find.text('Başlangıç'));
    expect(find.text('Yeni derslerde 10–14 adım olur.'), findsOneWidget);
  });
}

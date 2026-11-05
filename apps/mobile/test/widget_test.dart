import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:brushly/app.dart';
import 'package:brushly/core/theme/app_theme.dart';

void main() {
  setUp(() => BrushlyTheme.useGoogleFonts = false); // testte internetten yazı tipi indirilmez

  testWidgets('Ana ekran açılır ve "Derse başla" ders ekranına götürür', (tester) async {
    tester.view.physicalSize = const Size(1170, 2532); // telefon boyutu
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(const ProviderScope(child: BrushlyApp()));
    await tester.pumpAndSettle();

    expect(find.text('Brushly'), findsOneWidget);
    expect(find.text('Armut ve Fincan'), findsOneWidget);
    expect(find.text('Derse başla'), findsOneWidget);

    await tester.tap(find.text('Derse başla'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Adım ekranı yakında'), findsOneWidget);
  });
}

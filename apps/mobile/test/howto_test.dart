import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:brushly/core/theme/app_theme.dart';
import 'package:brushly/features/lesson/data/lesson_models.dart';
import 'package:brushly/features/lesson/presentation/widgets/guide_layer.dart';
import 'package:brushly/features/lesson/presentation/widgets/guide_stage.dart';

/// "Nasıl çizilir?" oynatıcısı (öğreticilik 3. tur, 2026-11-25).
Lesson _lesson({bool withSequence = true}) => Lesson.fromJson({
      'id': 'x',
      'title': 'Deneme',
      'image': {'width': 800, 'height': 600},
      'layers': <String, dynamic>{},
      'plan': {
        'level': 'intermediate',
        'technique': 'pencil',
        'language': 'tr',
        'summary': 's',
        'steps': [
          {'index': 1, 'title': 'Yapı', 'instruction': 'I', 'step_type': 'structure', 'guide_layer': 'lineart_main', 'tip': '', 'common_mistake': ''},
        ],
      },
      'overlay': {
        'steps': [
          {
            'step_index': 1,
            'step_type': 'structure',
            'items': [
              {'kind': 'axis_line', 'points': [[0.5, 0.1], [0.5, 0.9]]},
              {'kind': 'axis_line', 'style': 'dashed', 'points': [[0.3, 0.5], [0.7, 0.5]]},
            ],
            'chips': [
              {'text': 'dikey eksen', 'anchor': [0.5, 0.1], 'placement': 'right'},
            ],
            'tone_strip': false,
            'proximity_glow': true,
            if (withSequence)
              'sequence': [
                {'items': [0], 'text': 'Önce dikey orta ekseni çiz.'},
                {'items': [1], 'text': 'Sonra yatay yardımcı çizgiyi çiz.'},
              ],
          },
        ],
      },
    });

Widget _host(Lesson l) => MaterialApp(
      home: Scaffold(
        body: SizedBox(
          width: 390,
          child: GuideStage(lesson: l, assetDir: '', stepIndex: 0, layer: GuideLayerChoice.blank, guidesOn: true),
        ),
      ),
    );

void main() {
  setUp(() => BrushlyTheme.useGoogleFonts = false);

  test('sequence çözülür; eski derslerde boş', () {
    expect(_lesson().overlays.single.sequence.map((s) => s.items).toList(), [
      [0],
      [1],
    ]);
    expect(_lesson().overlays.single.sequence.first.text, startsWith('Önce'));
    expect(_lesson(withSequence: false).overlays.single.sequence, isEmpty);
  });

  testWidgets('▶ Nasıl çizilir? aşamaları sırayla gösterir, bitince Tekrar izle', (tester) async {
    await tester.pumpWidget(_host(_lesson()));
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.text('Nasıl çizilir?'), findsOneWidget);
    expect(find.text('dikey eksen'), findsOneWidget); // normal görünümde etiket var

    await tester.tap(find.byKey(const Key('play_how')));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('1/2'), findsOneWidget);
    expect(find.text('Önce dikey orta ekseni çiz.'), findsOneWidget);
    expect(find.text('Durdur'), findsOneWidget);
    expect(find.text('dikey eksen'), findsNothing); // oynatırken etiketler gizli, yerine aşama notu

    await tester.pump(const Duration(seconds: 4)); // 1. aşama: 1.5 sn çizim + okuma payı
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('2/2'), findsOneWidget);
    expect(find.text('Sonra yatay yardımcı çizgiyi çiz.'), findsOneWidget);

    await tester.pump(const Duration(seconds: 6));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Tekrar izle'), findsOneWidget);
    expect(find.text('dikey eksen'), findsOneWidget); // normal görünüme döndü
  });

  testWidgets('Ton adımı: ton bölgeleri (boşluklu) çizilir ve oynatılır', (tester) async {
    final l = Lesson.fromJson({
      'id': 't',
      'image': {'width': 600, 'height': 800},
      'layers': <String, dynamic>{},
      'plan': {
        'level': 'intermediate',
        'technique': 'pencil',
        'language': 'tr',
        'steps': [
          {'index': 1, 'title': 'Ton', 'instruction': 'I', 'step_type': 'value', 'guide_layer': 'value_map', 'tip': '', 'common_mistake': ''},
        ],
      },
      'overlay': {
        'steps': [
          {
            'step_index': 1,
            'step_type': 'value',
            'items': [
              {'kind': 'light_arrow', 'emphasis': 'focus', 'points': [[0.1, 0.1], [0.4, 0.4]]},
              {'kind': 'tone_region', 'object_id': 'tone_mid_1', 'text': 'mid', 'style': 'dashed', 'emphasis': 'soft',
                'points': [[0.2, 0.2], [0.8, 0.2], [0.8, 0.9], [0.2, 0.9]]},
              {'kind': 'tone_hole', 'object_id': 'tone_mid_1', 'text': 'mid', 'points': [[0.4, 0.4], [0.6, 0.4], [0.6, 0.6]]},
              {'kind': 'tone_region', 'object_id': 'tone_dark_1', 'text': 'dark', 'style': 'dashed', 'emphasis': 'focus',
                'points': [[0.3, 0.7], [0.5, 0.7], [0.5, 0.85]]},
            ],
            'chips': [
              {'text': 'en koyu', 'anchor': [0.3, 0.7], 'placement': 'above'},
            ],
            'tone_strip': true,
            'proximity_glow': true,
            'sequence': [
              {'items': [0], 'text': 'Işığın nereden geldiğini bul.'},
              {'items': [1, 2], 'text': 'Önce gölgede kalan her yeri 2B ile çok hafif tara.'},
              {'items': [3], 'text': 'Sonra en koyu yerlerin üstünden 6B ile ikinci kat geç.'},
              {'items': <int>[], 'text': 'Taranmayan yerlere dokunma.'},
            ],
          },
        ],
      },
    });
    await tester.pumpWidget(_host(l));
    await tester.pump(const Duration(milliseconds: 1500));
    expect(tester.takeException(), isNull);
    expect(find.text('en koyu'), findsOneWidget);
    await tester.tap(find.byKey(const Key('play_how')));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('1/4'), findsOneWidget);
    // Aşamalar sırayla gelir: küçük adımlarla ilerle (büyük zaman sıçraması yerine)
    for (var i = 0; i < 60 && find.text('2/4').evaluate().isEmpty; i++) {
      await tester.pump(const Duration(milliseconds: 250));
    }
    expect(find.text('2/4'), findsOneWidget);
    expect(tester.takeException(), isNull);
    for (var i = 0; i < 120 && find.text('Tekrar izle').evaluate().isEmpty; i++) {
      await tester.pump(const Duration(milliseconds: 250));
    }
    expect(tester.takeException(), isNull);
    expect(find.text('Tekrar izle'), findsOneWidget);
  });

  testWidgets('Durdur oynatmayı keser; sırası olmayan eski derste düğme yok', (tester) async {
    await tester.pumpWidget(_host(_lesson()));
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tap(find.byKey(const Key('play_how')));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.tap(find.byKey(const Key('play_how')));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Tekrar izle'), findsOneWidget);
    expect(find.text('1/2'), findsNothing);

    await tester.pumpWidget(_host(_lesson(withSequence: false)));
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.byKey(const Key('play_how')), findsNothing);
  });
}

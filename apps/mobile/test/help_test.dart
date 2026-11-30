import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:brushly/core/storage/local_store.dart';
import 'package:brushly/core/theme/app_theme.dart';
import 'package:brushly/features/help/data/help_api.dart';
import 'package:brushly/features/help/presentation/help_sheet.dart';
import 'package:brushly/features/lesson/data/lesson_models.dart';
import 'package:brushly/features/upload/data/upload_notice.dart';

/// Phase 9 "Yardım": öğretmene soru sor penceresi (sunucu yerine sahte cevap).
class _FakeHelpApi implements HelpApi {
  final asked = <String>[];
  final histories = <int>[];

  @override
  Future<HelpAnswer> ask({
    required Lesson lesson,
    required int stepIndex,
    required String question,
    required List<HelpTurn> history,
    required bool acknowledged,
  }) async {
    asked.add(question);
    histories.add(history.length);
    return const HelpAnswer(
      status: 'ok',
      answer: 'Burnu önce küçük bir üçgen gibi düşün.',
      tips: ['2H ile hafif bir üçgen çiz.', 'Alt kenarı yumuşat.'],
      objectId: 'obj_2',
    );
  }
}

Lesson _lesson() => Lesson.fromJson({
      'id': 'x',
      'title': 'Deneme',
      'image': {'width': 800, 'height': 600},
      'layers': <String, dynamic>{},
      'plan': {
        'level': 'intermediate',
        'technique': 'pencil',
        'language': 'tr',
        'steps': [
          {'index': 1, 'title': 'Yüzün yapısı', 'instruction': 'I', 'step_type': 'structure', 'guide_layer': 'none', 'tip': '', 'common_mistake': ''},
        ],
      },
      'overlay': {
        'steps': [
          {'step_index': 1, 'step_type': 'structure', 'items': <dynamic>[], 'chips': <dynamic>[]},
        ],
      },
      'objects': [
        {'id': 'obj_1', 'label': 'kedi', 'role': 'primary', 'box': [0.1, 0.1, 0.9, 0.9],
          'outline': [[0.2, 0.1], [0.8, 0.1], [0.9, 0.9], [0.1, 0.9]]},
        {'id': 'obj_2', 'label': 'burun', 'role': 'secondary', 'box': [0.45, 0.5, 0.55, 0.6], 'outline': null},
      ],
    });

Widget _host(_FakeHelpApi api, {bool acked = true}) {
  final store = MemoryLocalStore();
  if (acked) store.setString(StoreKeys.uploadAck, UploadAck.noticeVersion);
  return ProviderScope(
    overrides: [
      localStoreProvider.overrideWithValue(store),
      helpApiProvider.overrideWithValue(api),
    ],
    child: MaterialApp(
      home: Scaffold(
        body: Builder(
          builder: (context) => TextButton(
            onPressed: () => showHelpSheet(context, lesson: _lesson(), stepIndex: 0, assetDir: 'assets/demo/x'),
            child: const Text('Yardım'),
          ),
        ),
      ),
    ),
  );
}

void main() {
  setUp(() => BrushlyTheme.useGoogleFonts = false);

  testWidgets('Hazır soru ve yazılı soru gönderilir, cevap ve ipuçları görünür', (tester) async {
    final api = _FakeHelpApi();
    await tester.pumpWidget(_host(api));
    await tester.tap(find.text('Yardım'));
    await tester.pumpAndSettle();
    expect(find.text('Öğretmene sor'), findsOneWidget);
    expect(find.textContaining('ADIM 1'), findsOneWidget);

    await tester.tap(find.text(kQuickQuestions.first));
    await tester.pumpAndSettle();
    expect(api.asked, [kQuickQuestions.first]);
    expect(find.text('Burnu önce küçük bir üçgen gibi düşün.'), findsOneWidget);
    expect(find.text('2H ile hafif bir üçgen çiz.'), findsOneWidget);
    expect(find.text('BURAYA BAK · BURUN'), findsOneWidget); // yer dersten (nesne kutusu), AI kutusu değil

    await tester.enterText(find.byKey(const Key('help_input')), 'Gözler nereye gelir?');
    await tester.tap(find.byKey(const Key('help_send')));
    await tester.pumpAndSettle();
    expect(api.asked.last, 'Gözler nereye gelir?');
    expect(api.histories, [0, 1]); // ikinci soruda önceki soru-cevap da gider
    // Liste en alta kaydırılır: yeni cevap görünür (eski soru balonu ekranın üstünde kalabilir; liste yalnız görüneni çizer)
    expect(find.text('Burnu önce küçük bir üçgen gibi düşün.'), findsWidgets);

    await tester.tap(find.byKey(const Key('help_close')));
    await tester.pumpAndSettle();
    expect(find.text('Öğretmene sor'), findsNothing);
  });

  testWidgets('Uyarı onaylanmadıysa önce uyarı kartı gösterilir', (tester) async {
    final api = _FakeHelpApi();
    await tester.pumpWidget(_host(api, acked: false));
    await tester.tap(find.text('Yardım'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('help_input')), findsNothing);
    expect(api.asked, isEmpty);
  });

  test('Cevap ve ders nesneleri çözülür', () {
    final a = HelpAnswer.fromJson({'status': 'ok', 'answer': 'a', 'tips': ['t'], 'object_id': 'obj_2'});
    expect(a.ok, isTrue);
    expect(a.objectId, 'obj_2');
    final b = HelpAnswer.fromJson({'status': 'off_topic', 'answer': 'b', 'object_id': null});
    expect(b.ok, isFalse);
    expect(b.objectId, isNull);
    expect(b.tips, isEmpty);
    final l = _lesson();
    expect(l.objectById('obj_1')!.outline!.length, 4);
    expect(l.objectById('obj_2')!.outline, isNull);
    expect(l.objectById('obj_9'), isNull);
  });
}

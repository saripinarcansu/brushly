import 'package:flutter_test/flutter_test.dart';

import 'package:brushly/features/check/data/check_api.dart';
import 'package:brushly/features/lesson/data/lesson_models.dart';

void main() {
  test('"Çizimimi kontrol et" cevabı çözülür', () {
    final r = CheckResponse.fromJson({
      'check_id': 'abc',
      'paper_jpeg': 'AAEC',
      'result': {
        'status': 'ok',
        'summary': 'Emeğin belli oluyor.',
        'criteria': [
          {'criterion': 'proportion', 'rating': 'good', 'comment': 'Oranlar iyi.'},
          {'criterion': 'edges', 'rating': 'developing', 'comment': 'Hat kesik.'},
          {'criterion': 'values', 'rating': 'work_on', 'comment': 'Gölgeler açık.'},
        ],
        'strengths': ['Yerleşim güzel.'],
        'improvements': [
          {'text': 'Gölgeyi koyulaştır.', 'box': [0.5, 0.55, 0.9, 0.9]},
          {'text': 'Hattı bağla.', 'box': null},
        ],
        'next_step': 'Tonlamaya çalış.',
        'findings': [
          {'key': 'aspect_wide', 'text': 'Çizimin yaklaşık %20 daha geniş.'}
        ],
      },
    });
    expect(r.paperJpeg, [0, 1, 2]);
    expect(r.result.ok, isTrue);
    expect(r.result.criteria.map((c) => c.rating), ['good', 'developing', 'work_on']);
    expect(r.result.improvements.first.box, [0.5, 0.55, 0.9, 0.9]);
    expect(r.result.improvements.last.box, isNull);
    expect(r.result.findings.single, contains('%20'));
  });

  test('Ders özne bilgisi (subject) okunur; eski derslerde boş', () {
    Map<String, dynamic> base() => {
          'id': 'x',
          'image': {'width': 10, 'height': 10},
          'layers': <String, dynamic>{},
          'plan': {'level': 'intermediate', 'technique': 'pencil', 'language': 'tr', 'steps': <dynamic>[]},
          'overlay': {'steps': <dynamic>[]},
        };
    final old = Lesson.fromJson(base());
    expect(old.subjectBox, isNull);
    final l = Lesson.fromJson({
      ...base(),
      'subject': {'box': [0.1, 0.2, 0.8, 0.9], 'summary': 'a tabby cat', 'image_type': 'animal'},
    });
    expect(l.subjectBox, [0.1, 0.2, 0.8, 0.9]);
    expect(l.subjectSummary, 'a tabby cat');
  });
}

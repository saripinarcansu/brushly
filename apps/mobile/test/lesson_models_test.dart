import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

import 'package:brushly/features/lesson/data/lesson_models.dart';

void main() {
  test('lesson.json çözülür; boş alanlar ve bilinmeyen ögeler çökertmez', () {
    final raw = jsonEncode({
      'id': 'x',
      'title': 'Deneme',
      'image': {'width': 800, 'height': 600},
      'layers': {'photo': 'photo.jpg'},
      'plan': {
        'level': 'intermediate',
        'technique': 'pencil',
        'language': 'tr',
        'summary': 's',
        'steps': [
          {'index': 1, 'title': 'T', 'instruction': 'I', 'step_type': 'contour', 'guide_layer': 'lineart_main', 'tip': '', 'common_mistake': ''},
        ],
      },
      'overlay': {
        'steps': [
          {
            'step_index': 1,
            'step_type': 'contour',
            'items': [
              {'kind': 'contour_trace', 'emphasis': 'focus', 'points': [[0.1, 0.2], [0.3, 0.4]]},
              {'kind': 'gelecekte_eklenecek_tur'},
            ],
            'chips': [
              {'text': 'buradan başla', 'anchor': [0.1, 0.2], 'placement': 'above'},
            ],
            'dim_outside': null,
            'tone_strip': false,
            'proximity_glow': true,
          },
        ],
      },
    });
    final l = Lesson.fromJson(jsonDecode(raw) as Map<String, dynamic>);
    expect(l.aspect, closeTo(800 / 600, 1e-9));
    expect(l.steps.single.stepType, 'contour');
    final it = l.overlays.single.items.first;
    expect(it.focus, isTrue);
    expect(it.points!.length, 2);
    expect(l.overlays.single.items.last.kind, 'gelecekte_eklenecek_tur');
    expect(l.overlays.single.chips.single.placement, 'above');
    expect(l.overlays.single.dimOutside, isNull);
    expect(l.tools, isEmpty); // eski derslerde malzeme rehberi yok
    expect(l.toolAt(0), isNull);
  });

  test('malzeme rehberi (tools) çözülür', () {
    final l = Lesson.fromJson({
      'id': 'x',
      'image': {'width': 10, 'height': 10},
      'layers': <String, dynamic>{},
      'plan': {
        'level': 'intermediate',
        'technique': 'pencil',
        'language': 'tr',
        'materials': ['eski liste'],
        'steps': [
          {'index': 1, 'step_type': 'proportion'},
          {'index': 2, 'step_type': 'value'},
        ],
      },
      'overlay': {'steps': <dynamic>[]},
      'tools': {
        'materials': ['Kurşun kalemler: 2H, 2B, 8B', 'Silgi'],
        'steps': [
          {'step_index': 1, 'pencil': '2H', 'pressure': 'very_light', 'note': 'n', 'tones': <dynamic>[]},
          {
            'step_index': 2,
            'pencil': '2B',
            'pressure': 'medium',
            'note': 'n',
            'tones': [
              {'tone': 'light', 'pencil': null},
              {'tone': 'mid', 'pencil': '2B'},
              {'tone': 'dark', 'pencil': '8B'},
            ],
          },
        ],
      },
    });
    expect(l.materials.first, startsWith('Kurşun kalemler'));
    expect(l.toolAt(0)!.pencil, '2H');
    expect(l.toolAt(1)!.tones['dark'], '8B');
    expect(l.toolAt(1)!.tones['light'], isNull);
    expect(l.toolAt(5), isNull);
  });
}

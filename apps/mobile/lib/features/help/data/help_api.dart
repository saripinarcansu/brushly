import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api.dart';
import '../../check/data/check_api.dart';
import '../../lesson/data/lesson_models.dart';

/// Sunucunun "Yardım" cevabı (backend app/ai/schemas/help.py `HelpResult`).
class HelpAnswer {
  const HelpAnswer({required this.status, required this.answer, this.tips = const [], this.objectId});

  final String status; // ok | off_topic
  final String answer;
  final List<String> tips;
  final String? objectId; // "buraya bak": dersin nesnelerinden biri (Lesson.objects); yeri ve dış hattı dersten

  bool get ok => status == 'ok';

  factory HelpAnswer.fromJson(Map<String, dynamic> j) => HelpAnswer(
        status: j['status'] as String? ?? 'ok',
        answer: j['answer'] as String? ?? '',
        tips: [for (final t in (j['tips'] as List? ?? const [])) t as String],
        objectId: j['object_id'] as String?,
      );
}

/// Bir soru ve (gelince) cevabı ya da hata mesajı.
class HelpTurn {
  HelpTurn(this.question);

  final String question;
  HelpAnswer? answer;
  String? error;
}

class HelpApi {
  HelpApi(this._dio, this._check);

  final Dio _dio;
  final CheckApi _check;
  final _refCache = <String, List<int>>{}; // referans görsel her soruda yeniden okunmasın

  Future<List<int>?> _reference(Lesson lesson) async {
    final cached = _refCache[lesson.id];
    if (cached != null) return cached;
    try {
      final bytes = await _check.referenceBytes(lesson);
      _refCache[lesson.id] = bytes;
      return bytes;
    } catch (_) {
      return null; // görsel okunamazsa soru yine gider (kutu gelmez)
    }
  }

  Future<HelpAnswer> ask({
    required Lesson lesson,
    required int stepIndex,
    required String question,
    required List<HelpTurn> history,
    required bool acknowledged,
  }) async {
    final s = lesson.steps[stepIndex];
    final ref = await _reference(lesson);
    final form = FormData.fromMap({
      'question': question,
      'lesson_id': lesson.id,
      'acknowledged': acknowledged.toString(),
      'step': jsonEncode({
        'index': s.index,
        'title': s.title,
        'instruction': s.instruction,
        'step_type': s.stepType,
        'tip': s.tip,
        'common_mistake': s.commonMistake,
      }),
      'title': lesson.title,
      'level': lesson.level,
      'technique': lesson.technique,
      'language': lesson.language,
      'subject': jsonEncode({'summary': lesson.subjectSummary}),
      'objects': jsonEncode([
        for (final o in lesson.objects) {'id': o.id, 'label': o.label, 'role': o.role},
      ]),
      'history': jsonEncode([
        for (final t in history)
          if (t.answer != null) {'q': t.question, 'a': t.answer!.answer},
      ]),
      if (ref != null) 'reference': MultipartFile.fromBytes(ref, filename: 'photo.jpg'),
    });
    final r = await _dio.post<Map<String, dynamic>>('/help',
        data: form, options: Options(receiveTimeout: const Duration(seconds: 90)));
    return HelpAnswer.fromJson(r.data!['result'] as Map<String, dynamic>);
  }
}

final helpApiProvider = Provider<HelpApi>((ref) => HelpApi(ref.watch(dioProvider), ref.watch(checkApiProvider)));

import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api.dart';
import 'lesson_models.dart';

/// Sunucunun ürettiği derslerin kimliği "u_" ile başlar (backend app/lessons/pipeline.py).
bool isServerLesson(String id) => id.startsWith('u_');

/// Ders kaynağı: örnek dersler uygulamanın içinden (`assets/demo/<id>/`), yüklenen görsellerden
/// üretilen dersler sunucudan (`GET /lessons/<id>`). İkisi de AYNI lesson.json biçimidir.
class LessonRepository {
  const LessonRepository(this._dio);

  final Dio _dio;

  /// Katman görsellerinin bulunduğu yer (asset klasörü ya da sunucu adresi).
  String assetDir(String id) => isServerLesson(id) ? '$kApiBase/lessons/$id/files' : 'assets/demo/$id';

  Future<Lesson> load(String id) async {
    if (isServerLesson(id)) {
      final r = await _dio.get<Map<String, dynamic>>('/lessons/$id');
      return Lesson.fromJson(r.data!);
    }
    final raw = await rootBundle.loadString('${assetDir(id)}/lesson.json');
    return Lesson.fromJson(jsonDecode(raw) as Map<String, dynamic>);
  }
}

final lessonRepositoryProvider = Provider<LessonRepository>((ref) => LessonRepository(ref.watch(dioProvider)));

final lessonProvider = FutureProvider.family<Lesson, String>((ref, id) {
  return ref.watch(lessonRepositoryProvider).load(id);
});

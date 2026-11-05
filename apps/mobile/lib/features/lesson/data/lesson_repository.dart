import 'dart:convert';

import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'lesson_models.dart';

/// Ders kaynağı. ŞİMDİLİK uygulama içindeki örnek dersleri (`assets/demo/<id>/`) okur.
/// Phase 3'te aynı arayüzle sunucudan (dio) okuyan bir sürüm gelecek; ekranlar değişmeyecek.
class LessonRepository {
  const LessonRepository();

  String assetDir(String id) => 'assets/demo/$id';

  Future<Lesson> load(String id) async {
    final raw = await rootBundle.loadString('${assetDir(id)}/lesson.json');
    return Lesson.fromJson(jsonDecode(raw) as Map<String, dynamic>);
  }
}

final lessonRepositoryProvider = Provider<LessonRepository>((ref) => const LessonRepository());

final lessonProvider = FutureProvider.family<Lesson, String>((ref, id) {
  return ref.watch(lessonRepositoryProvider).load(id);
});

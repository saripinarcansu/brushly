import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api.dart';

/// Ders üretme işinin durumu (sunucu `GET /jobs/{id}`).
class JobStatus {
  const JobStatus({required this.jobId, required this.status, required this.message, this.lessonId});

  final String jobId;
  final String status; // queued | analyzing | planning | guides | done | failed
  final String message; // sunucunun Türkçe açıklaması (hata durumunda hatanın kendisi)
  final String? lessonId;

  bool get done => status == 'done';
  bool get failed => status == 'failed';

  factory JobStatus.fromJson(Map<String, dynamic> j) => JobStatus(
        jobId: j['job_id'] as String,
        status: j['status'] as String,
        message: j['message'] as String? ?? '',
        lessonId: j['lesson_id'] as String?,
      );
}

/// Sunucudaki bir dersin kısa özeti (`GET /lessons`).
class ServerLessonSummary {
  const ServerLessonSummary({required this.id, required this.title, required this.level, required this.technique, required this.steps});

  final String id, title, level, technique;
  final int steps;

  factory ServerLessonSummary.fromJson(Map<String, dynamic> j) => ServerLessonSummary(
        id: j['id'] as String,
        title: j['title'] as String? ?? '',
        level: j['level'] as String? ?? '',
        technique: j['technique'] as String? ?? '',
        steps: (j['steps'] as num?)?.toInt() ?? 0,
      );
}

/// Sunucudan ders üretme / izleme / listeleme.
class LessonApi {
  const LessonApi(this._dio);

  final Dio _dio;

  Future<JobStatus> createLesson({
    required List<int> bytes,
    required String filename,
    required bool acknowledged,
    required String level,
    required String technique,
    String language = 'tr',
    String? title,
  }) async {
    final form = FormData.fromMap({
      'image': MultipartFile.fromBytes(bytes, filename: filename),
      'acknowledged': acknowledged.toString(),
      'level': level,
      'technique': technique,
      'language': language,
      if (title != null && title.trim().isNotEmpty) 'title': title.trim(),
    });
    final r = await _dio.post<Map<String, dynamic>>('/lessons', data: form);
    return JobStatus.fromJson(r.data!);
  }

  Future<JobStatus> job(String jobId) async {
    final r = await _dio.get<Map<String, dynamic>>('/jobs/$jobId');
    return JobStatus.fromJson(r.data!);
  }

  Future<List<ServerLessonSummary>> lessons() async {
    final r = await _dio.get<Map<String, dynamic>>('/lessons');
    return [for (final j in (r.data!['lessons'] as List)) ServerLessonSummary.fromJson(j as Map<String, dynamic>)];
  }
}

final lessonApiProvider = Provider<LessonApi>((ref) => LessonApi(ref.watch(dioProvider)));

/// Kütüphanedeki "Senin derslerin". Sunucu kapalıysa hata durumuna düşer (ekran sade bir not gösterir).
final serverLessonsProvider = FutureProvider<List<ServerLessonSummary>>((ref) => ref.watch(lessonApiProvider).lessons());

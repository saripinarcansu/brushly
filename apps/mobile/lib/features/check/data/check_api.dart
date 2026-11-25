import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api.dart';
import '../../lesson/data/lesson_models.dart';
import '../../lesson/data/lesson_repository.dart';

/// Bir ölçüt (oran / kenarlar / ışık-gölge) için değerlendirme.
class CheckCriterion {
  const CheckCriterion({required this.criterion, required this.rating, required this.comment});

  final String criterion; // proportion | edges | values
  final String rating; // good | developing | work_on
  final String comment;

  factory CheckCriterion.fromJson(Map<String, dynamic> j) => CheckCriterion(
        criterion: j['criterion'] as String,
        rating: j['rating'] as String,
        comment: j['comment'] as String? ?? '',
      );
}

class CheckImprovement {
  const CheckImprovement({required this.text, this.box});

  final String text;
  final List<double>? box; // [x0,y0,x1,y1] 0..1, düzleştirilmiş kâğıt görselinde

  factory CheckImprovement.fromJson(Map<String, dynamic> j) {
    final b = j['box'] as List?;
    return CheckImprovement(
      text: j['text'] as String? ?? '',
      box: b != null && b.length == 4 ? [for (final v in b) (v as num).toDouble()] : null,
    );
  }
}

/// Sunucunun "Çizimimi kontrol et" sonucu (backend app/ai/schemas/check.py `CheckResult`).
class CheckResult {
  const CheckResult({
    required this.status,
    required this.summary,
    required this.criteria,
    required this.strengths,
    required this.improvements,
    required this.nextStep,
    required this.findings,
  });

  final String status; // ok | not_drawing | other_subject
  final String summary, nextStep;
  final List<CheckCriterion> criteria;
  final List<String> strengths;
  final List<CheckImprovement> improvements;
  final List<String> findings; // kodun ölçtüğü belirgin farklar ("Çizimin yaklaşık %20 daha geniş.")

  bool get ok => status == 'ok';

  factory CheckResult.fromJson(Map<String, dynamic> j) => CheckResult(
        status: j['status'] as String? ?? 'ok',
        summary: j['summary'] as String? ?? '',
        nextStep: j['next_step'] as String? ?? '',
        criteria: [for (final c in (j['criteria'] as List? ?? const [])) CheckCriterion.fromJson(c as Map<String, dynamic>)],
        strengths: [for (final s in (j['strengths'] as List? ?? const [])) s as String],
        improvements: [
          for (final i in (j['improvements'] as List? ?? const [])) CheckImprovement.fromJson(i as Map<String, dynamic>)
        ],
        findings: [for (final f in (j['findings'] as List? ?? const [])) (f as Map)['text'] as String],
      );
}

class CheckResponse {
  const CheckResponse({required this.result, required this.paperJpeg});

  final CheckResult result;
  final Uint8List paperJpeg; // sunucunun düzleştirdiği kâğıt görseli (saklanmaz, yalnız gösterilir)

  factory CheckResponse.fromJson(Map<String, dynamic> j) => CheckResponse(
        result: CheckResult.fromJson(j['result'] as Map<String, dynamic>),
        paperJpeg: base64Decode(j['paper_jpeg'] as String? ?? ''),
      );
}

class CheckApi {
  const CheckApi(this._dio, this._repo);

  final Dio _dio;
  final LessonRepository _repo;

  /// Dersin referans görseli: örnek derslerde uygulamanın içinden, sunucu derslerinde sunucudan.
  Future<List<int>> referenceBytes(Lesson lesson) async {
    final path = '${_repo.assetDir(lesson.id)}/${lesson.layers['photo'] ?? 'photo.jpg'}';
    if (path.startsWith('http')) {
      final r = await _dio.get<List<int>>(path, options: Options(responseType: ResponseType.bytes));
      return r.data!;
    }
    final data = await rootBundle.load(path);
    return data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes);
  }

  Future<CheckResponse> check({
    required Lesson lesson,
    required List<int> drawing,
    required String drawingName,
    required bool acknowledged,
  }) async {
    final reference = await referenceBytes(lesson);
    final form = FormData.fromMap({
      'drawing': MultipartFile.fromBytes(drawing, filename: drawingName),
      'reference': MultipartFile.fromBytes(reference, filename: 'photo.jpg'),
      'lesson_id': lesson.id,
      'acknowledged': acknowledged.toString(),
      'title': lesson.title,
      'level': lesson.level,
      'technique': lesson.technique,
      'language': lesson.language,
      'subject': jsonEncode({'box': lesson.subjectBox, 'summary': lesson.subjectSummary}),
    });
    final r = await _dio.post<Map<String, dynamic>>('/checks', data: form,
        options: Options(receiveTimeout: const Duration(seconds: 120)));
    return CheckResponse.fromJson(r.data!);
  }
}

final checkApiProvider = Provider<CheckApi>((ref) => CheckApi(ref.watch(dioProvider), ref.watch(lessonRepositoryProvider)));

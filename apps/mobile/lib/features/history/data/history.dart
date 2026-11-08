import 'dart:math' as math;

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/storage/local_store.dart';

/// Açılan bir dersin ilerlemesi.
class LessonVisit {
  const LessonVisit({
    required this.id,
    required this.title,
    required this.lastStep,
    required this.maxStep,
    required this.total,
    required this.at,
  });

  final String id, title;
  final int lastStep; // en son bakılan adım (0'dan başlar)
  final int maxStep; // ulaşılan en ileri adım (0'dan başlar)
  final int total;
  final DateTime at;

  bool get reachedEnd => maxStep >= total - 1;

  Map<String, Object> toJson() =>
      {'id': id, 'title': title, 'last': lastStep, 'max': maxStep, 'total': total, 'at': at.toIso8601String()};

  static LessonVisit? fromJson(Object? j) {
    if (j is! Map) return null;
    try {
      return LessonVisit(
        id: j['id'] as String,
        title: j['title'] as String,
        lastStep: (j['last'] as num).toInt(),
        maxStep: (j['max'] as num).toInt(),
        total: (j['total'] as num).toInt(),
        at: DateTime.parse(j['at'] as String),
      );
    } catch (_) {
      return null; // bozuk kayıt: atla
    }
  }
}

/// Ders geçmişi (en yeni en üstte). Cihazda saklanır: uygulama kapanınca da kalır (en çok 50 ders).
/// Not: şimdilik yalnız bu cihazda; başka cihazla eşitleme gerçek hesapla gelecek (STATE 10).
class LessonHistory extends Notifier<List<LessonVisit>> {
  static const maxItems = 50;

  @override
  List<LessonVisit> build() {
    final raw = ref.watch(localStoreProvider).getJson(StoreKeys.history);
    if (raw is! List) return const [];
    return raw.map(LessonVisit.fromJson).whereType<LessonVisit>().toList();
  }

  void _save() => ref.read(localStoreProvider).setJson(StoreKeys.history, [for (final v in state) v.toJson()]);

  void visit({required String id, required String title, required int step, required int total, DateTime? now}) {
    LessonVisit? old;
    for (final x in state) {
      if (x.id == id) old = x;
    }
    final v = LessonVisit(
      id: id,
      title: title,
      lastStep: step,
      maxStep: math.max(step, old?.maxStep ?? 0),
      total: total,
      at: now ?? DateTime.now(),
    );
    state = [v, ...state.where((x) => x.id != id)].take(maxItems).toList();
    _save();
  }

  void clear() {
    state = const [];
    _save();
  }
}

final historyProvider = NotifierProvider<LessonHistory, List<LessonVisit>>(LessonHistory.new);

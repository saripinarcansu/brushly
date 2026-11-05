import 'dart:math' as math;

import 'package:flutter_riverpod/flutter_riverpod.dart';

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
}

/// Ders geçmişi (en yeni en üstte). ŞİMDİLİK yalnız uygulama açıkken hatırlanır;
/// kalıcı saklama Phase 3'te (hesap + sunucu).
class LessonHistory extends Notifier<List<LessonVisit>> {
  @override
  List<LessonVisit> build() => const [];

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
    state = [v, ...state.where((x) => x.id != id)];
  }

  void clear() => state = const [];
}

final historyProvider = NotifierProvider<LessonHistory, List<LessonVisit>>(LessonHistory.new);

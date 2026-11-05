import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/tab_bar.dart';
import '../../../core/widgets/tab_page.dart';
import '../../lesson/data/lesson_repository.dart';
import '../data/history.dart';

/// Geçmiş: açtığın dersler ve nerede kaldığın.
class HistoryPage extends ConsumerWidget {
  const HistoryPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final visits = ref.watch(historyProvider);
    return TabPage(
      tab: BrushlyTab.history,
      kicker: visits.isEmpty ? 'BU OTURUM' : '${visits.length} DERS · BU OTURUM',
      title: 'Geçmiş',
      child: visits.isEmpty
          ? ListView(children: [
              EmptyCard(
                icon: Icons.history_rounded,
                title: 'Henüz ders açmadın',
                text: 'Bir derse başladığında burada görünür; kaldığın adımdan devam edebilirsin.',
                action: CtaButton(label: 'Kütüphaneye git', onPressed: () => context.go('/library')),
              ),
            ])
          : ListView.separated(
              itemCount: visits.length + 1,
              separatorBuilder: (_, _) => const SizedBox(height: 12),
              itemBuilder: (_, i) => i < visits.length
                  ? _VisitTile(visit: visits[i])
                  : Text(
                      'Geçmiş şimdilik yalnız uygulama açıkken saklanır.',
                      textAlign: TextAlign.center,
                      style: BrushlyTheme.mono(size: 10, color: BrushlyColors.ivory, spacing: .6),
                    ),
            ),
    );
  }
}

String _when(DateTime t) {
  final now = DateTime.now();
  String two(int n) => n.toString().padLeft(2, '0');
  final clock = '${two(t.hour)}:${two(t.minute)}';
  if (now.difference(t).inMinutes < 1) return 'az önce';
  if (t.year == now.year && t.month == now.month && t.day == now.day) return 'bugün $clock';
  return '${two(t.day)}.${two(t.month)} $clock';
}

class _VisitTile extends ConsumerWidget {
  const _VisitTile({required this.visit});

  final LessonVisit visit;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final v = visit;
    final dir = ref.read(lessonRepositoryProvider).assetDir(v.id);
    final done = v.reachedEnd;
    return GlassPanel(
      padding: const EdgeInsets.all(12),
      child: Row(children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(16),
          child: Image.asset(
            '$dir/photo.jpg',
            width: 72,
            height: 72,
            fit: BoxFit.cover,
            errorBuilder: (_, _, _) => const SizedBox(width: 72, height: 72, child: ColoredBox(color: BrushlyColors.lavender)),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(_when(v.at).toUpperCase(), style: BrushlyTheme.mono(size: 10, spacing: 1.4)),
              const SizedBox(height: 2),
              Text(v.title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
              const SizedBox(height: 8),
              ClipRRect(
                borderRadius: BorderRadius.circular(3),
                child: LinearProgressIndicator(
                  value: (v.maxStep + 1) / v.total,
                  minHeight: 5,
                  backgroundColor: const Color(0x80FFFFFF),
                  valueColor: const AlwaysStoppedAnimation(BrushlyColors.amber),
                ),
              ),
              const SizedBox(height: 6),
              Text(done ? 'Tamamlandı · ${v.total} / ${v.total}' : 'Adım ${v.lastStep + 1} / ${v.total}',
                  style: const TextStyle(fontSize: 13, color: BrushlyColors.ink2)),
            ],
          ),
        ),
        const SizedBox(width: 8),
        IconButton(
          tooltip: done ? 'Baştan çiz' : 'Devam et',
          onPressed: () => context.push(done ? '/lesson/${v.id}' : '/lesson/${v.id}?adim=${v.lastStep + 1}'),
          icon: Icon(done ? Icons.replay_rounded : Icons.play_arrow_rounded, color: BrushlyColors.ink),
        ),
      ]),
    );
  }
}

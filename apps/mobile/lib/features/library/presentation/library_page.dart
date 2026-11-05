import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/tab_bar.dart';
import '../../../core/widgets/tab_page.dart';
import '../../lesson/data/lesson_repository.dart';
import '../data/catalog.dart';

/// Kütüphane: hazır dersler + tür filtresi.
class LibraryPage extends StatefulWidget {
  const LibraryPage({super.key});

  @override
  State<LibraryPage> createState() => _LibraryPageState();
}

class _LibraryPageState extends State<LibraryPage> {
  String _filter = 'Tümü';

  @override
  Widget build(BuildContext context) {
    final items = demoCatalog.where((e) => _filter == 'Tümü' || e.category == _filter).toList();
    return TabPage(
      tab: BrushlyTab.library,
      kicker: '${demoCatalog.length} ÖRNEK DERS',
      title: 'Kütüphane',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Az sayıda filtre var: hepsi baştan oluşturulsun (ListView ekran dışındakileri hiç oluşturmaz).
          SizedBox(
            height: 40,
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(children: [
                for (final c in libraryCategories)
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: _FilterChip(label: c, active: c == _filter, onTap: () => setState(() => _filter = c)),
                  ),
              ]),
            ),
          ),
          const SizedBox(height: 12),
          Expanded(
            child: items.isEmpty
                ? ListView(children: [
                    EmptyCard(
                      icon: Icons.auto_awesome_outlined,
                      title: '$_filter dersleri yakında',
                      text: 'Bu türde henüz örnek ders yok. Şimdilik diğer derslerle başlayabilir ya da kendi görselini yükleyebilirsin.',
                      action: TextButton(
                        onPressed: () => setState(() => _filter = 'Tümü'),
                        child: const Text('Tüm dersleri göster', style: TextStyle(color: BrushlyColors.ink, fontWeight: FontWeight.w600)),
                      ),
                    ),
                  ])
                : ListView.separated(
                    itemCount: items.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 12),
                    itemBuilder: (_, i) => _LessonTile(entry: items[i]),
                  ),
          ),
        ],
      ),
    );
  }
}

class _FilterChip extends StatelessWidget {
  const _FilterChip({required this.label, required this.active, required this.onTap});

  final String label;
  final bool active;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        padding: const EdgeInsets.symmetric(horizontal: 16),
        alignment: Alignment.center,
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(BrushlyRadii.pill),
          color: active ? null : const Color(0x8CFFFFFF),
          gradient: active
              ? const LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [BrushlyColors.ctaTop, BrushlyColors.ctaMid, BrushlyColors.ctaBottom],
                )
              : null,
          border: Border.all(color: const Color(0xB3FFFFFF)),
        ),
        child: Text(label,
            style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w600,
                color: active ? BrushlyColors.ctaText : BrushlyColors.ink2)),
      ),
    );
  }
}

/// Bir ders kartı. Başlık, adım sayısı, seviye ve teknik dersin kendi dosyasından okunur.
class _LessonTile extends ConsumerWidget {
  const _LessonTile({required this.entry});

  final CatalogEntry entry;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final lesson = ref.watch(lessonProvider(entry.id));
    final dir = ref.read(lessonRepositoryProvider).assetDir(entry.id);
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: lesson.hasValue ? () => context.push('/lesson/${entry.id}') : null,
      child: GlassPanel(
        padding: const EdgeInsets.all(12),
        child: Row(children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(16),
            child: Image.asset(
              '$dir/photo.jpg',
              width: 92,
              height: 92,
              fit: BoxFit.cover,
              errorBuilder: (_, _, _) => const SizedBox(width: 92, height: 92, child: ColoredBox(color: BrushlyColors.lavender)),
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: lesson.when(
              loading: () => const Text('Yükleniyor…', style: TextStyle(color: BrushlyColors.inkMuted)),
              error: (_, _) => const Text('Ders açılamadı', style: TextStyle(color: BrushlyColors.inkMuted)),
              data: (l) => Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(entry.category.toUpperCase(), style: BrushlyTheme.mono(size: 10, spacing: 1.6)),
                  const SizedBox(height: 3),
                  Text(l.title,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
                  const SizedBox(height: 8),
                  Wrap(spacing: 6, runSpacing: 6, children: [
                    GlassPill(label: levelTr[l.level] ?? l.level),
                    GlassPill(label: '${l.steps.length} adım'),
                    GlassPill(label: techniqueTr[l.technique] ?? l.technique),
                  ]),
                ],
              ),
            ),
          ),
          const Icon(Icons.chevron_right_rounded, color: BrushlyColors.inkMuted),
        ]),
      ),
    );
  }
}

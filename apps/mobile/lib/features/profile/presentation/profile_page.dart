import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/tab_bar.dart';
import '../../../core/widgets/tab_page.dart';
import '../../history/data/history.dart';
import '../../library/data/catalog.dart';
import '../data/profile_settings.dart';

/// Profil: kullanıcı kartı + ders tercihleri (seviye, teknik) + malzemeler (yakında) + uygulama bilgisi.
class ProfilePage extends ConsumerWidget {
  const ProfilePage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final p = ref.watch(profileProvider);
    final visits = ref.watch(historyProvider);
    final done = visits.where((v) => v.reachedEnd).length;
    final notifier = ref.read(profileProvider.notifier);
    return TabPage(
      tab: BrushlyTab.profile,
      kicker: 'HESAP',
      title: 'Profil',
      child: ListView(children: [
        GlassPanel(
          padding: const EdgeInsets.all(16),
          child: Row(children: [
            Container(
              width: 56,
              height: 56,
              alignment: Alignment.center,
              decoration: const BoxDecoration(
                shape: BoxShape.circle,
                gradient: LinearGradient(
                    colors: [BrushlyColors.ctaTop, BrushlyColors.ctaBottom], begin: Alignment.topLeft, end: Alignment.bottomRight),
              ),
              child: const Text('C', style: TextStyle(fontSize: 24, fontWeight: FontWeight.w700, color: BrushlyColors.ctaText)),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Text('Cansu', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
                const SizedBox(height: 2),
                Text('${visits.length} ders açıldı · $done tamamlandı',
                    maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13, color: BrushlyColors.ink2)),
              ]),
            ),
            const GlassPill(
              label: '5 gün',
              filled: true,
              leading: Icon(Icons.local_fire_department_rounded, size: 16, color: BrushlyColors.amber),
            ),
          ]),
        ),
        const SizedBox(height: 12),
        _Section(
          title: 'Seviyen',
          note: 'Yeni derslerde ${levelSteps[p.level]} adım olur.',
          child: Wrap(spacing: 8, runSpacing: 8, children: [
            for (final l in levelSteps.keys)
              _Choice(label: levelTr[l]!, active: p.level == l, onTap: () => notifier.setLevel(l)),
          ]),
        ),
        const SizedBox(height: 12),
        _Section(
          title: 'Neyle çizmeyi seversin?',
          note: 'Yağlı boya ve akrilik, malzeme rehberiyle birlikte gelecek.',
          child: Wrap(spacing: 8, runSpacing: 8, children: [
            for (final t in readyTechniques)
              _Choice(label: techniqueTr[t]!, active: p.technique == t, onTap: () => notifier.setTechnique(t)),
            for (final t in comingTechniques) _Choice(label: techniqueTr[t]!, active: false, soon: true, onTap: null),
          ]),
        ),
        const SizedBox(height: 12),
        _Section(
          title: 'Elindeki malzemeler',
          note: 'Yakında: hangi kalemlerin, boyaların ve fırçaların olduğunu seçeceksin; dersler buna göre '
              '"bu adımda 4B kullan" ya da "beyazla biraz sarıyı karıştır" diye yol gösterecek.',
          child: const Row(children: [
            Icon(Icons.edit_outlined, color: BrushlyColors.periwinkle),
            SizedBox(width: 8),
            Icon(Icons.brush_outlined, color: BrushlyColors.periwinkle),
            SizedBox(width: 8),
            Icon(Icons.palette_outlined, color: BrushlyColors.periwinkle),
          ]),
        ),
        const SizedBox(height: 12),
        Center(
          child: Text('Brushly 0.1 · Deneme sürümü · Tercihler şimdilik bu oturumda saklanır',
              textAlign: TextAlign.center, style: BrushlyTheme.mono(size: 10, color: BrushlyColors.ivory, spacing: .6)),
        ),
      ]),
    );
  }
}

class _Section extends StatelessWidget {
  const _Section({required this.title, required this.note, required this.child});

  final String title, note;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 16),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(title, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
        const SizedBox(height: 4),
        Text(note, style: const TextStyle(fontSize: 13, height: 1.4, color: BrushlyColors.inkMuted)),
        const SizedBox(height: 12),
        child,
      ]),
    );
  }
}

class _Choice extends StatelessWidget {
  const _Choice({required this.label, required this.active, required this.onTap, this.soon = false});

  final String label;
  final bool active, soon;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      selected: active,
      enabled: onTap != null,
      child: GestureDetector(
        onTap: onTap,
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 200),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(BrushlyRadii.pill),
            color: active ? null : (soon ? const Color(0x33FFFFFF) : const Color(0x8CFFFFFF)),
            gradient: active
                ? const LinearGradient(
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                    colors: [BrushlyColors.ctaTop, BrushlyColors.ctaMid, BrushlyColors.ctaBottom],
                  )
                : null,
            border: Border.all(color: const Color(0xB3FFFFFF)),
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            if (active) ...[const Icon(Icons.check_rounded, size: 16, color: BrushlyColors.ctaText), const SizedBox(width: 4)],
            Text(label,
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: active ? BrushlyColors.ctaText : (soon ? BrushlyColors.inkMuted : BrushlyColors.ink2),
                )),
            if (soon) ...[const SizedBox(width: 6), Text('yakında', style: BrushlyTheme.mono(size: 9, spacing: .5))],
          ]),
        ),
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../theme/tokens.dart';
import 'glass.dart';

/// Alt sekme çubuğu (Ana, Kütüphane, Geçmiş, Profil). Etkin sekme sarı degrade hap.
enum BrushlyTab {
  home('/', Icons.home_outlined, 'Ana'),
  library('/library', Icons.grid_view_rounded, 'Kütüphane'),
  history('/history', Icons.history_rounded, 'Geçmiş'),
  profile('/profile', Icons.person_outline_rounded, 'Profil');

  const BrushlyTab(this.route, this.icon, this.label);

  final String route;
  final IconData icon;
  final String label;
}

class BrushlyTabBar extends StatelessWidget {
  const BrushlyTabBar({super.key, required this.current});

  final BrushlyTab current;

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      radius: BrushlyRadii.bottomBar,
      padding: const EdgeInsets.all(8),
      child: Row(children: [
        for (final t in BrushlyTab.values) Expanded(child: _TabButton(tab: t, active: t == current)),
      ]),
    );
  }
}

class _TabButton extends StatelessWidget {
  const _TabButton({required this.tab, required this.active});

  final BrushlyTab tab;
  final bool active;

  @override
  Widget build(BuildContext context) {
    final color = active ? BrushlyColors.ctaText : BrushlyColors.inkMuted;
    return Semantics(
      button: true,
      selected: active,
      label: tab.label,
      child: GestureDetector(
        key: Key('tab_${tab.name}'),
        behavior: HitTestBehavior.opaque,
        onTap: active ? null : () => context.go(tab.route),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 220),
          padding: const EdgeInsets.symmetric(vertical: 8),
          decoration: active
              ? BoxDecoration(
                  borderRadius: BorderRadius.circular(BrushlyRadii.pill),
                  gradient: const LinearGradient(
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                    colors: [BrushlyColors.ctaTop, BrushlyColors.ctaMid, BrushlyColors.ctaBottom],
                  ),
                )
              : null,
          child: Column(children: [
            Icon(tab.icon, size: 24, color: color),
            const SizedBox(height: 2),
            Text(tab.label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(fontSize: 12, color: color, fontWeight: FontWeight.w500)),
          ]),
        ),
      ),
    );
  }
}

import 'dart:ui' show ImageFilter;

import 'package:flutter/material.dart';

import '../theme/tokens.dart';

/// Açık cam panel: arkasındaki tabloyu bulanıklaştırıp süt rengi camla örter (STATE 6.4).
class GlassPanel extends StatelessWidget {
  const GlassPanel({
    super.key,
    required this.child,
    this.radius = BrushlyRadii.card,
    this.padding = const EdgeInsets.all(16),
    this.dark = false,
  });

  final Widget child;
  final double radius;
  final EdgeInsetsGeometry padding;
  final bool dark; // sahne içi koyu cam (haplar, katman seçici)

  @override
  Widget build(BuildContext context) {
    final r = BorderRadius.circular(radius);
    final sigma = dark ? BrushlyGlass.darkBlur : BrushlyGlass.lightBlur;
    return DecoratedBox(
      decoration: BoxDecoration(
        borderRadius: r,
        boxShadow: const [BoxShadow(color: BrushlyGlass.shadow, blurRadius: 36, offset: Offset(0, 18), spreadRadius: -18)],
      ),
      child: ClipRRect(
        borderRadius: r,
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: sigma, sigmaY: sigma),
          child: DecoratedBox(
            decoration: BoxDecoration(
              borderRadius: r,
              gradient: dark
                  ? null
                  : const LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [BrushlyGlass.lightTop, BrushlyGlass.lightBottom],
                    ),
              color: dark ? BrushlyGlass.dark : null,
              border: Border.all(color: dark ? BrushlyGlass.darkBorder : BrushlyGlass.lightBorder),
            ),
            child: Padding(padding: padding, child: child),
          ),
        ),
      ),
    );
  }
}

/// Küçük yuvarlak hap (ör. "Orta", "7 adım").
class GlassPill extends StatelessWidget {
  const GlassPill({super.key, required this.label, this.leading, this.filled = false});

  final String label;
  final Widget? leading;
  final bool filled; // tereyağı sarısı dolgu (ör. seri çipi)

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(BrushlyRadii.pill),
        color: filled ? const Color(0x8CF6CB62) : const Color(0x8CFFFFFF),
        border: Border.all(color: filled ? const Color(0x80E8AE3C) : const Color(0xB3FFFFFF)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (leading != null) ...[leading!, const SizedBox(width: 6)],
          Text(label, style: const TextStyle(fontSize: 13, color: BrushlyColors.ink2, fontWeight: FontWeight.w500)),
        ],
      ),
    );
  }
}

/// Ana eylem düğmesi: sarı degrade (STATE 6.2 "CTA"). [onPressed] null ise düğme soluk ve basılamaz.
class CtaButton extends StatelessWidget {
  const CtaButton({super.key, required this.label, required this.onPressed, this.icon = Icons.arrow_forward_rounded});

  final String label;
  final VoidCallback? onPressed;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final r = BorderRadius.circular(BrushlyRadii.pill);
    return AnimatedOpacity(
      duration: const Duration(milliseconds: 200),
      opacity: onPressed == null ? .45 : 1,
      child: DecoratedBox(
        decoration: BoxDecoration(
          borderRadius: r,
          gradient: const LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [BrushlyColors.ctaTop, BrushlyColors.ctaMid, BrushlyColors.ctaBottom],
            stops: [0, .55, 1],
          ),
          boxShadow: const [BoxShadow(color: Color(0x66C88A1E), blurRadius: 16, offset: Offset(0, 8), spreadRadius: -6)],
        ),
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            borderRadius: r,
            onTap: onPressed,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 13),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Flexible(
                    child: Text(label,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: BrushlyColors.ctaText)),
                  ),
                  const SizedBox(width: 10),
                  Icon(icon, size: 20, color: BrushlyColors.ctaText),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

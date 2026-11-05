import 'package:flutter/material.dart';

import '../../../../core/theme/app_theme.dart';
import '../../../../core/theme/tokens.dart';
import '../../../../core/widgets/glass.dart';
import '../../data/lesson_models.dart';

const _typeTr = {
  'setup': 'HAZIRLIK',
  'proportion': 'ORAN',
  'block_in': 'KÜTLE',
  'structure': 'YAPI',
  'contour': 'KONTUR',
  'detail': 'AYRINTI',
  'texture': 'DOKU',
  'value': 'TON',
  'color': 'RENK',
  'finish': 'SON',
};

/// Talimat kartı: ilerleme çubuğu, adım türü, başlık, açıklama, İpucu, Sık hata.
class StepCard extends StatelessWidget {
  const StepCard({super.key, required this.step, required this.overlay, required this.index, required this.total});

  final PlanStep step;
  final StepOverlay overlay;
  final int index, total;

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 16),
      child: AnimatedSwitcher(
        duration: const Duration(milliseconds: 260),
        child: Column(
          key: ValueKey(index),
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(children: [
              for (var i = 0; i < total; i++)
                Expanded(
                  child: Container(
                    height: 5,
                    margin: EdgeInsets.only(right: i == total - 1 ? 0 : 4),
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(3),
                      color: i < index
                          ? BrushlyColors.amber
                          : i == index
                              ? BrushlyColors.sun
                              : const Color(0x80FFFFFF),
                    ),
                  ),
                ),
            ]),
            const SizedBox(height: 12),
            Row(children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                decoration: BoxDecoration(
                  color: const Color(0x6BFFD66E),
                  borderRadius: BorderRadius.circular(BrushlyRadii.pill),
                  border: Border.all(color: const Color(0x575A4EAA)),
                ),
                child: Text(_typeTr[step.stepType] ?? step.stepType.toUpperCase(),
                    style: BrushlyTheme.mono(size: 10.5, color: const Color(0xFF4A3E9A), spacing: 1.2)),
              ),
              const Spacer(),
              Text('ADIM ${index + 1} / $total', style: BrushlyTheme.mono(size: 11, spacing: 1)),
            ]),
            const SizedBox(height: 10),
            Text(step.title, style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
            const SizedBox(height: 6),
            Text(step.instruction, style: const TextStyle(fontSize: 15, height: 1.45, color: BrushlyColors.ink2)),
            if (step.tip.isNotEmpty) _Note(icon: Icons.lightbulb_outline_rounded, label: 'İpucu', text: step.tip),
            if (step.commonMistake.isNotEmpty)
              _Note(icon: Icons.error_outline_rounded, label: 'Sık hata', text: step.commonMistake),
          ],
        ),
      ),
    );
  }
}

class _Note extends StatelessWidget {
  const _Note({required this.icon, required this.label, required this.text});

  final IconData icon;
  final String label, text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 18, color: BrushlyColors.amber),
          const SizedBox(width: 8),
          Expanded(
            child: Text.rich(
              TextSpan(children: [
                TextSpan(text: '$label: ', style: const TextStyle(fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
                TextSpan(text: text),
              ]),
              style: const TextStyle(fontSize: 14, height: 1.4, color: BrushlyColors.ink2),
            ),
          ),
        ],
      ),
    );
  }
}

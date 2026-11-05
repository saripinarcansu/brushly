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

/// Talimat kartı: ilerleme çubuğu, adım türü, başlık, açıklama, kalem önerisi, İpucu, Sık hata.
class StepCard extends StatelessWidget {
  const StepCard({
    super.key,
    required this.step,
    required this.overlay,
    required this.index,
    required this.total,
    this.tool,
    this.materials = const [],
  });

  final PlanStep step;
  final StepOverlay overlay;
  final int index, total;
  final StepTool? tool; // malzeme rehberi (yoksa gösterilmez)
  final List<String> materials; // ilk adımda "Bu ders için" listesi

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
            if (index == 0 && materials.isNotEmpty) _Materials(items: materials),
            if (tool?.pencil != null) PencilPanel(tool: tool!),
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

/// İlk adımda: bu ders için gereken malzemeler.
class _Materials extends StatelessWidget {
  const _Materials({required this.items});

  final List<String> items;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Wrap(spacing: 6, runSpacing: 6, crossAxisAlignment: WrapCrossAlignment.center, children: [
        Text('BU DERS İÇİN', style: BrushlyTheme.mono(size: 10, spacing: 1.4)),
        for (final m in items)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(BrushlyRadii.pill),
              color: const Color(0x80FFFFFF),
              border: Border.all(color: const Color(0xB3FFFFFF)),
            ),
            child: Text(m, style: const TextStyle(fontSize: 12.5, color: BrushlyColors.ink2, fontWeight: FontWeight.w500)),
          ),
      ]),
    );
  }
}

/// Kalem sertliği ölçeği: soldan sağa sertten yumuşağa (açıktan koyuya). Bu adımın kalemi sarı çerçeveli.
/// Ton adımında açık / orta / koyu bölgelerin kalemleri ayrı ayrı işaretlenir.
class PencilPanel extends StatelessWidget {
  const PencilPanel({super.key, required this.tool});

  final StepTool tool;

  static const kit = ['2H', 'HB', '2B', '4B', '6B', '8B'];
  // Her kalemin kâğıtta bıraktığı yaklaşık ton (açıktan koyuya).
  static const _shade = [Color(0xFFE4E1EC), Color(0xFFC4C0D0), Color(0xFF9C97AE), Color(0xFF6F6A85), Color(0xFF47425E), Color(0xFF221E36)];
  static const _toneTr = {'light': 'açık', 'mid': 'orta', 'dark': 'koyu'};
  static const _pressureTr = {
    'very_light': ('Çok hafif bastır', 1),
    'light': ('Hafif bastır', 2),
    'medium': ('Orta güçte bastır', 3),
    'firm': ('Güçlü bastır', 4),
  };

  @override
  Widget build(BuildContext context) {
    final t = tool;
    // kalem -> altındaki küçük yazı ("bu adım" ya da "açık/orta/koyu")
    final marks = <String, String>{};
    if (t.tones.isNotEmpty) {
      t.tones.forEach((tone, p) {
        if (p != null) marks[p] = marks.containsKey(p) ? '${marks[p]}/${_toneTr[tone]}' : _toneTr[tone] ?? tone;
      });
    } else if (t.pencil != null) {
      marks[t.pencil!] = 'bu adım';
    }
    final pressure = _pressureTr[t.pressure];
    return Container(
      margin: const EdgeInsets.only(top: 12),
      padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(18),
        color: const Color(0x66FFFFFF),
        border: Border.all(color: const Color(0x99FFFFFF)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: [
            const Icon(Icons.edit_outlined, size: 18, color: BrushlyColors.amber),
            const SizedBox(width: 6),
            Expanded(
              child: Text.rich(
                TextSpan(children: [
                  const TextSpan(text: 'Kalem: ', style: TextStyle(fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
                  TextSpan(text: t.tones.isNotEmpty ? 'tona göre değiştir' : t.pencil),
                ]),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 14, color: BrushlyColors.ink2),
              ),
            ),
            if (pressure != null) _PressureDots(level: pressure.$2),
          ]),
          const SizedBox(height: 10),
          Row(children: [
            for (var i = 0; i < kit.length; i++)
              Expanded(child: _ScaleCell(grade: kit[i], shade: _shade[i], mark: marks[kit[i]], dark: i >= 3)),
          ]),
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Row(children: [
              Text('sert · açık', style: BrushlyTheme.mono(size: 9, spacing: .4)),
              const Spacer(),
              Text('yumuşak · koyu', style: BrushlyTheme.mono(size: 9, spacing: .4)),
            ]),
          ),
          const SizedBox(height: 8),
          Text(
            [
              if (pressure != null) '${pressure.$1}.',
              t.note,
            ].join(' '),
            style: const TextStyle(fontSize: 13.5, height: 1.4, color: BrushlyColors.ink2),
          ),
        ],
      ),
    );
  }
}

class _ScaleCell extends StatelessWidget {
  const _ScaleCell({required this.grade, required this.shade, required this.mark, required this.dark});

  final String grade;
  final Color shade;
  final String? mark; // null = bu adımda kullanılmıyor
  final bool dark; // koyu hücrede yazı açık renk

  @override
  Widget build(BuildContext context) {
    final on = mark != null;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 2),
      child: Column(children: [
        AnimatedContainer(
          duration: const Duration(milliseconds: 220),
          height: 30,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: shade.withValues(alpha: on ? 1 : .45),
            borderRadius: BorderRadius.circular(9),
            border: Border.all(color: on ? BrushlyColors.amber : const Color(0x00000000), width: 2.2),
            boxShadow: on ? const [BoxShadow(color: Color(0x80F6CB62), blurRadius: 10)] : null,
          ),
          child: Text(grade,
              style: TextStyle(
                fontSize: 12,
                fontWeight: on ? FontWeight.w800 : FontWeight.w500,
                color: dark ? BrushlyColors.ivory.withValues(alpha: on ? 1 : .7) : BrushlyColors.ink.withValues(alpha: on ? 1 : .6),
              )),
        ),
        SizedBox(
          height: 15,
          child: on
              ? FittedBox(child: Text(mark!, style: BrushlyTheme.mono(size: 9, color: BrushlyColors.ink, spacing: .2)))
              : null,
        ),
      ]),
    );
  }
}

/// Bastırma gücü: 4 noktadan kaçı dolu.
class _PressureDots extends StatelessWidget {
  const _PressureDots({required this.level});

  final int level;

  @override
  Widget build(BuildContext context) {
    return Row(mainAxisSize: MainAxisSize.min, children: [
      for (var i = 1; i <= 4; i++)
        Container(
          width: 7,
          height: 7,
          margin: const EdgeInsets.only(left: 3),
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: i <= level ? BrushlyColors.ink : const Color(0x406E67A8),
          ),
        ),
    ]);
  }
}

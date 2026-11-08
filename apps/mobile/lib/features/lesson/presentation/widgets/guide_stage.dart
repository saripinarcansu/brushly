import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../../../core/theme/app_theme.dart';
import '../../../../core/theme/tokens.dart';
import '../../../../core/widgets/glass.dart';
import '../../../../core/widgets/lesson_image.dart';
import '../../data/lesson_models.dart';
import 'guide_layer.dart';
import 'guide_painter.dart';

/// Sahne: katman görseli + önceki adımların soluk çizgileri + bu adımın canlı rehberi + etiketler.
class GuideStage extends StatefulWidget {
  const GuideStage({
    super.key,
    required this.lesson,
    required this.assetDir,
    required this.stepIndex,
    required this.layer,
    required this.guidesOn,
  });

  final Lesson lesson;
  final String assetDir;
  final int stepIndex;
  final GuideLayerChoice layer;
  final bool guidesOn;

  @override
  State<GuideStage> createState() => _GuideStageState();
}

// Birikimli çizim: bu adım türlerinin yapı çizgileri sonraki adımlarda soluk kalır (STATE 4.7).
const _carryTypes = {'proportion', 'block_in', 'structure', 'contour'};
const _carryKinds = {'contour_trace', 'fit_ellipse', 'axis_line', 'horizon_line'};
const _tones = [Color(0xFFFFF1D6), Color(0xFFC9B79A), Color(0xFF8C8A92), Color(0xFF44507A), Color(0xFF0E1738)];

class _GuideStageState extends State<GuideStage> with TickerProviderStateMixin {
  late final AnimationController _draw = AnimationController(
    vsync: this,
    duration: Duration(milliseconds: (BrushlyGuide.drawSeconds * 1000).round()),
  )..forward();
  late final AnimationController _sheen = AnimationController(
    vsync: this,
    duration: Duration(milliseconds: (BrushlyGuide.sheenSeconds * 1000).round()),
  );
  Offset? _glowAt;

  @override
  void didUpdateWidget(covariant GuideStage old) {
    super.didUpdateWidget(old);
    if (old.stepIndex != widget.stepIndex) _draw.forward(from: 0); // yeni adım: çizgiler yeniden çizilir
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    // Hareketi azalt ayarı açıksa animasyon yok (erişilebilirlik).
    if (MediaQuery.disableAnimationsOf(context)) {
      _draw.value = 1;
      _sheen.stop();
    } else if (!_sheen.isAnimating) {
      _sheen.repeat();
    }
  }

  @override
  void dispose() {
    _draw.dispose();
    _sheen.dispose();
    super.dispose();
  }

  String? _imageFor(PlanStep step) {
    final layers = widget.lesson.layers;
    final file = switch (widget.layer) {
      GuideLayerChoice.reference => step.guideLayer == 'faded_reference' ? layers['faded_reference'] : layers['photo'],
      GuideLayerChoice.line => step.guideLayer == 'lineart_detail' ? layers['lineart_detail'] : layers['lineart_main'],
      GuideLayerChoice.value => layers['value_map'],
      GuideLayerChoice.blank => null,
    };
    return file == null ? null : '${widget.assetDir}/$file';
  }

  List<GuideItem> _carried() {
    final current = widget.lesson.overlays[widget.stepIndex];
    if (current.stepType == 'setup' || current.stepType == 'finish') return const [];
    return [
      for (final o in widget.lesson.overlays.take(widget.stepIndex))
        if (_carryTypes.contains(o.stepType))
          for (final it in o.items)
            if (_carryKinds.contains(it.kind))
              GuideItem(kind: it.kind, style: it.style, emphasis: 'normal', center: it.center, radii: it.radii, points: it.points, bbox: it.bbox),
    ];
  }

  @override
  Widget build(BuildContext context) {
    final l = widget.lesson;
    final step = l.steps[widget.stepIndex];
    final ov = l.overlays[widget.stepIndex];
    final image = _imageFor(step);
    final onLight = widget.layer == GuideLayerChoice.line || widget.layer == GuideLayerChoice.blank;
    return GlassPanel(
      padding: const EdgeInsets.all(8),
      child: LayoutBuilder(builder: (context, box) {
        // Görsel oranını koru; çok uzun görseller ekranın yarısından fazlasını kaplamasın.
        final maxH = MediaQuery.sizeOf(context).height * .5;
        var w = box.maxWidth;
        var h = w / l.aspect;
        if (h > maxH) {
          h = maxH;
          w = h * l.aspect;
        }
        final size = Size(w, h);
        return Center(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(18),
            child: SizedBox.fromSize(
              size: size,
              child: MouseRegion(
                onHover: (e) => setState(() => _glowAt = e.localPosition),
                onExit: (_) => setState(() => _glowAt = null),
                child: Listener(
                  onPointerDown: (e) => setState(() => _glowAt = e.localPosition),
                  onPointerMove: (e) => setState(() => _glowAt = e.localPosition),
                  onPointerUp: (_) => setState(() => _glowAt = null),
                  child: Stack(
                    fit: StackFit.expand,
                    children: [
                      if (image != null)
                        LessonImage(image, fit: BoxFit.fill, gapless: true)
                      else
                        const ColoredBox(color: BrushlyColors.ivory),
                      if (widget.guidesOn) ...[
                        if (ov.dimOutside != null) CustomPaint(painter: DimPainter(ov.dimOutside!)),
                        CustomPaint(painter: GuidePainter(items: _carried(), faint: true, onLight: onLight)),
                        AnimatedBuilder(
                          animation: Listenable.merge([_draw, _sheen]),
                          builder: (context, _) => CustomPaint(
                            painter: GuidePainter(
                              items: ov.items,
                              progress: Curves.easeOutCubic.transform(_draw.value),
                              sheen: _sheen.isAnimating ? _sheen.value : null,
                              glowAt: ov.proximityGlow ? _glowAt : null,
                              onLight: onLight,
                            ),
                          ),
                        ),
                        for (final c in ov.chips) _ChipLabel(chip: c, size: size),
                        if (ov.toneStrip) const _ToneStrip(),
                      ],
                    ],
                  ),
                ),
              ),
            ),
          ),
        );
      }),
    );
  }
}

/// Koyu cam hap etiket ("01 kedi", "buradan başla").
class _ChipLabel extends StatelessWidget {
  const _ChipLabel({required this.chip, required this.size});

  final GuideChip chip;
  final Size size;

  @override
  Widget build(BuildContext context) {
    const gap = 6.0;
    final (Offset shift, EdgeInsets pad) = switch (chip.placement) {
      'below' => (const Offset(-.5, 0), const EdgeInsets.only(top: gap)),
      'left' => (const Offset(-1, -.5), const EdgeInsets.only(right: gap)),
      'right' => (const Offset(0, -.5), const EdgeInsets.only(left: gap)),
      _ => (const Offset(-.5, -1), const EdgeInsets.only(bottom: gap)),
    };
    return Positioned(
      left: chip.anchor[0] * size.width,
      top: chip.anchor[1] * size.height,
      child: FractionalTranslation(
        translation: shift,
        child: Padding(
          padding: pad,
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: math.max(80, size.width * .6)),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
              decoration: BoxDecoration(
                color: const Color(0xA6342E74),
                borderRadius: BorderRadius.circular(BrushlyRadii.pill),
                border: Border.all(color: const Color(0x5CFFFFFF)),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (chip.index != null) ...[
                    Text(chip.index!, style: BrushlyTheme.mono(size: 9.5, color: const Color(0xFFFFD98A), spacing: .5)),
                    const SizedBox(width: 5),
                  ],
                  Flexible(
                    child: Text(chip.text,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w500, color: Color(0xFFFFF9EC))),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Ton adımında soldaki 5 tonluk şerit.
class _ToneStrip extends StatelessWidget {
  const _ToneStrip();

  @override
  Widget build(BuildContext context) {
    return Positioned(
      left: 8,
      top: 0,
      bottom: 0,
      child: Center(
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 7, horizontal: 6),
          decoration: BoxDecoration(
            color: const Color(0x80342E74),
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: const Color(0x57FFFFFF)),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (final t in _tones)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 3),
                  child: Container(
                    width: 13,
                    height: 13,
                    decoration: BoxDecoration(color: t, shape: BoxShape.circle, border: Border.all(color: const Color(0x59000000))),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

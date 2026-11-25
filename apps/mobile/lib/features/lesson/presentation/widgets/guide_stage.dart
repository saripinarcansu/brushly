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
/// "Nasıl çizilir?" (öğreticilik 3. tur): ▶ düğmesi adımın çizgilerini aşama aşama, numaralı ve yavaşça çizer;
/// her aşamada kısa bir not görünür (sıra backend'den gelir: StepOverlay.sequence).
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

  // ---- "Nasıl çizilir?" oynatıcısı
  AnimationController? _play;
  List<double> _drawSecs = const []; // her aşamanın çizim süresi
  List<double> _stageEnds = const []; // her aşamanın bittiği an (saniye; çizim + okuma payı)
  bool _playing = false;
  bool _played = false; // bu adımda en az bir kez izlendi -> düğme "Tekrar izle"

  List<DrawStage> get _seq => widget.lesson.overlays[widget.stepIndex].sequence;

  double _drawFor(DrawStage st, List<GuideItem> items) {
    if (st.items.isEmpty) return 0; // yalnız not (ör. "en koyuları en son koyulaştır")
    final trace = st.items.any((i) => i < items.length && items[i].kind == 'contour_trace');
    return trace ? 3.2 : 1.5; // dış hat yavaş çizilir: kalem ucu izlenebilsin
  }

  // Notu okumaya yetecek süre (uzun not -> daha uzun; çocuklar da okuyabilsin).
  double _holdFor(DrawStage st) => (st.text.length * .05).clamp(2.2, 4.5).toDouble();

  void _startPlay() {
    final items = widget.lesson.overlays[widget.stepIndex].items;
    final draws = [for (final st in _seq) _drawFor(st, items)];
    final ends = <double>[];
    var t = 0.0;
    for (var i = 0; i < _seq.length; i++) {
      t += draws[i] + _holdFor(_seq[i]);
      ends.add(t);
    }
    _play?.dispose();
    _play = AnimationController(vsync: this, duration: Duration(milliseconds: (t * 1000).round()))
      ..addStatusListener((status) {
        if (status == AnimationStatus.completed && mounted) setState(() => _playing = false);
      })
      ..forward();
    setState(() {
      _drawSecs = draws;
      _stageEnds = ends;
      _playing = true;
      _played = true;
    });
  }

  void _stopPlay() {
    _play?.stop();
    setState(() => _playing = false);
  }

  /// Şu anki aşama ve o aşamanın çizim ilerlemesi (0..1).
  (int, double) _playState() {
    final c = _play;
    if (c == null || _stageEnds.isEmpty) return (0, 1.0);
    final now = c.value * _stageEnds.last;
    for (var i = 0; i < _stageEnds.length; i++) {
      if (now <= _stageEnds[i] || i == _stageEnds.length - 1) {
        final start = i == 0 ? 0.0 : _stageEnds[i - 1];
        final d = _drawSecs[i];
        return (i, d <= 0 ? 1.0 : ((now - start) / d).clamp(0.0, 1.0).toDouble());
      }
    }
    return (0, 1.0);
  }

  /// Aşama numarasının konacağı yer: aşamanın ilk ögesinin başlangıç noktası (0..1).
  List<double>? _anchor(DrawStage st, List<GuideItem> items) {
    for (final i in st.items) {
      if (i < 0 || i >= items.length) continue;
      final it = items[i];
      final pts = it.points;
      if (pts != null && pts.isNotEmpty) return pts.first;
      if (it.center != null) return it.center;
      final b = it.bbox;
      if (b != null) return [b[0], b[1]];
      if (it.kind == 'grid_thirds') return const [1 / 3, 1 / 3];
    }
    return null;
  }

  @override
  void didUpdateWidget(covariant GuideStage old) {
    super.didUpdateWidget(old);
    if (old.stepIndex != widget.stepIndex) {
      _draw.forward(from: 0); // yeni adım: çizgiler yeniden çizilir
      _play?.stop();
      _playing = false;
      _played = false;
    }
    if (!widget.guidesOn && _playing) {
      _play?.stop();
      _playing = false;
    }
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
    _play?.dispose();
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

  /// Oynatılırken: biten aşamalar tam, şimdiki aşama çiziliyor (kalem ucuyla), sonrakiler gizli.
  Widget _playLayer(StepOverlay ov, Size size, bool onLight) {
    final (stage, p) = _playState();
    final seq = _seq;
    final reduce = MediaQuery.disableAnimationsOf(context);
    final done = <GuideItem>[
      for (var s = 0; s < stage; s++)
        for (final i in seq[s].items)
          if (i >= 0 && i < ov.items.length) ov.items[i],
    ];
    final current = <GuideItem>[
      for (final i in seq[stage].items)
        if (i >= 0 && i < ov.items.length) ov.items[i],
    ];
    final badges = <Widget>[];
    for (var s = 0; s <= stage; s++) {
      final a = _anchor(seq[s], ov.items);
      if (a != null) badges.add(_StageBadge(number: s + 1, at: a, size: size, active: s == stage));
    }
    return Stack(
      fit: StackFit.expand,
      children: [
        CustomPaint(painter: GuidePainter(items: done, onLight: onLight)),
        CustomPaint(
          painter: GuidePainter(
            items: current,
            progress: reduce ? 1 : Curves.easeInOut.transform(p),
            onLight: onLight,
            pen: !reduce,
          ),
        ),
        ...badges,
        Positioned(
          left: 8,
          right: 8,
          bottom: 8,
          child: _StageCaption(number: stage + 1, total: seq.length, text: seq[stage].text),
        ),
      ],
    );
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
                      if (widget.guidesOn && _playing && _play != null) ...[
                        if (ov.dimOutside != null) CustomPaint(painter: DimPainter(ov.dimOutside!)),
                        CustomPaint(painter: GuidePainter(items: _carried(), faint: true, onLight: onLight)),
                        AnimatedBuilder(
                          animation: _play!,
                          builder: (context, _) => _playLayer(ov, size, onLight),
                        ),
                      ] else if (widget.guidesOn) ...[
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
                      if (widget.guidesOn && _seq.isNotEmpty)
                        Positioned(
                          top: 8,
                          right: 8,
                          child: _PlayButton(
                            playing: _playing,
                            again: _played,
                            onTap: _playing ? _stopPlay : _startPlay,
                          ),
                        ),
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

/// ▶ "Nasıl çizilir?" / ■ "Durdur" / ↻ "Tekrar izle" düğmesi (sahnenin sağ üstü).
class _PlayButton extends StatelessWidget {
  const _PlayButton({required this.playing, required this.again, required this.onTap});

  final bool playing, again;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final label = playing ? 'Durdur' : (again ? 'Tekrar izle' : 'Nasıl çizilir?');
    final icon = playing ? Icons.stop_rounded : (again ? Icons.replay_rounded : Icons.play_arrow_rounded);
    return Semantics(
      button: true,
      label: label,
      child: GestureDetector(
        key: const Key('play_how'),
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.fromLTRB(8, 5, 11, 5),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(BrushlyRadii.pill),
            gradient: playing
                ? null
                : const LinearGradient(
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                    colors: [BrushlyColors.ctaTop, BrushlyColors.ctaMid, BrushlyColors.ctaBottom],
                  ),
            color: playing ? const Color(0xB3342E74) : null,
            border: Border.all(color: const Color(0x80FFFFFF)),
            boxShadow: const [BoxShadow(color: Color(0x40261E60), blurRadius: 8, offset: Offset(0, 3))],
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            Icon(icon, size: 18, color: playing ? BrushlyColors.ivory : BrushlyColors.ctaText),
            const SizedBox(width: 4),
            Text(label,
                style: TextStyle(
                  fontSize: 12.5,
                  fontWeight: FontWeight.w600,
                  color: playing ? BrushlyColors.ivory : BrushlyColors.ctaText,
                )),
          ]),
        ),
      ),
    );
  }
}

/// Aşama numarası (çizginin başladığı yerde küçük yuvarlak): şimdiki aşama sarı, bitenler koyu cam.
class _StageBadge extends StatelessWidget {
  const _StageBadge({required this.number, required this.at, required this.size, required this.active});

  final int number;
  final List<double> at;
  final Size size;
  final bool active;

  @override
  Widget build(BuildContext context) {
    return Positioned(
      left: at[0].clamp(0.04, 0.96) * size.width,
      top: at[1].clamp(0.04, 0.96) * size.height,
      child: FractionalTranslation(
        translation: const Offset(-.5, -.5),
        child: Container(
          width: 22,
          height: 22,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: active ? BrushlyColors.sun : const Color(0xCC342E74),
            border: Border.all(color: active ? BrushlyColors.ink : const Color(0x99FFFFFF), width: 1.2),
          ),
          child: Text('$number',
              style: BrushlyTheme.mono(size: 11, color: active ? BrushlyColors.ink : BrushlyColors.ivory)),
        ),
      ),
    );
  }
}

/// Aşamanın notu (sahnenin altında koyu cam şerit): "2/3  Sonra yatay yardımcı çizgiyi çiz...".
class _StageCaption extends StatelessWidget {
  const _StageCaption({required this.number, required this.total, required this.text});

  final int number, total;
  final String text;

  @override
  Widget build(BuildContext context) {
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 250),
      child: Container(
        key: ValueKey(number),
        padding: const EdgeInsets.fromLTRB(10, 8, 12, 8),
        decoration: BoxDecoration(
          color: const Color(0xD9342E74),
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: const Color(0x5CFFFFFF)),
        ),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
            decoration: BoxDecoration(color: BrushlyColors.sun, borderRadius: BorderRadius.circular(BrushlyRadii.pill)),
            child: Text('$number/$total', style: BrushlyTheme.mono(size: 10.5, color: BrushlyColors.ink)),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(text,
                maxLines: 3,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 13.5, height: 1.35, color: Color(0xFFFFF9EC), fontWeight: FontWeight.w500)),
          ),
        ]),
      ),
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

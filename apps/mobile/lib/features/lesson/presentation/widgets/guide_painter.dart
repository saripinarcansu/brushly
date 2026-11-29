import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import '../../../../core/theme/tokens.dart';
import '../../data/lesson_models.dart';

/// Rehber çizgilerini çizen ressam (STATE 6.5 "rehber çizgi dili").
/// - Çift vuruş: alta koyu indigo, üste ince fildişi.
/// - [progress] 0→1: çizgiler "çiziliyormuş" gibi belirir (adım değişince).
/// - [sheen] 0→1 döngü: odaktaki kontur üzerinde akan ışık.
/// - [glowAt]: parmak/imleç konumu; yakınındaki çizgiler sarı parlar.
/// - [faint]: önceki adımların çizgileri (soluk, ışıltısız) — birikimli çizim.
/// - [onLight]: beyaz zeminli katman (Çizgi / Boş): fildişi üst çizgi görünmez, kehribar sarısı kullanılır.
/// - [pen]: "Nasıl çizilir?" oynatılırken çizginin ucunda kalem ucu (sarı nokta) gezinir.
class GuidePainter extends CustomPainter {
  GuidePainter({
    required this.items,
    this.progress = 1,
    this.sheen,
    this.glowAt,
    this.faint = false,
    this.onLight = false,
    this.pen = false,
  });

  final List<GuideItem> items;
  final double progress;
  final double? sheen;
  final Offset? glowAt;
  final bool faint;
  final bool onLight;
  final bool pen;

  static const _under = BrushlyGuide.underStroke;
  Color get _over => onLight ? BrushlyColors.amber : BrushlyGuide.overStroke;

  @override
  void paint(Canvas canvas, Size size) {
    if (items.isEmpty) return;
    if (faint) {
      canvas.saveLayer(Offset.zero & size, Paint()..color = const Color(0x55FFFFFF));
    }
    for (final it in items) {
      _drawItem(canvas, size, it, glow: false);
    }
    if (faint) {
      canvas.restore();
      return;
    }
    if (sheen != null) {
      for (final it in items.where((i) => i.kind == 'contour_trace' && i.focus)) {
        _drawSheen(canvas, size, it);
      }
    }
    final g = glowAt;
    if (g != null) {
      // Yakınlık ışıltısı: çizgilerin sarı kopyası, yalnız parmağın çevresindeki dairede görünür.
      final bounds = Offset.zero & size;
      canvas.saveLayer(bounds, Paint());
      for (final it in items) {
        _drawItem(canvas, size, it, glow: true);
      }
      final mask = Paint()
        ..blendMode = BlendMode.dstIn
        ..shader = ui.Gradient.radial(
          g,
          BrushlyGuide.glowRadius,
          const [Color(0xFFFFFFFF), Color(0x8CFFFFFF), Color(0x00FFFFFF)],
          const [0, .45, 1],
        );
      canvas.drawRect(bounds, mask);
      canvas.restore();
    }
  }

  // ---------------------------------------------------------------- çizim yardımcıları
  Offset _p(Size s, double x, double y) => Offset(x * s.width, y * s.height);

  Rect _rect(Size s, List<double> b) => Rect.fromLTRB(b[0] * s.width, b[1] * s.height, b[2] * s.width, b[3] * s.height);

  /// Bir yolu (path) çift vuruşla çizer; kesikli/soluk/animasyon ayarlarıyla.
  void _stroke(Canvas c, Path path, GuideItem it, {required bool glow, bool forceSolid = false}) {
    var p = _partial(path, progress);
    if (it.dashed && !forceSolid) p = _dash(p);
    final alpha = it.soft ? .6 : 1.0;
    if (glow) {
      c.drawPath(
        p,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 3
          ..strokeCap = StrokeCap.round
          ..color = BrushlyGuide.glow
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 3),
      );
      c.drawPath(
        p,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 6
          ..strokeCap = StrokeCap.round
          ..color = BrushlyGuide.glowOuter.withValues(alpha: .7)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 8),
      );
      return;
    }
    c.drawPath(
      p,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = BrushlyGuide.underWidth
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round
        ..color = _under.withValues(alpha: _under.a * alpha),
    );
    c.drawPath(
      p,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = BrushlyGuide.overWidth
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round
        ..color = _over.withValues(alpha: alpha),
    );
    if (pen && progress > 0 && progress < 1) _penTip(c, path);
  }

  /// Kalem ucu: yolun şu an çizilen noktasında küçük, ışıldayan sarı nokta.
  void _penTip(Canvas c, Path path) {
    for (final m in path.computeMetrics()) {
      final t = m.getTangentForOffset(m.length * progress.clamp(0.0, 1.0));
      if (t == null) continue;
      c.drawCircle(t.position, 9, Paint()..color = BrushlyGuide.glowOuter.withValues(alpha: .55)..maskFilter = const MaskFilter.blur(BlurStyle.normal, 6));
      c.drawCircle(t.position, 4.5, Paint()..color = BrushlyColors.sun);
      c.drawCircle(t.position, 4.5, Paint()..style = PaintingStyle.stroke..strokeWidth = 1.2..color = BrushlyColors.ink);
    }
  }

  /// Yolun ilk [t] oranını döndürür (çizilme animasyonu).
  Path _partial(Path path, double t) {
    if (t >= 1) return path;
    final out = Path();
    for (final m in path.computeMetrics()) {
      out.addPath(m.extractPath(0, m.length * t.clamp(0, 1)), Offset.zero);
    }
    return out;
  }

  Path _dash(Path path) {
    final out = Path();
    final on = BrushlyGuide.dash[0], off = BrushlyGuide.dash[1];
    for (final m in path.computeMetrics()) {
      var d = 0.0;
      while (d < m.length) {
        out.addPath(m.extractPath(d, math.min(d + on, m.length)), Offset.zero);
        d += on + off;
      }
    }
    return out;
  }

  void _fillDot(Canvas c, Offset o, double r, {required bool glow}) {
    if (glow) {
      c.drawCircle(o, r + 2, Paint()..color = BrushlyGuide.glow..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4));
      return;
    }
    final a = progress.clamp(0.0, 1.0);
    c.drawCircle(o, r, Paint()..color = _over.withValues(alpha: a));
    c.drawCircle(
      o,
      r,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1
        ..color = BrushlyColors.ink.withValues(alpha: .8 * a),
    );
  }

  void _handle(Canvas c, Offset o, {required bool glow}) {
    const h = BrushlyGuide.handleSize + 1;
    final r = Rect.fromCenter(center: o, width: h, height: h);
    if (glow) {
      c.drawRect(r.inflate(2), Paint()..color = BrushlyGuide.glow..maskFilter = const MaskFilter.blur(BlurStyle.normal, 3));
      return;
    }
    final a = progress.clamp(0.0, 1.0);
    c.drawRect(r, Paint()..color = _over.withValues(alpha: a));
    c.drawRect(r, Paint()..style = PaintingStyle.stroke..strokeWidth = 1..color = BrushlyColors.ink.withValues(alpha: .8 * a));
  }

  Path _line(Offset a, Offset b) => Path()..moveTo(a.dx, a.dy)..lineTo(b.dx, b.dy);

  // ---------------------------------------------------------------- öge türleri
  void _drawItem(Canvas c, Size s, GuideItem it, {required bool glow}) {
    switch (it.kind) {
      case 'grid_thirds': {
        final path = Path();
        for (final f in const [1 / 3, 2 / 3]) {
          path.addPath(_line(_p(s, f, .03), _p(s, f, .97)), Offset.zero);
          path.addPath(_line(_p(s, .03, f), _p(s, .97, f)), Offset.zero);
        }
        _stroke(c, path, GuideItem(kind: it.kind, emphasis: 'soft'), glow: glow);
      }
      case 'center_cross': {
        final ce = it.center, r = it.radii;
        if (ce == null || r == null) return;
        final path = Path()
          ..addPath(_line(_p(s, ce[0] - r[0], ce[1]), _p(s, ce[0] + r[0], ce[1])), Offset.zero)
          ..addPath(_line(_p(s, ce[0], ce[1] - r[1]), _p(s, ce[0], ce[1] + r[1])), Offset.zero);
        _stroke(c, path, it, glow: glow);
      }
      case 'box_handles': {
        final b = it.bbox;
        if (b == null) return;
        final r = _rect(s, b);
        _stroke(c, Path()..addRRect(RRect.fromRectAndRadius(r, const Radius.circular(6))), it, glow: glow);
        for (final o in [r.topLeft, r.topRight, r.bottomLeft, r.bottomRight]) {
          _handle(c, o, glow: glow);
        }
      }
      case 'fit_ellipse': {
        final ce = it.center, r = it.radii;
        if (ce == null || r == null) return;
        final rect = Rect.fromCenter(center: _p(s, ce[0], ce[1]), width: r[0] * 2 * s.width, height: r[1] * 2 * s.height);
        _stroke(c, Path()..addOval(rect), it, glow: glow);
      }
      case 'axis_line':
      case 'horizon_line': {
        final pts = it.points;
        if (pts == null || pts.length < 2) return;
        _stroke(c, _line(_p(s, pts[0][0], pts[0][1]), _p(s, pts[1][0], pts[1][1])), it, glow: glow);
      }
      case 'contour_trace': {
        final pts = it.points;
        if (pts == null || pts.length < 2) return; // noktasız kontur ASLA dikdörtgen olarak çizilmez
        _stroke(c, _polyline(s, pts), it, glow: glow);
      }
      case 'measure_bracket': {
        final b = it.bbox;
        if (b == null) return;
        final r = _rect(s, b);
        final path = Path()
          ..moveTo(r.left, r.top - 4)
          ..lineTo(r.left, r.top - 10)
          ..lineTo(r.right, r.top - 10)
          ..lineTo(r.right, r.top - 4);
        _stroke(c, path, it, glow: glow);
      }
      case 'shade_hatch': {
        final b = it.bbox;
        if (b == null) return;
        final r = _rect(s, b);
        if (!glow) {
          c.save();
          c.clipRect(r);
          final hatch = Paint()
            ..strokeWidth = 1
            ..color = _over.withValues(alpha: .75 * progress.clamp(0.0, 1.0));
          for (var x = r.left - r.height; x < r.right; x += 6) {
            c.drawLine(Offset(x, r.bottom), Offset(x + r.height * .7, r.top), hatch);
          }
          c.restore();
        }
        _stroke(c, Path()..addRRect(RRect.fromRectAndRadius(r, const Radius.circular(6))),
            GuideItem(kind: it.kind, style: 'dashed', emphasis: 'soft'), glow: glow);
      }
      case 'tone_region': {
        // Ton bölgesi (ton adımı): "mid" = gölge tonu, tek yönlü hafif tarama; "dark" = en koyu, çapraz tarama.
        // Aynı object_id'li "tone_hole" ögeleri bölgenin iç boşluklarıdır (açık yerler): tarama oralarda kesilir.
        final pts = it.points;
        if (pts == null || pts.length < 3) return;
        final outline = _polyline(s, pts)..close();
        if (!glow) {
          final area = Path()
            ..fillType = PathFillType.evenOdd
            ..addPath(outline, Offset.zero);
          for (final h in items) {
            final hp = h.points;
            if (h.kind == 'tone_hole' && h.objectId == it.objectId && hp != null && hp.length >= 3) {
              area.addPath(_polyline(s, hp)..close(), Offset.zero);
            }
          }
          final dark = it.text == 'dark';
          final gap = dark ? 5.0 : 7.0;
          final hatch = Paint()
            ..strokeWidth = (dark ? 1.2 : 0.9)
            ..color = _over.withValues(alpha: (dark ? .85 : .6) * progress.clamp(0.0, 1.0));
          final r = area.getBounds();
          c.save();
          c.clipPath(area);
          for (var x = r.left - r.height; x < r.right; x += gap) {
            c.drawLine(Offset(x, r.bottom), Offset(x + r.height, r.top), hatch);
          }
          if (dark) {
            for (var x = r.left; x < r.right + r.height; x += gap) {
              c.drawLine(Offset(x, r.bottom), Offset(x - r.height, r.top), hatch);
            }
          }
          c.restore();
        }
        _stroke(c, outline, GuideItem(kind: it.kind, style: 'dashed', emphasis: 'soft'), glow: glow);
      }
      case 'tone_hole':
        return; // tone_region çizerken kullanılır (boşluk); tek başına çizilmez
      case 'corner_marks': {
        final b = it.bbox;
        if (b == null) return;
        final r = _rect(s, b);
        final l = math.min(r.width, r.height) * .08;
        final path = Path()
          ..moveTo(r.left, r.top + l)..lineTo(r.left, r.top)..lineTo(r.left + l, r.top)
          ..moveTo(r.right - l, r.top)..lineTo(r.right, r.top)..lineTo(r.right, r.top + l)
          ..moveTo(r.right, r.bottom - l)..lineTo(r.right, r.bottom)..lineTo(r.right - l, r.bottom)
          ..moveTo(r.left + l, r.bottom)..lineTo(r.left, r.bottom)..lineTo(r.left, r.bottom - l);
        _stroke(c, path, it, glow: glow);
      }
      case 'light_arrow': {
        final pts = it.points;
        if (pts == null || pts.length < 2) return;
        final a = _p(s, pts[0][0], pts[0][1]), b = _p(s, pts[1][0], pts[1][1]);
        _stroke(c, _line(a, b), it, glow: glow);
        if (!glow && progress >= 1) {
          final ang = math.atan2(b.dy - a.dy, b.dx - a.dx);
          const k = 10.0;
          final head = Path()
            ..moveTo(b.dx, b.dy)
            ..lineTo(b.dx - k * math.cos(ang - .45), b.dy - k * math.sin(ang - .45))
            ..lineTo(b.dx - k * math.cos(ang + .45), b.dy - k * math.sin(ang + .45))
            ..close();
          c.drawPath(head, Paint()..color = _over);
          c.drawPath(head, Paint()..style = PaintingStyle.stroke..strokeWidth = 1..color = BrushlyColors.ink);
          c.drawCircle(a, 9, Paint()..color = BrushlyColors.butter.withValues(alpha: .45));
          c.drawCircle(a, 9, Paint()..style = PaintingStyle.stroke..strokeWidth = 1.2..color = _over);
        }
      }
      case 'focus_node': {
        final ce = it.center;
        if (ce == null) return;
        _fillDot(c, _p(s, ce[0], ce[1]), 4, glow: glow);
        if (!glow) {
          c.drawCircle(
            _p(s, ce[0], ce[1]),
            8,
            Paint()..style = PaintingStyle.stroke..strokeWidth = 1.3..color = _over.withValues(alpha: .8 * progress.clamp(0.0, 1.0)),
          );
        }
      }
      case 'check_nodes': {
        final ce = it.center;
        if (ce == null) return;
        final o = _p(s, ce[0], ce[1]);
        if (!glow) c.drawCircle(o, 12, Paint()..color = const Color(0x9E342E74));
        _stroke(c, Path()..addOval(Rect.fromCircle(center: o, radius: 12)), it, glow: glow, forceSolid: true);
        _stroke(c, Path()..moveTo(o.dx - 5, o.dy)..lineTo(o.dx - 1.5, o.dy + 4)..lineTo(o.dx + 5.5, o.dy - 4), it,
            glow: glow, forceSolid: true);
      }
      default:
        return; // bilinmeyen öge: sessizce atla (eski uygulama sürümü yeni sunucu verisiyle çökmesin)
    }
  }

  Path _polyline(Size s, List<List<double>> pts) {
    final path = Path()..moveTo(pts[0][0] * s.width, pts[0][1] * s.height);
    for (final p in pts.skip(1)) {
      path.lineTo(p[0] * s.width, p[1] * s.height);
    }
    return path;
  }

  void _drawSheen(Canvas c, Size s, GuideItem it) {
    final pts = it.points;
    if (pts == null || pts.length < 2 || progress < 1) return;
    for (final m in _polyline(s, pts).computeMetrics()) {
      final seg = m.length * .07;
      final start = (m.length + seg) * sheen! - seg;
      final part = m.extractPath(math.max(0, start), math.min(m.length, start + seg));
      c.drawPath(
        part,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.6
          ..strokeCap = StrokeCap.round
          ..color = Colors.white
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 2),
      );
    }
  }

  @override
  bool shouldRepaint(covariant GuidePainter old) =>
      old.items != items ||
      old.progress != progress ||
      old.sheen != sheen ||
      old.glowAt != glowAt ||
      old.faint != faint ||
      old.onLight != onLight ||
      old.pen != pen;
}

/// Karartma: odak bölgesi dışını hafifçe karartır (dim_outside).
class DimPainter extends CustomPainter {
  DimPainter(this.box);

  final List<double> box;

  @override
  void paint(Canvas canvas, Size size) {
    final hole = RRect.fromRectAndRadius(
      Rect.fromLTRB(box[0] * size.width, box[1] * size.height, box[2] * size.width, box[3] * size.height),
      const Radius.circular(16),
    );
    final path = Path()
      ..fillType = PathFillType.evenOdd
      ..addRect(Offset.zero & size)
      ..addRRect(hole);
    canvas.drawPath(path, Paint()..color = const Color(0x802E266E));
  }

  @override
  bool shouldRepaint(covariant DimPainter old) => old.box != box;
}

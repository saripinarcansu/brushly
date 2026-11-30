// Ders verisi: backend'in ürettiği lesson.json (bkz. backend/evals/export_demo_lesson.py).
// Alan adları backend şemalarıyla (schemas/plan.py, schemas/overlay.py) birebir aynıdır.
// Koordinatlar 0..1 (görsele göre); kutu = [x0, y0, x1, y1].

List<double>? _nums(Object? v) => v is List ? v.map((e) => (e as num).toDouble()).toList() : null;

class Lesson {
  Lesson({
    required this.id,
    required this.title,
    required this.level,
    required this.technique,
    required this.language,
    required this.imageWidth,
    required this.imageHeight,
    required this.layers,
    required this.steps,
    required this.overlays,
    required this.summary,
    this.materials = const [],
    this.tools = const [],
    this.subjectBox,
    this.subjectSummary = '',
    this.objects = const [],
  });

  /// "Yardım" için görseldeki nesneler (Türkçe ad + kutu + varsa gerçek dış hat); eski derslerde boş.
  final List<LessonObject> objects;

  LessonObject? objectById(String? id) {
    for (final o in objects) {
      if (o.id == id) return o;
    }
    return null;
  }

  /// "Çizimimi kontrol et" için: referanstaki ana öznenin kutusu [x0,y0,x1,y1] (0..1) ve kısa özet (İngilizce).
  final List<double>? subjectBox;
  final String subjectSummary;

  final String id, title, level, technique, language, summary;
  final List<String> materials; // malzeme listesi (tools paketi varsa ondan, yoksa plandan)
  final List<StepTool> tools; // adım adım malzeme rehberi (STATE 1.1); eski derslerde boş
  final int imageWidth, imageHeight;
  final Map<String, String> layers; // katman adı -> dosya adı
  final List<PlanStep> steps;
  final List<StepOverlay> overlays;

  double get aspect => imageWidth / imageHeight;

  /// [i]. adımın (0'dan) malzeme önerisi; yoksa null.
  StepTool? toolAt(int i) {
    for (final t in tools) {
      if (t.stepIndex == i + 1) return t;
    }
    return null;
  }

  factory Lesson.fromJson(Map<String, dynamic> j) {
    final plan = j['plan'] as Map<String, dynamic>;
    final overlay = j['overlay'] as Map<String, dynamic>;
    final image = j['image'] as Map<String, dynamic>;
    final tools = j['tools'] as Map<String, dynamic>?;
    final subject = j['subject'] as Map<String, dynamic>?;
    final box = subject?['box'] as List?;
    return Lesson(
      id: j['id'] as String,
      title: j['title'] as String? ?? '',
      level: j['level'] as String? ?? plan['level'] as String,
      technique: j['technique'] as String? ?? plan['technique'] as String,
      language: j['language'] as String? ?? plan['language'] as String,
      summary: plan['summary'] as String? ?? '',
      imageWidth: (image['width'] as num).toInt(),
      imageHeight: (image['height'] as num).toInt(),
      layers: (j['layers'] as Map<String, dynamic>).map((k, v) => MapEntry(k, v as String)),
      steps: (plan['steps'] as List).map((s) => PlanStep.fromJson(s as Map<String, dynamic>)).toList(),
      overlays: (overlay['steps'] as List).map((s) => StepOverlay.fromJson(s as Map<String, dynamic>)).toList(),
      materials: ((tools?['materials'] ?? plan['materials']) as List? ?? const []).map((e) => e as String).toList(),
      tools: ((tools?['steps'] as List?) ?? const []).map((e) => StepTool.fromJson(e as Map<String, dynamic>)).toList(),
      subjectBox: box != null && box.length == 4 ? [for (final v in box) (v as num).toDouble()] : null,
      subjectSummary: subject?['summary'] as String? ?? '',
      objects: ((j['objects'] as List?) ?? const []).map((e) => LessonObject.fromJson(e as Map<String, dynamic>)).toList(),
    );
  }
}

/// Görseldeki bir nesne (backend assemble.lesson_objects): yeri KOD/CV'den gelir, AI yalnız "hangisi" der.
class LessonObject {
  const LessonObject({required this.id, required this.label, required this.role, required this.box, this.outline});

  final String id, label, role;
  final List<double> box; // [x0,y0,x1,y1] 0..1
  final List<List<double>>? outline; // gerçek dış hat (0..1), yoksa null

  factory LessonObject.fromJson(Map<String, dynamic> j) => LessonObject(
        id: j['id'] as String,
        label: j['label'] as String? ?? '',
        role: j['role'] as String? ?? '',
        box: [for (final v in (j['box'] as List? ?? const [0, 0, 1, 1])) (v as num).toDouble()],
        outline: (j['outline'] as List?)
            ?.map((p) => [for (final v in p as List) (v as num).toDouble()])
            .toList(),
      );
}

class PlanStep {
  PlanStep({
    required this.index,
    required this.title,
    required this.instruction,
    required this.stepType,
    required this.guideLayer,
    required this.tip,
    required this.commonMistake,
  });

  final int index;
  final String title, instruction, stepType, guideLayer, tip, commonMistake;

  factory PlanStep.fromJson(Map<String, dynamic> j) => PlanStep(
        index: (j['index'] as num).toInt(),
        title: j['title'] as String? ?? '',
        instruction: j['instruction'] as String? ?? '',
        stepType: j['step_type'] as String? ?? 'setup',
        guideLayer: j['guide_layer'] as String? ?? 'none',
        tip: j['tip'] as String? ?? '',
        commonMistake: j['common_mistake'] as String? ?? '',
      );
}

class StepOverlay {
  StepOverlay({
    required this.stepIndex,
    required this.stepType,
    required this.items,
    required this.chips,
    required this.dimOutside,
    required this.toneStrip,
    required this.proximityGlow,
    this.sequence = const [],
  });

  final int stepIndex;
  final String stepType;
  final List<GuideItem> items;
  final List<GuideChip> chips;
  final List<double>? dimOutside;
  final bool toneStrip, proximityGlow;
  final List<DrawStage> sequence; // "Nasıl çizilir?" sırası; eski derslerde boş

  factory StepOverlay.fromJson(Map<String, dynamic> j) => StepOverlay(
        stepIndex: (j['step_index'] as num).toInt(),
        stepType: j['step_type'] as String? ?? 'setup',
        items: ((j['items'] as List?) ?? const []).map((e) => GuideItem.fromJson(e as Map<String, dynamic>)).toList(),
        chips: ((j['chips'] as List?) ?? const []).map((e) => GuideChip.fromJson(e as Map<String, dynamic>)).toList(),
        dimOutside: _nums(j['dim_outside']),
        toneStrip: j['tone_strip'] as bool? ?? false,
        proximityGlow: j['proximity_glow'] as bool? ?? false,
        sequence: ((j['sequence'] as List?) ?? const []).map((e) => DrawStage.fromJson(e as Map<String, dynamic>)).toList(),
      );
}

/// "Nasıl çizilir?" aşaması (backend app/ai/overlay/sequence.py): bu aşamada sırayla çizilen ögeler + kısa not.
class DrawStage {
  const DrawStage({required this.items, required this.text});

  final List<int> items; // StepOverlay.items içindeki sıra numaraları
  final String text;

  factory DrawStage.fromJson(Map<String, dynamic> j) => DrawStage(
        items: ((j['items'] as List?) ?? const []).map((e) => (e as num).toInt()).toList(),
        text: j['text'] as String? ?? '',
      );
}

class GuideItem {
  GuideItem({
    required this.kind,
    this.objectId,
    this.style = 'solid',
    this.emphasis = 'normal',
    this.bbox,
    this.center,
    this.radii,
    this.points,
    this.text,
  });

  final String kind; // grid_thirds, box_handles, fit_ellipse, axis_line, contour_trace, ...
  final String? objectId, text;
  final String style; // solid | dashed
  final String emphasis; // normal | soft | focus
  final List<double>? bbox, center, radii;
  final List<List<double>>? points;

  bool get dashed => style == 'dashed';
  bool get soft => emphasis == 'soft';
  bool get focus => emphasis == 'focus';

  factory GuideItem.fromJson(Map<String, dynamic> j) => GuideItem(
        kind: j['kind'] as String,
        objectId: j['object_id'] as String?,
        style: j['style'] as String? ?? 'solid',
        emphasis: j['emphasis'] as String? ?? 'normal',
        bbox: _nums(j['bbox']),
        center: _nums(j['center']),
        radii: _nums(j['radii']),
        points: (j['points'] as List?)?.map((p) => _nums(p)!).toList(),
        text: j['text'] as String?,
      );
}

class GuideChip {
  GuideChip({required this.text, required this.anchor, required this.placement, this.index});

  final String text;
  final String? index; // "01", "02"...
  final List<double> anchor; // [x, y] 0..1
  final String placement; // above | below | left | right

  factory GuideChip.fromJson(Map<String, dynamic> j) => GuideChip(
        text: j['text'] as String? ?? '',
        index: j['index'] as String?,
        anchor: _nums(j['anchor']) ?? const [0.5, 0.5],
        placement: j['placement'] as String? ?? 'above',
      );
}

/// Bir adımın malzeme önerisi (backend app/ai/tools/pencil.py `StepTool`).
class StepTool {
  StepTool({required this.stepIndex, this.pencil, this.pressure, this.note = '', this.tones = const {}});

  final int stepIndex; // 1'den başlar
  final String? pencil; // ör. "2H", "8B"; null = kalem önerisi yok
  final String? pressure; // very_light | light | medium | firm
  final String note;
  final Map<String, String?> tones; // ton adımında: light/mid/dark -> kalem (null = kâğıdın beyazı)

  factory StepTool.fromJson(Map<String, dynamic> j) => StepTool(
        stepIndex: (j['step_index'] as num).toInt(),
        pencil: j['pencil'] as String?,
        pressure: j['pressure'] as String?,
        note: j['note'] as String? ?? '',
        tones: {
          for (final t in (j['tones'] as List?) ?? const [])
            (t as Map<String, dynamic>)['tone'] as String: t['pencil'] as String?,
        },
      );
}

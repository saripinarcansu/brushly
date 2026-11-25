import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/paint_background.dart';
import '../../history/data/history.dart';
import '../data/lesson_models.dart';
import '../data/lesson_repository.dart';
import 'widgets/guide_layer.dart';
import 'widgets/guide_stage.dart';
import 'widgets/step_card.dart';

/// Adım ekranı (tasarım: Main.dc.html). Ders verisi lessonProvider'dan gelir.
/// [initialStep] 0'dan başlar (Geçmiş'ten "kaldığın yerden devam": `/lesson/006?adim=3`).
class LessonPage extends ConsumerWidget {
  const LessonPage({super.key, required this.lessonId, this.initialStep = 0});

  final String lessonId;
  final int initialStep;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final lesson = ref.watch(lessonProvider(lessonId));
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: PaintBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: lesson.when(
                data: (l) => _LessonView(
                  lesson: l,
                  assetDir: ref.read(lessonRepositoryProvider).assetDir(lessonId),
                  initialStep: initialStep,
                  onStep: (i) => ref.read(historyProvider.notifier).visit(id: l.id, title: l.title, step: i, total: l.steps.length),
                ),
                loading: () => const Center(child: CircularProgressIndicator(color: BrushlyColors.sun)),
                error: (e, _) => Center(
                  child: GlassPanel(
                    child: Text('Ders açılamadı.\n$e', textAlign: TextAlign.center, style: const TextStyle(color: BrushlyColors.ink)),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

const _levelTr = {'beginner': 'BAŞLANGIÇ', 'intermediate': 'ORTA SEVİYE', 'advanced': 'İLERİ', 'professional': 'PROFESYONEL'};
const _techTr = {
  'pencil': 'KURŞUN KALEM',
  'charcoal': 'KÖMÜR',
  'ink': 'MÜREKKEP',
  'watercolor': 'SULUBOYA',
  'colored_pencil': 'RENKLİ KALEM',
};

class _LessonView extends StatefulWidget {
  const _LessonView({required this.lesson, required this.assetDir, required this.initialStep, required this.onStep});

  final Lesson lesson;
  final String assetDir;
  final int initialStep;
  final ValueChanged<int> onStep; // Geçmiş'e "bu adımdayım" bildirir

  @override
  State<_LessonView> createState() => _LessonViewState();
}

class _LessonViewState extends State<_LessonView> {
  late int _index = widget.initialStep.clamp(0, widget.lesson.steps.length - 1);
  GuideLayerChoice? _layerOverride; // null = adımın kendi katmanı
  bool _guidesOn = true;

  Lesson get l => widget.lesson;

  @override
  void initState() {
    super.initState();
    // Çizim (build) sırasında başka bir durumu değiştirmemek için bir sonraki kareye bırakılır.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) widget.onStep(_index);
    });
  }

  GuideLayerChoice _defaultLayer(String guideLayer) => switch (guideLayer) {
        'lineart_main' || 'lineart_detail' => GuideLayerChoice.line,
        'value_map' => GuideLayerChoice.value,
        _ => GuideLayerChoice.reference,
      };

  void _go(int i) {
    setState(() {
      _index = i.clamp(0, l.steps.length - 1);
      _layerOverride = null; // yeni adımda o adımın önerdiği katmana dön
    });
    widget.onStep(_index);
  }

  void _soon(String what) => ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text('$what yakında geliyor.'), behavior: SnackBarBehavior.floating));

  @override
  Widget build(BuildContext context) {
    final step = l.steps[_index];
    final overlay = l.overlays[_index];
    final layer = _layerOverride ?? _defaultLayer(step.guideLayer);
    final last = _index == l.steps.length - 1;
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 10, 16, 12),
      child: Column(
        children: [
          _TopBar(
            title: l.title,
            subtitle: '${_levelTr[l.level] ?? l.level.toUpperCase()} · ${_techTr[l.technique] ?? l.technique.toUpperCase()}',
            guidesOn: _guidesOn,
            onBack: () => context.canPop() ? context.pop() : context.go('/'), // Kütüphane/Geçmiş'ten geldiyse oraya döner
            onToggleGuides: () => setState(() => _guidesOn = !_guidesOn),
          ),
          const SizedBox(height: 10),
          Expanded(
            child: SingleChildScrollView(
              child: Column(
                children: [
                  GuideStage(
                    lesson: l,
                    assetDir: widget.assetDir,
                    stepIndex: _index,
                    layer: layer,
                    guidesOn: _guidesOn,
                  ),
                  const SizedBox(height: 10),
                  _LayerSelector(value: layer, onChanged: (v) => setState(() => _layerOverride = v)),
                  const SizedBox(height: 10),
                  StepCard(
                    step: step,
                    overlay: overlay,
                    index: _index,
                    total: l.steps.length,
                    tool: l.toolAt(_index),
                    materials: l.materials,
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 10),
          _BottomBar(
            canBack: _index > 0,
            last: last,
            onHelp: () => _soon('Yardım AI'),
            onBack: () => _go(_index - 1),
            onNext: last ? () => context.push('/lesson/${l.id}/check') : () => _go(_index + 1),
          ),
        ],
      ),
    );
  }
}

class _TopBar extends StatelessWidget {
  const _TopBar({
    required this.title,
    required this.subtitle,
    required this.guidesOn,
    required this.onBack,
    required this.onToggleGuides,
  });

  final String title, subtitle;
  final bool guidesOn;
  final VoidCallback onBack, onToggleGuides;

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      radius: BrushlyRadii.bar,
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
      child: Row(
        children: [
          IconButton(tooltip: 'Geri', icon: const Icon(Icons.arrow_back_rounded, color: BrushlyColors.ink), onPressed: onBack),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: BrushlyColors.ink)),
                Text(subtitle, maxLines: 1, overflow: TextOverflow.ellipsis, style: BrushlyTheme.mono(size: 10, spacing: 1.6)),
              ],
            ),
          ),
          IconButton(
            tooltip: guidesOn ? 'Rehberi gizle' : 'Rehberi göster',
            icon: Icon(guidesOn ? Icons.visibility_outlined : Icons.visibility_off_outlined, color: BrushlyColors.ink),
            onPressed: onToggleGuides,
          ),
        ],
      ),
    );
  }
}

class _LayerSelector extends StatelessWidget {
  const _LayerSelector({required this.value, required this.onChanged});

  final GuideLayerChoice value;
  final ValueChanged<GuideLayerChoice> onChanged;

  static const _labels = {
    GuideLayerChoice.reference: 'Referans',
    GuideLayerChoice.line: 'Çizgi',
    GuideLayerChoice.value: 'Değer',
    GuideLayerChoice.blank: 'Boş',
  };

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      dark: true,
      radius: BrushlyRadii.pill,
      padding: const EdgeInsets.all(4),
      child: Row(
        children: [
          for (final c in GuideLayerChoice.values)
            Expanded(
              child: GestureDetector(
                onTap: () => onChanged(c),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 220),
                  padding: const EdgeInsets.symmetric(vertical: 8),
                  decoration: c == value
                      ? BoxDecoration(
                          borderRadius: BorderRadius.circular(BrushlyRadii.pill),
                          gradient: const LinearGradient(
                            begin: Alignment.topCenter,
                            end: Alignment.bottomCenter,
                            colors: [BrushlyColors.ctaTop, BrushlyColors.ctaMid, BrushlyColors.ctaBottom],
                          ),
                        )
                      : null,
                  alignment: Alignment.center,
                  child: Text(
                    _labels[c]!,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: c == value ? BrushlyColors.ctaText : BrushlyColors.ivory,
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _BottomBar extends StatelessWidget {
  const _BottomBar({
    required this.canBack,
    required this.last,
    required this.onHelp,
    required this.onBack,
    required this.onNext,
  });

  final bool canBack, last;
  final VoidCallback onHelp, onBack, onNext;

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      radius: BrushlyRadii.bottomBar,
      padding: const EdgeInsets.all(8),
      child: LayoutBuilder(builder: (context, box) {
        // Dar ekranda (ya da son adımda uzun düğme yazısı varken) "Yardım" yalnız simge olur.
        final showLabel = !last && box.maxWidth >= 330;
        return Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          if (showLabel)
            TextButton.icon(
              onPressed: onHelp,
              icon: const Icon(Icons.auto_awesome, size: 18, color: BrushlyColors.amber),
              label: const Text('Yardım', style: TextStyle(color: BrushlyColors.ink, fontWeight: FontWeight.w600)),
            )
          else
            IconButton(
              tooltip: 'Yardım',
              onPressed: onHelp,
              icon: const Icon(Icons.auto_awesome, size: 20, color: BrushlyColors.amber),
            ),
          const Spacer(),
          IconButton(
            tooltip: 'Önceki adım',
            onPressed: canBack ? onBack : null,
            icon: Icon(Icons.arrow_back_rounded, color: canBack ? BrushlyColors.ink : BrushlyColors.inkMuted.withValues(alpha: .4)),
          ),
          const SizedBox(width: 4),
          Flexible(
            flex: 8,
            child: CtaButton(
              label: last ? 'Çizimimi kontrol et' : 'İleri',
              icon: last ? Icons.check_rounded : Icons.arrow_forward_rounded,
              onPressed: onNext,
            ),
          ),
        ],
      );
      }),
    );
  }
}

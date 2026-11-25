import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/api/api.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/paint_background.dart';
import '../../lesson/data/lesson_models.dart';
import '../../lesson/data/lesson_repository.dart';
import '../../library/data/catalog.dart';
import '../../upload/data/upload_notice.dart';
import '../../upload/presentation/upload_page.dart';
import '../data/check_api.dart';

/// Phase 10 — "Çizimimi kontrol et": kâğıttaki çizimin fotoğrafı -> öğretmen geri bildirimi.
class CheckPage extends ConsumerWidget {
  const CheckPage({super.key, required this.lessonId});

  final String lessonId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final lesson = ref.watch(lessonProvider(lessonId));
    final notice = uploadNotice(kUploadTier, 'tr');
    final acked = ref.watch(uploadAckProvider) || !notice.ackRequired;
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: PaintBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 10, 16, 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    GlassPanel(
                      radius: BrushlyRadii.bar,
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
                      child: Row(children: [
                        IconButton(
                          tooltip: 'Geri',
                          icon: const Icon(Icons.arrow_back_rounded, color: BrushlyColors.ink),
                          onPressed: () => context.canPop() ? context.pop() : context.go('/'),
                        ),
                        const Expanded(
                          child: Text('Çizimimi kontrol et',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: BrushlyColors.ink)),
                        ),
                      ]),
                    ),
                    const SizedBox(height: 12),
                    Expanded(
                      child: SingleChildScrollView(
                        child: lesson.when(
                          loading: () => const Center(child: CircularProgressIndicator(color: BrushlyColors.sun)),
                          error: (e, _) => GlassPanel(child: Text('Ders açılamadı.\n${apiErrorMessage(e)}')),
                          data: (l) => acked
                              ? _CheckFlow(lesson: l)
                              : NoticeCard(notice: notice, onConfirm: () => ref.read(uploadAckProvider.notifier).accept()),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _CheckFlow extends ConsumerStatefulWidget {
  const _CheckFlow({required this.lesson});

  final Lesson lesson;

  @override
  ConsumerState<_CheckFlow> createState() => _CheckFlowState();
}

class _CheckFlowState extends ConsumerState<_CheckFlow> {
  List<int>? _bytes;
  Widget? _preview;
  String _name = 'cizim.jpg';
  bool _busy = false;
  String? _error;
  CheckResponse? _response;

  Future<void> _pick(ImageSource source) async {
    setState(() => _error = null);
    try {
      final x = await ImagePicker().pickImage(source: source);
      if (x == null) return;
      final bytes = await x.readAsBytes();
      if (!mounted) return;
      setState(() {
        _bytes = bytes;
        _preview = Image.memory(bytes, fit: BoxFit.contain);
        _name = x.name.isEmpty ? 'cizim.jpg' : x.name;
        _response = null;
      });
    } catch (_) {
      if (mounted) setState(() => _error = 'Fotoğraf açılamadı. Tekrar dene.');
    }
  }

  Future<void> _check() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await ref.read(checkApiProvider).check(
            lesson: widget.lesson,
            drawing: _bytes!,
            drawingName: _name,
            acknowledged: ref.read(uploadAckProvider),
          );
      if (mounted) setState(() => _response = r);
    } catch (e) {
      if (mounted) setState(() => _error = apiErrorMessage(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _reset() => setState(() {
        _bytes = null;
        _preview = null;
        _response = null;
        _error = null;
      });

  @override
  Widget build(BuildContext context) {
    if (_response != null) return _ResultView(response: _response!, onRetry: _reset);
    return GlassPanel(
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(widget.lesson.title.isEmpty ? 'DERS' : trUpper(widget.lesson.title), style: BrushlyTheme.mono(size: 11)),
          const SizedBox(height: 8),
          Text(_bytes == null ? 'Çiziminin fotoğrafını çek' : 'Fotoğraf hazır',
              style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
          const SizedBox(height: 10),
          if (_bytes == null) ...[
            const _Tip(icon: Icons.crop_free_rounded, text: 'Kâğıdın tamamı kadrajda olsun, kenarları görünsün.'),
            const _Tip(icon: Icons.wb_sunny_outlined, text: 'İyi ışıkta çek; kâğıdın üstüne gölgen düşmesin.'),
            const _Tip(icon: Icons.layers_outlined, text: 'Kâğıdı koyu bir zemine koyarsan daha iyi ölçerim.'),
            const SizedBox(height: 14),
            Row(children: [
              Expanded(child: _SourceButton(icon: Icons.photo_camera_outlined, label: 'Fotoğraf çek', onTap: () => _pick(ImageSource.camera))),
              const SizedBox(width: 12),
              Expanded(child: _SourceButton(icon: Icons.photo_library_outlined, label: 'Galeriden', onTap: () => _pick(ImageSource.gallery))),
            ]),
          ] else ...[
            ClipRRect(
              borderRadius: BorderRadius.circular(18),
              child: ConstrainedBox(constraints: const BoxConstraints(maxHeight: 320), child: Center(child: _preview)),
            ),
            const SizedBox(height: 16),
            Row(children: [
              TextButton(
                onPressed: _busy ? null : _reset,
                child: const Text('Başka fotoğraf', style: TextStyle(color: BrushlyColors.ink, fontWeight: FontWeight.w600)),
              ),
              const Spacer(),
              Flexible(
                flex: 6,
                child: CtaButton(
                  label: _busy ? 'İnceleniyor…' : 'Kontrol et',
                  icon: Icons.auto_awesome,
                  onPressed: _busy ? null : _check,
                ),
              ),
            ]),
            if (_busy)
              const Padding(
                padding: EdgeInsets.only(top: 12),
                child: Text('Çizimini referansla karşılaştırıyorum; 10-20 saniye sürebilir.',
                    style: TextStyle(fontSize: 13.5, color: BrushlyColors.inkMuted)),
              ),
          ],
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(top: 12),
              child: Text(_error!, style: const TextStyle(fontSize: 13.5, height: 1.35, color: Color(0xFF8A2E25))),
            ),
        ],
      ),
    );
  }
}

class _Tip extends StatelessWidget {
  const _Tip({required this.icon, required this.text});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, size: 19, color: BrushlyColors.periwinkle),
        const SizedBox(width: 10),
        Expanded(child: Text(text, style: const TextStyle(fontSize: 14.5, height: 1.4, color: BrushlyColors.ink2))),
      ]),
    );
  }
}

class _SourceButton extends StatelessWidget {
  const _SourceButton({required this.icon, required this.label, required this.onTap});

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      type: MaterialType.transparency,
      child: InkWell(
        borderRadius: BorderRadius.circular(20),
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 18),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(20),
            color: const Color(0x66FFFFFF),
            border: Border.all(color: const Color(0x99FFFFFF)),
          ),
          child: Column(children: [
            Icon(icon, size: 28, color: BrushlyColors.periwinkle),
            const SizedBox(height: 6),
            Text(label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: BrushlyColors.ink)),
          ]),
        ),
      ),
    );
  }
}

const _criterionTr = {'proportion': 'Oran ve yerleşim', 'edges': 'Kenarlar ve çizgi', 'values': 'Işık ve gölge'};
const _criterionIcon = {'proportion': Icons.straighten_rounded, 'edges': Icons.gesture_rounded, 'values': Icons.contrast_rounded};
const _ratingTr = {'good': 'İyi', 'developing': 'Gelişiyor', 'work_on': 'Üzerinde çalış'};
// Açık cam zeminde okunabilsin diye koyu tonlar (sarı yazı açık zeminde kayboluyordu, kullanıcı ekranı 2026-11-25).
const _ratingColor = {'good': BrushlyColors.pine, 'developing': Color(0xFF8A5A00), 'work_on': Color(0xFFA04A32)};

class _ResultView extends StatelessWidget {
  const _ResultView({required this.response, required this.onRetry});

  final CheckResponse response;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final r = response.result;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (response.paperJpeg.isNotEmpty) _PaperWithMarkers(response: response),
        const SizedBox(height: 12),
        GlassPanel(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(r.ok ? 'ÖĞRETMENİNİN NOTU' : 'BİR ŞEY DİKKATİMİ ÇEKTİ', style: BrushlyTheme.mono(size: 11)),
              const SizedBox(height: 8),
              Text(r.summary, style: const TextStyle(fontSize: 17, height: 1.4, fontWeight: FontWeight.w600, color: BrushlyColors.ink)),
              if (r.ok) ...[
                const SizedBox(height: 14),
                for (final c in r.criteria) _CriterionRow(c: c),
                if (r.findings.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  Text('ÖLÇÜMLER', style: BrushlyTheme.mono(size: 10)),
                  for (final f in r.findings) _Line(icon: Icons.square_foot_rounded, color: BrushlyColors.periwinkle, text: f),
                ],
                if (r.strengths.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  Text('GÜZEL OLANLAR', style: BrushlyTheme.mono(size: 10)),
                  for (final s in r.strengths) _Line(icon: Icons.check_circle_rounded, color: BrushlyColors.pine, text: s),
                ],
                if (r.improvements.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  Text('BİR DAHAKİNE', style: BrushlyTheme.mono(size: 10)),
                  for (var i = 0; i < r.improvements.length; i++) _Numbered(n: i + 1, text: r.improvements[i].text),
                ],
                if (r.nextStep.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  _Line(icon: Icons.flag_rounded, color: BrushlyColors.amber, text: r.nextStep),
                ],
              ],
              const SizedBox(height: 16),
              Row(children: [
                TextButton(
                  onPressed: onRetry,
                  child: const Text('Yeni fotoğraf', style: TextStyle(color: BrushlyColors.ink, fontWeight: FontWeight.w600)),
                ),
                const Spacer(),
                Flexible(flex: 6, child: CtaButton(label: 'Bitir', icon: Icons.check_rounded, onPressed: () => context.go('/'))),
              ]),
            ],
          ),
        ),
      ],
    );
  }
}

/// Düzleştirilmiş kâğıt + öneri numaraları (yalnız bir bölgeyi gösteren önerilerde).
class _PaperWithMarkers extends StatelessWidget {
  const _PaperWithMarkers({required this.response});

  final CheckResponse response;

  @override
  Widget build(BuildContext context) {
    final imps = response.result.ok ? response.result.improvements : const <CheckImprovement>[];
    return GlassPanel(
      padding: const EdgeInsets.all(8),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(16),
        child: LayoutBuilder(builder: (context, box) {
          return Stack(children: [
            Image.memory(response.paperJpeg, width: box.maxWidth, fit: BoxFit.fitWidth),
            Positioned.fill(
              child: LayoutBuilder(builder: (context, area) {
                return Stack(children: [
                  for (var i = 0; i < imps.length; i++)
                    if (imps[i].box != null) _Marker(n: i + 1, box: imps[i].box!, size: area.biggest),
                ]);
              }),
            ),
          ]);
        }),
      ),
    );
  }
}

class _Marker extends StatelessWidget {
  const _Marker({required this.n, required this.box, required this.size});

  final int n;
  final List<double> box;
  final Size size;

  @override
  Widget build(BuildContext context) {
    final l = box[0] * size.width, t = box[1] * size.height;
    final w = (box[2] - box[0]) * size.width, h = (box[3] - box[1]) * size.height;
    return Positioned(
      left: l,
      top: t,
      width: w,
      height: h,
      child: Stack(clipBehavior: Clip.none, children: [
        Positioned.fill(
          child: DecoratedBox(
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: BrushlyColors.amber, width: 2),
              color: const Color(0x1AF6CB62),
            ),
          ),
        ),
        Positioned(left: -6, top: -6, child: _NumberBadge(n: n)),
      ]),
    );
  }
}

class _NumberBadge extends StatelessWidget {
  const _NumberBadge({required this.n});

  final int n;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 22,
      height: 22,
      alignment: Alignment.center,
      decoration: const BoxDecoration(color: BrushlyColors.amber, shape: BoxShape.circle),
      child: Text('$n', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: BrushlyColors.ctaText)),
    );
  }
}

class _CriterionRow extends StatelessWidget {
  const _CriterionRow({required this.c});

  final CheckCriterion c;

  @override
  Widget build(BuildContext context) {
    final color = _ratingColor[c.rating] ?? BrushlyColors.inkMuted;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(_criterionIcon[c.criterion] ?? Icons.circle_outlined, size: 20, color: BrushlyColors.periwinkle),
        const SizedBox(width: 10),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Flexible(
                child: Text(_criterionTr[c.criterion] ?? c.criterion,
                    style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                decoration: BoxDecoration(color: color.withValues(alpha: .16), borderRadius: BorderRadius.circular(BrushlyRadii.pill)),
                child: Text(_ratingTr[c.rating] ?? c.rating, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: color)),
              ),
            ]),
            const SizedBox(height: 2),
            Text(c.comment, style: const TextStyle(fontSize: 14, height: 1.35, color: BrushlyColors.ink2)),
          ]),
        ),
      ]),
    );
  }
}

class _Line extends StatelessWidget {
  const _Line({required this.icon, required this.color, required this.text});

  final IconData icon;
  final Color color;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, size: 18, color: color),
        const SizedBox(width: 8),
        Expanded(child: Text(text, style: const TextStyle(fontSize: 14, height: 1.35, color: BrushlyColors.ink2))),
      ]),
    );
  }
}

class _Numbered extends StatelessWidget {
  const _Numbered({required this.n, required this.text});

  final int n;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        _NumberBadge(n: n),
        const SizedBox(width: 8),
        Expanded(child: Text(text, style: const TextStyle(fontSize: 14, height: 1.35, color: BrushlyColors.ink2))),
      ]),
    );
  }
}

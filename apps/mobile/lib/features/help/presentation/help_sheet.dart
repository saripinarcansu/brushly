import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/lesson_image.dart';
import '../../lesson/data/lesson_models.dart';
import '../../library/data/catalog.dart';
import '../../upload/data/upload_notice.dart';
import '../../upload/presentation/upload_page.dart';
import '../data/help_api.dart';

/// Phase 9 — "Yardım": adımdayken öğretmene soru sor (alttan açılan cam pencere).
Future<void> showHelpSheet(BuildContext context, {required Lesson lesson, required int stepIndex, required String assetDir}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    backgroundColor: Colors.transparent,
    barrierColor: const Color(0x66261E60),
    builder: (_) => HelpSheet(lesson: lesson, stepIndex: stepIndex, assetDir: assetDir),
  );
}

/// Hazır sorular: yazmadan tek dokunuşla sorulur.
const kQuickQuestions = [
  'Bu adımı daha basit anlatır mısın?',
  'Nereden başlamalıyım?',
  'Hangi kalemle, ne kadar bastırarak?',
];

class HelpSheet extends ConsumerStatefulWidget {
  const HelpSheet({super.key, required this.lesson, required this.stepIndex, required this.assetDir});

  final Lesson lesson;
  final int stepIndex;
  final String assetDir;

  @override
  ConsumerState<HelpSheet> createState() => _HelpSheetState();
}

class _HelpSheetState extends ConsumerState<HelpSheet> {
  final _turns = <HelpTurn>[];
  final _text = TextEditingController();
  final _scroll = ScrollController();
  bool _busy = false;

  @override
  void dispose() {
    _text.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _ask(String question) async {
    final q = question.trim();
    if (q.isEmpty || _busy) return;
    final turn = HelpTurn(q);
    final history = _turns.where((t) => t.answer != null).toList();
    setState(() {
      _turns.add(turn);
      _busy = true;
      _text.clear();
    });
    _toBottom();
    try {
      turn.answer = await ref.read(helpApiProvider).ask(
            lesson: widget.lesson,
            stepIndex: widget.stepIndex,
            question: q,
            history: history,
            acknowledged: ref.read(uploadAckProvider),
          );
    } catch (e) {
      turn.error = apiErrorMessage(e);
    }
    if (!mounted) return;
    setState(() => _busy = false);
    _toBottom();
  }

  void _toBottom() => WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) {
          _scroll.animateTo(_scroll.position.maxScrollExtent,
              duration: const Duration(milliseconds: 300), curve: Curves.easeOut);
        }
      });

  @override
  Widget build(BuildContext context) {
    final notice = uploadNotice(kUploadTier, 'tr');
    final acked = ref.watch(uploadAckProvider) || !notice.ackRequired;
    final step = widget.lesson.steps[widget.stepIndex];
    final photo = '${widget.assetDir}/${widget.lesson.layers['photo'] ?? 'photo.jpg'}';
    final media = MediaQuery.of(context);
    return Padding(
      padding: EdgeInsets.only(bottom: media.viewInsets.bottom), // klavye açılınca pencere yukarı kalkar
      child: Align(
        alignment: Alignment.bottomCenter,
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: 480, maxHeight: media.size.height * .86),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(10, 0, 10, 10),
            child: GlassPanel(
              radius: BrushlyRadii.card,
              padding: const EdgeInsets.fromLTRB(16, 10, 16, 14),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Center(
                    child: Container(
                      width: 40,
                      height: 4,
                      decoration: BoxDecoration(color: const Color(0x552A2460), borderRadius: BorderRadius.circular(2)),
                    ),
                  ),
                  const SizedBox(height: 10),
                  Row(children: [
                    const Icon(Icons.auto_awesome_rounded, color: BrushlyColors.amber, size: 20),
                    const SizedBox(width: 8),
                    const Expanded(
                      child: Text('Öğretmene sor',
                          style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
                    ),
                    IconButton(
                      key: const Key('help_close'),
                      tooltip: 'Kapat',
                      icon: const Icon(Icons.close_rounded, color: BrushlyColors.ink),
                      onPressed: () => Navigator.of(context).pop(),
                    ),
                  ]),
                  Text('ADIM ${widget.stepIndex + 1} · ${step.title}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: BrushlyTheme.mono(size: 10.5, spacing: .6)),
                  const SizedBox(height: 10),
                  if (!acked)
                    Flexible(
                      child: SingleChildScrollView(
                        child: NoticeCard(notice: notice, onConfirm: () => ref.read(uploadAckProvider.notifier).accept()),
                      ),
                    )
                  else ...[
                    Flexible(
                      child: ListView(
                        controller: _scroll,
                        shrinkWrap: true,
                        children: [
                          if (_turns.isEmpty) const _Intro(),
                          for (final t in _turns) ...[
                            _QuestionBubble(text: t.question),
                            const SizedBox(height: 8),
                            if (t.answer != null)
                              _AnswerCard(answer: t.answer!, photo: photo, lesson: widget.lesson)
                            else if (t.error != null)
                              _ErrorCard(text: t.error!, onRetry: _busy ? null : () => _retry(t))
                            else
                              const _Thinking(),
                            const SizedBox(height: 12),
                          ],
                        ],
                      ),
                    ),
                    const SizedBox(height: 8),
                    SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: Row(children: [
                        for (final q in kQuickQuestions)
                          Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: ActionChip(
                              label: Text(q, style: const TextStyle(fontSize: 12.5, color: BrushlyColors.ink)),
                              backgroundColor: const Color(0xCCFFFBF2),
                              side: const BorderSide(color: Color(0x332A2460)),
                              shape: const StadiumBorder(),
                              onPressed: _busy ? null : () => _ask(q),
                            ),
                          ),
                      ]),
                    ),
                    const SizedBox(height: 8),
                    Row(children: [
                      Expanded(
                        child: TextField(
                          key: const Key('help_input'),
                          controller: _text,
                          enabled: !_busy,
                          maxLength: 300,
                          minLines: 1,
                          maxLines: 3,
                          textInputAction: TextInputAction.send,
                          onSubmitted: _ask,
                          decoration: InputDecoration(
                            hintText: 'Sorunu yaz… (ör. Burnu nasıl çizerim?)',
                            counterText: '',
                            isDense: true,
                            filled: true,
                            fillColor: const Color(0xD9FFFDF7),
                            contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
                            border: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(18), borderSide: const BorderSide(color: Color(0x332A2460))),
                            enabledBorder: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(18), borderSide: const BorderSide(color: Color(0x332A2460))),
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      IconButton.filled(
                        key: const Key('help_send'),
                        tooltip: 'Gönder',
                        style: IconButton.styleFrom(backgroundColor: BrushlyColors.sun, foregroundColor: BrushlyColors.ink),
                        onPressed: _busy ? null : () => _ask(_text.text),
                        icon: const Icon(Icons.send_rounded),
                      ),
                    ]),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  void _retry(HelpTurn t) {
    setState(() => _turns.remove(t));
    _ask(t.question);
  }
}

class _Intro extends StatelessWidget {
  const _Intro();

  @override
  Widget build(BuildContext context) {
    return const Padding(
      padding: EdgeInsets.only(bottom: 4),
      child: Text(
        'Bu adımda takıldığın yeri sor: ne çizeceğini, nereden başlayacağını ya da hangi kalemi kullanacağını. '
        'Aşağıdaki hazır sorulardan birine de dokunabilirsin.',
        style: TextStyle(fontSize: 14, height: 1.4, color: BrushlyColors.ink2),
      ),
    );
  }
}

class _QuestionBubble extends StatelessWidget {
  const _QuestionBubble({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.centerRight,
      child: Container(
        constraints: const BoxConstraints(maxWidth: 320),
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: const Color(0xFFFFE9A8),
          borderRadius: BorderRadius.circular(16).copyWith(bottomRight: const Radius.circular(4)),
        ),
        child: Text(text, style: const TextStyle(fontSize: 14, color: BrushlyColors.ink)),
      ),
    );
  }
}

class _AnswerCard extends StatelessWidget {
  const _AnswerCard({required this.answer, required this.photo, required this.lesson});

  final HelpAnswer answer;
  final String photo;
  final Lesson lesson;

  @override
  Widget build(BuildContext context) {
    final target = answer.ok ? lesson.objectById(answer.objectId) : null;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0xE6FFFDF7),
        borderRadius: BorderRadius.circular(16).copyWith(topLeft: const Radius.circular(4)),
        border: Border.all(color: const Color(0x222A2460)),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(answer.answer, style: const TextStyle(fontSize: 14.5, height: 1.4, color: BrushlyColors.ink)),
        if (answer.tips.isNotEmpty) ...[
          const SizedBox(height: 8),
          for (var i = 0; i < answer.tips.length; i++)
            Padding(
              padding: const EdgeInsets.only(top: 4),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Container(
                  width: 20,
                  height: 20,
                  alignment: Alignment.center,
                  decoration: const BoxDecoration(color: BrushlyColors.sun, shape: BoxShape.circle),
                  child: Text('${i + 1}', style: BrushlyTheme.mono(size: 10.5, color: BrushlyColors.ink)),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(answer.tips[i], style: const TextStyle(fontSize: 13.5, height: 1.35, color: BrushlyColors.ink2)),
                ),
              ]),
            ),
        ],
        if (target != null) ...[
          const SizedBox(height: 10),
          Text('BURAYA BAK · ${trUpper(target.label)}', style: BrushlyTheme.mono(size: 10, spacing: .6)),
          const SizedBox(height: 4),
          _LookHere(photo: photo, target: target, aspect: lesson.aspect),
        ],
      ]),
    );
  }
}

/// Referans görselin küçük hali + cevabın anlattığı parça: gerçek dış hattı (varsa) ya da kutusu, sarı ve ışıltılı.
/// Görsel en-boy oranıyla sarılır: çizgi ile resim birebir üst üste gelir (kenar boşluğu kayması olmaz).
class _LookHere extends StatelessWidget {
  const _LookHere({required this.photo, required this.target, required this.aspect});

  final String photo;
  final LessonObject target;
  final double aspect;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: ConstrainedBox(
        constraints: BoxConstraints(maxHeight: 200, maxWidth: 200 * aspect),
        child: AspectRatio(
          aspectRatio: aspect,
          child: ClipRRect(
            borderRadius: BorderRadius.circular(12),
            child: Stack(fit: StackFit.expand, children: [
              LessonImage(photo, fit: BoxFit.fill),
              CustomPaint(painter: _TargetPainter(target)),
            ]),
          ),
        ),
      ),
    );
  }
}

class _TargetPainter extends CustomPainter {
  _TargetPainter(this.target);

  final LessonObject target;

  @override
  void paint(Canvas canvas, Size size) {
    final pts = target.outline;
    final Path path;
    if (pts != null && pts.length >= 3) {
      path = Path()..moveTo(pts.first[0] * size.width, pts.first[1] * size.height);
      for (final p in pts.skip(1)) {
        path.lineTo(p[0] * size.width, p[1] * size.height);
      }
      path.close();
    } else {
      final b = target.box;
      final r = Rect.fromLTRB(b[0] * size.width, b[1] * size.height, b[2] * size.width, b[3] * size.height);
      path = Path()..addRRect(RRect.fromRectAndRadius(r.deflate(1), const Radius.circular(8)));
    }
    // dışı hafifçe karart: göz parçaya gitsin
    canvas.drawPath(
      Path.combine(PathOperation.difference, Path()..addRect(Offset.zero & size), path),
      Paint()..color = const Color(0x66261E60),
    );
    canvas.drawPath(path, Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 6
      ..strokeJoin = StrokeJoin.round
      ..color = const Color(0x66FFCD5A)
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4));
    canvas.drawPath(path, Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.2
      ..strokeJoin = StrokeJoin.round
      ..color = BrushlyColors.sun);
  }

  @override
  bool shouldRepaint(_TargetPainter old) => old.target != target;
}

class _Thinking extends StatelessWidget {
  const _Thinking();

  @override
  Widget build(BuildContext context) {
    return const Row(children: [
      SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2.2, color: BrushlyColors.amber)),
      SizedBox(width: 10),
      Text('Öğretmen düşünüyor…', style: TextStyle(fontSize: 13.5, color: BrushlyColors.inkMuted)),
    ]);
  }
}

class _ErrorCard extends StatelessWidget {
  const _ErrorCard({required this.text, required this.onRetry});

  final String text;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: const Color(0xE6FFF4F0), borderRadius: BorderRadius.circular(14)),
      child: Row(children: [
        Expanded(child: Text(text, style: const TextStyle(fontSize: 13.5, color: BrushlyColors.ink))),
        TextButton(onPressed: onRetry, child: const Text('Tekrar dene')),
      ]),
    );
  }
}

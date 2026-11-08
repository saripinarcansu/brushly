import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/api/api.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/paint_background.dart';
import '../data/lesson_api.dart';

/// "Dersin hazırlanıyor" ekranı: sunucudaki işi izler, bitince derse geçer.
class CreatePage extends ConsumerStatefulWidget {
  const CreatePage({super.key, required this.jobId});

  final String jobId;

  @override
  ConsumerState<CreatePage> createState() => _CreatePageState();
}

/// Ekranda gösterilen aşamalar (sunucudaki durum adlarıyla).
const _stages = [
  ('analyzing', 'Görselin inceleniyor', Icons.visibility_outlined),
  ('planning', 'Ders planın yazılıyor', Icons.menu_book_outlined),
  ('guides', 'Rehber çizgileri ve kalemler hazırlanıyor', Icons.edit_outlined),
];

class _CreatePageState extends ConsumerState<CreatePage> {
  Timer? _timer;
  JobStatus? _job;
  String? _error; // ağ hatası
  int _misses = 0;

  @override
  void initState() {
    super.initState();
    _poll();
    _timer = Timer.periodic(const Duration(milliseconds: 1500), (_) => _poll());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _poll() async {
    try {
      final j = await ref.read(lessonApiProvider).job(widget.jobId);
      if (!mounted) return;
      setState(() {
        _job = j;
        _error = null;
        _misses = 0;
      });
      if (j.done || j.failed) _timer?.cancel();
      if (j.done && j.lessonId != null) {
        ref.invalidate(serverLessonsProvider); // kütüphane yeni dersi görsün
        await Future<void>.delayed(const Duration(milliseconds: 700)); // "hazır" bir an görünsün
        if (mounted) context.go('/lesson/${j.lessonId}');
      }
    } catch (e) {
      if (!mounted) return;
      _misses++;
      if (_misses >= 4) {
        _timer?.cancel();
        setState(() => _error = apiErrorMessage(e));
      }
    }
  }

  int get _current {
    final s = _job?.status ?? 'queued';
    if (s == 'done') return _stages.length;
    final i = _stages.indexWhere((e) => e.$1 == s);
    return i < 0 ? 0 : i;
  }

  @override
  Widget build(BuildContext context) {
    final failed = _job?.failed == true || _error != null;
    final message = _error ?? _job?.message;
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: PaintBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Center(
                  child: SingleChildScrollView(
                    child: GlassPanel(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(failed ? 'BİR SORUN OLDU' : 'DERSİN HAZIRLANIYOR', style: BrushlyTheme.mono(size: 11)),
                          const SizedBox(height: 8),
                          Text(
                            failed ? 'Ders hazırlanamadı' : (_job?.done == true ? 'Dersin hazır!' : 'Birkaç saniye…'),
                            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: BrushlyColors.ink),
                          ),
                          const SizedBox(height: 16),
                          if (!failed)
                            for (var i = 0; i < _stages.length; i++)
                              _StageRow(
                                icon: _stages[i].$3,
                                label: _stages[i].$2,
                                state: i < _current ? _StageState.done : (i == _current ? _StageState.active : _StageState.waiting),
                              ),
                          if (failed && message != null)
                            Text(message, style: const TextStyle(fontSize: 15, height: 1.45, color: BrushlyColors.ink2)),
                          if (failed) ...[
                            const SizedBox(height: 18),
                            Row(children: [
                              TextButton(
                                onPressed: () => context.go('/'),
                                child: const Text('Ana sayfa', style: TextStyle(color: BrushlyColors.ink, fontWeight: FontWeight.w600)),
                              ),
                              const Spacer(),
                              Flexible(
                                flex: 6,
                                child: CtaButton(label: 'Tekrar dene', icon: Icons.refresh_rounded, onPressed: () => context.go('/upload')),
                              ),
                            ]),
                          ],
                        ],
                      ),
                    ),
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

enum _StageState { waiting, active, done }

class _StageRow extends StatelessWidget {
  const _StageRow({required this.icon, required this.label, required this.state});

  final IconData icon;
  final String label;
  final _StageState state;

  @override
  Widget build(BuildContext context) {
    final on = state != _StageState.waiting;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 7),
      child: Row(children: [
        SizedBox(
          width: 28,
          height: 28,
          child: switch (state) {
            _StageState.done => const Icon(Icons.check_circle_rounded, color: BrushlyColors.pine, size: 26),
            _StageState.active => const Padding(
                padding: EdgeInsets.all(4),
                child: CircularProgressIndicator(strokeWidth: 2.6, color: BrushlyColors.amber),
              ),
            _StageState.waiting => Icon(icon, color: BrushlyColors.inkMuted.withValues(alpha: .5), size: 22),
          },
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Text(label,
              style: TextStyle(
                fontSize: 15,
                fontWeight: state == _StageState.active ? FontWeight.w700 : FontWeight.w500,
                color: on ? BrushlyColors.ink : BrushlyColors.inkMuted,
              )),
        ),
      ]),
    );
  }
}

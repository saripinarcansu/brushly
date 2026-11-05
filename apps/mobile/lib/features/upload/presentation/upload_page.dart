import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/paint_background.dart';
import '../data/upload_notice.dart';

/// Görsel yükleme ekranı.
/// 1) Uyarı henüz onaylanmadıysa: uyarı kartı ("Okudum" kutusu işaretlenmeden düğme basılmaz).
/// 2) Onaylandıysa: görsel seçme (kamera / galeri) — gerçek seçici Phase 5'te.
class UploadPage extends ConsumerWidget {
  const UploadPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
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
                    _TopBar(onBack: () => context.go('/')),
                    const SizedBox(height: 12),
                    Expanded(
                      child: SingleChildScrollView(
                        child: AnimatedSwitcher(
                          duration: const Duration(milliseconds: 280),
                          child: acked
                              ? _PickerCard(key: const ValueKey('picker'), onReread: () => ref.read(uploadAckProvider.notifier).reset())
                              : _NoticeCard(
                                  key: const ValueKey('notice'),
                                  notice: notice,
                                  onConfirm: () => ref.read(uploadAckProvider.notifier).accept(),
                                ),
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

class _TopBar extends StatelessWidget {
  const _TopBar({required this.onBack});

  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      radius: BrushlyRadii.bar,
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
      child: Row(children: [
        IconButton(tooltip: 'Geri', icon: const Icon(Icons.arrow_back_rounded, color: BrushlyColors.ink), onPressed: onBack),
        const Expanded(
          child: Text('Görsel yükle',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: BrushlyColors.ink)),
        ),
      ]),
    );
  }
}

/// Uyarı kartı. Onay gerekiyorsa "Okudum" kutusu işaretlenmeden devam düğmesi soluk kalır.
class _NoticeCard extends StatefulWidget {
  const _NoticeCard({super.key, required this.notice, required this.onConfirm});

  final UploadNotice notice;
  final VoidCallback onConfirm;

  @override
  State<_NoticeCard> createState() => _NoticeCardState();
}

class _NoticeCardState extends State<_NoticeCard> {
  bool _read = false;

  @override
  Widget build(BuildContext context) {
    final n = widget.notice;
    final canGo = _read || !n.ackRequired;
    return GlassPanel(
      padding: const EdgeInsets.fromLTRB(18, 18, 18, 18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: [
            Container(
              width: 40,
              height: 40,
              alignment: Alignment.center,
              decoration: const BoxDecoration(color: Color(0x8CF6CB62), shape: BoxShape.circle),
              child: const Icon(Icons.info_outline_rounded, color: BrushlyColors.ctaText, size: 22),
            ),
            const SizedBox(width: 12),
            Text(n.tier == 'free_lab' ? 'DENEME SÜRÜMÜ' : 'BİLGİ', style: BrushlyTheme.mono(size: 11)),
          ]),
          const SizedBox(height: 14),
          Text(n.title, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
          const SizedBox(height: 10),
          Text(n.body, style: const TextStyle(fontSize: 15, height: 1.45, color: BrushlyColors.ink2)),
          if (n.bullets.isNotEmpty) ...[
            const SizedBox(height: 14),
            for (final b in n.bullets) _Bullet(bullet: b),
          ],
          if (n.ackRequired) ...[
            const SizedBox(height: 8),
            _ReadCheck(value: _read, onChanged: (v) => setState(() => _read = v)),
          ],
          const SizedBox(height: 14),
          Align(
            alignment: Alignment.centerRight,
            child: CtaButton(
              label: n.confirm,
              icon: Icons.check_rounded,
              onPressed: canGo ? widget.onConfirm : null,
            ),
          ),
        ],
      ),
    );
  }
}

class _Bullet extends StatelessWidget {
  const _Bullet({required this.bullet});

  final NoticeBullet bullet;

  @override
  Widget build(BuildContext context) {
    final good = bullet.good;
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.fromLTRB(10, 9, 12, 9),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(16),
        color: good ? const Color(0x473E6A5A) : const Color(0x59FFFFFF),
        border: Border.all(color: const Color(0x80FFFFFF)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(good ? Icons.check_circle_rounded : Icons.block_rounded,
              size: 20, color: good ? BrushlyColors.pine : BrushlyColors.inkMuted),
          const SizedBox(width: 10),
          Expanded(
            child: Text(bullet.text, style: const TextStyle(fontSize: 14, height: 1.35, color: BrushlyColors.ink2)),
          ),
        ],
      ),
    );
  }
}

/// "Okudum, anladım" kutusu. Yazıya dokunmak da kutuyu işaretler.
class _ReadCheck extends StatelessWidget {
  const _ReadCheck({required this.value, required this.onChanged});

  final bool value;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    return Material(
      type: MaterialType.transparency,
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: () => onChanged(!value),
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 4),
          child: Row(children: [
            Checkbox(
              value: value,
              onChanged: (v) => onChanged(v ?? false),
              activeColor: BrushlyColors.amber,
              checkColor: BrushlyColors.ctaText,
              side: const BorderSide(color: BrushlyColors.inkMuted, width: 1.6),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
            ),
            const Expanded(
              child: Text('Okudum, anladım',
                  style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: BrushlyColors.ink)),
            ),
          ]),
        ),
      ),
    );
  }
}

/// Onaydan sonra: görsel seçme. Gerçek kamera/galeri Phase 5'te.
class _PickerCard extends StatelessWidget {
  const _PickerCard({super.key, required this.onReread});

  final VoidCallback onReread;

  void _soon(BuildContext context) => ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(const SnackBar(content: Text('Görsel seçme yakında geliyor.'), behavior: SnackBarBehavior.floating));

  @override
  Widget build(BuildContext context) {
    Widget source(IconData icon, String label) => Expanded(
          child: Material(
            type: MaterialType.transparency,
            child: InkWell(
              borderRadius: BorderRadius.circular(20),
              onTap: () => _soon(context),
              child: Container(
                padding: const EdgeInsets.symmetric(vertical: 20),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(20),
                  color: const Color(0x66FFFFFF),
                  border: Border.all(color: const Color(0x99FFFFFF)),
                ),
                child: Column(children: [
                  Icon(icon, size: 30, color: BrushlyColors.periwinkle),
                  const SizedBox(height: 8),
                  Text(label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: BrushlyColors.ink)),
                ]),
              ),
            ),
          ),
        );
    return GlassPanel(
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('HAZIRSIN', style: BrushlyTheme.mono(size: 11)),
          const SizedBox(height: 8),
          const Text('Görselini seç',
              style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
          const SizedBox(height: 8),
          const Text(
            'Çizmek istediğin görseli seç; dersini adım adım hazırlayalım.',
            style: TextStyle(fontSize: 15, height: 1.45, color: BrushlyColors.ink2),
          ),
          const SizedBox(height: 16),
          Row(children: [
            source(Icons.photo_camera_outlined, 'Fotoğraf çek'),
            const SizedBox(width: 12),
            source(Icons.photo_library_outlined, 'Galeriden seç'),
          ]),
          const SizedBox(height: 10),
          Center(
            child: TextButton.icon(
              onPressed: onReread,
              icon: const Icon(Icons.info_outline_rounded, size: 18, color: BrushlyColors.inkMuted),
              label: const Text('Uyarıyı tekrar oku', style: TextStyle(color: BrushlyColors.inkMuted)),
            ),
          ),
        ],
      ),
    );
  }
}

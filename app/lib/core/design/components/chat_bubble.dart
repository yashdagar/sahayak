import 'package:material_ui/material_ui.dart';

import '../theme.dart';
import '../tokens.dart';
import 'app_icon.dart';
import 'voice_glyphs.dart';

class BubbleShape extends ShapeBorder {
  const BubbleShape({required this.mine, this.side = BorderSide.none});

  final bool mine;
  final BorderSide side;

  static const tail = 10.0;
  static const radius = 22.0;

  @override
  EdgeInsetsGeometry get dimensions => const EdgeInsets.only(bottom: tail);

  Path _path(Rect rect) {
    final body = Rect.fromLTRB(rect.left, rect.top, rect.right, rect.bottom - tail);
    final bubble = Path()
      ..addRRect(
        RRect.fromRectAndCorners(
          body,
          topLeft: const Radius.circular(radius),
          topRight: const Radius.circular(radius),
          bottomLeft: Radius.circular(mine ? radius : 6),
          bottomRight: Radius.circular(mine ? 6 : radius),
        ),
      );
    final x = mine ? body.right - 18 : body.left + 18;
    final tip = mine ? body.right - 2 : body.left + 2;
    final tailPath = Path()
      ..moveTo(x - 9, body.bottom - 1)
      ..quadraticBezierTo(x - 2, body.bottom + tail * 0.6, tip, rect.bottom)
      ..quadraticBezierTo(x + 4, body.bottom + tail * 0.3, x + 9, body.bottom - 1)
      ..close();
    return Path.combine(PathOperation.union, bubble, tailPath);
  }

  @override
  Path getInnerPath(Rect rect, {TextDirection? textDirection}) => _path(rect);

  @override
  Path getOuterPath(Rect rect, {TextDirection? textDirection}) => _path(rect);

  @override
  void paint(Canvas canvas, Rect rect, {TextDirection? textDirection}) {
    if (side.style == BorderStyle.none) return;
    canvas.drawPath(_path(rect), side.toPaint());
  }

  @override
  ShapeBorder scale(double t) => BubbleShape(mine: mine, side: side.scale(t));
}

class AgentBubble extends StatelessWidget {
  const AgentBubble({
    super.key,
    required this.text,
    required this.speaking,
    required this.replayLabel,
    required this.onReplay,
    this.below,
  });

  final String text;
  final bool speaking;
  final String replayLabel;
  final VoidCallback onReplay;
  final Widget? below;

  @override
  Widget build(BuildContext context) => Row(
    crossAxisAlignment: CrossAxisAlignment.end,
    children: [
      Padding(
        padding: const EdgeInsets.only(bottom: BubbleShape.tail),
        child: _Avatar(speaking: speaking),
      ),
      const SizedBox(width: AppSpace.xs),
      Expanded(
        child: Container(
          padding: const EdgeInsets.fromLTRB(
            AppSpace.lg,
            AppSpace.md,
            AppSpace.xs,
            AppSpace.md + BubbleShape.tail,
          ),
          decoration: ShapeDecoration(
            color: AppColors.surface,
            shape: BubbleShape(
              mine: false,
              side: BorderSide(
                color: speaking ? AppColors.ink : AppColors.border,
                width: speaking ? 1.4 : 1,
              ),
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(child: Semantics(liveRegion: true, child: _Paragraphs(text))),
                  IconButton(
                    tooltip: replayLabel,
                    onPressed: onReplay,
                    icon: const AppIcon(Glyph.volumeUp),
                  ),
                ],
              ),
              ?below,
            ],
          ),
        ),
      ),
    ],
  );
}

class _Paragraphs extends StatelessWidget {
  const _Paragraphs(this.text);

  final String text;

  @override
  Widget build(BuildContext context) {
    final parts = text.split('\n\n').where((p) => p.trim().isNotEmpty).toList();
    if (parts.length < 2) return Text(text, style: AppText.heading);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (final part in parts.take(parts.length - 1)) ...[
          Text(part, style: AppText.body.copyWith(color: AppColors.textSecondary)),
          const SizedBox(height: AppSpace.sm),
        ],
        Text(parts.last, style: AppText.heading),
      ],
    );
  }
}

class _Avatar extends StatelessWidget {
  const _Avatar({required this.speaking});

  final bool speaking;

  @override
  Widget build(BuildContext context) => AnimatedContainer(
    duration: AppMotion.base,
    width: 44,
    height: 44,
    decoration: BoxDecoration(
      shape: BoxShape.circle,
      color: speaking ? AppColors.ink : AppColors.accentSoft,
    ),
    alignment: Alignment.center,
    child: speaking
        ? const SoundBars(size: 20, color: AppColors.onInk)
        : const WaveMark(size: 24, level: 0.5, color: Color(0xFF4A2F06)),
  );
}

class UserBubble extends StatelessWidget {
  const UserBubble({super.key, required this.label, required this.child});

  final String label;
  final Widget child;

  @override
  Widget build(BuildContext context) => Align(
    alignment: Alignment.centerRight,
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 320),
      child: Container(
        padding: const EdgeInsets.fromLTRB(
          AppSpace.md,
          AppSpace.sm,
          AppSpace.md,
          AppSpace.sm + BubbleShape.tail,
        ),
        decoration: const ShapeDecoration(
          color: AppColors.surfaceMuted,
          shape: BubbleShape(mine: true),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.end,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(label, style: AppText.caption),
            const SizedBox(height: AppSpace.xxs),
            child,
          ],
        ),
      ),
    ),
  );
}

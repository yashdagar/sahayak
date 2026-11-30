import 'package:material_ui/material_ui.dart';

import '../tokens.dart';

class TickMark extends StatelessWidget {
  const TickMark({super.key, this.size = 24, this.color = AppColors.success, this.animate = true});

  final double size;
  final Color color;
  final bool animate;

  @override
  Widget build(BuildContext context) => SizedBox.square(
    dimension: size,
    child: TweenAnimationBuilder<double>(
      tween: Tween(begin: animate && !MediaQuery.disableAnimationsOf(context) ? 0 : 1, end: 1),
      duration: const Duration(milliseconds: 520),
      curve: Curves.easeOutCubic,
      builder: (context, t, _) => CustomPaint(painter: _TickPainter(t, color)),
    ),
  );
}

class _TickPainter extends CustomPainter {
  const _TickPainter(this.t, this.color);

  final double t;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final pop = Curves.easeOutBack.transform((t / 0.55).clamp(0.0, 1.0));
    final box = RRect.fromRectAndRadius(
      Rect.fromCenter(center: Offset(s / 2, s / 2), width: s * pop, height: s * pop),
      Radius.circular(s * 0.32 * pop),
    );
    canvas.drawRRect(box, Paint()..color = color.withValues(alpha: (t / 0.4).clamp(0.0, 1.0)));
    final draw = ((t - 0.35) / 0.65).clamp(0.0, 1.0);
    if (draw <= 0) return;
    final path = Path()
      ..moveTo(s * 0.28, s * 0.52)
      ..lineTo(s * 0.44, s * 0.68)
      ..lineTo(s * 0.74, s * 0.34);
    final metric = path.computeMetrics().first;
    canvas.drawPath(
      metric.extractPath(0, metric.length * Curves.easeOut.transform(draw)),
      Paint()
        ..color = Colors.white
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.12
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
  }

  @override
  bool shouldRepaint(_TickPainter old) => old.t != t || old.color != color;
}

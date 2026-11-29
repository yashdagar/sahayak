import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../tokens.dart';

class MicMark extends StatelessWidget {
  const MicMark({super.key, this.size = 44, this.color = AppColors.onInk});

  final double size;
  final Color color;

  @override
  Widget build(BuildContext context) =>
      CustomPaint(size: Size.square(size), painter: _MicPainter(color));
}

class _MicPainter extends CustomPainter {
  _MicPainter(this.color);

  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final line = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = s * 0.085
      ..strokeCap = StrokeCap.round;
    final capsule = RRect.fromRectAndRadius(
      Rect.fromLTWH(s * 0.34, s * 0.06, s * 0.32, s * 0.54),
      Radius.circular(s * 0.16),
    );
    canvas.drawRRect(capsule, Paint()..color = AppColors.accent);
    canvas.drawArc(
      Rect.fromCenter(center: Offset(s * 0.5, s * 0.42), width: s * 0.58, height: s * 0.58),
      0,
      math.pi,
      false,
      line,
    );
    canvas.drawLine(Offset(s * 0.5, s * 0.72), Offset(s * 0.5, s * 0.9), line);
    canvas.drawLine(Offset(s * 0.34, s * 0.92), Offset(s * 0.66, s * 0.92), line);
  }

  @override
  bool shouldRepaint(_MicPainter old) => old.color != color;
}

class WaveMark extends StatelessWidget {
  const WaveMark({super.key, this.size = 44, this.level = 0, this.color = AppColors.onInk});

  final double size;
  final double level;
  final Color color;

  @override
  Widget build(BuildContext context) =>
      CustomPaint(size: Size.square(size), painter: _WavePainter(level, color));
}

class _WavePainter extends CustomPainter {
  _WavePainter(this.level, this.color);

  final double level;
  final Color color;

  static const _shape = [0.34, 0.62, 0.92, 0.62, 0.34];

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final lift = 0.62 + 0.38 * level.clamp(0.0, 1.0);
    final bar = s * 0.11;
    final gap = s * 0.075;
    final total = _shape.length * bar + (_shape.length - 1) * gap;
    var x = (s - total) / 2;
    for (final (i, h) in _shape.indexed) {
      final height = s * h * lift;
      final rect = RRect.fromRectAndRadius(
        Rect.fromCenter(center: Offset(x + bar / 2, s / 2), width: bar, height: height),
        Radius.circular(bar / 2),
      );
      canvas.drawRRect(rect, Paint()..color = i == 2 ? AppColors.accent : color);
      x += bar + gap;
    }
  }

  @override
  bool shouldRepaint(_WavePainter old) => old.level != level || old.color != color;
}

import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../../../core/design/tokens.dart';

class VoiceWave extends StatefulWidget {
  const VoiceWave({
    super.key,
    required this.level,
    this.active = true,
    this.bars = 29,
    this.color = AppColors.ink,
    this.height = 72,
  });

  final double level;
  final bool active;
  final int bars;
  final Color color;
  final double height;

  @override
  State<VoiceWave> createState() => _VoiceWaveState();
}

class _VoiceWaveState extends State<VoiceWave> with SingleTickerProviderStateMixin {
  late final AnimationController _pulse = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1400),
  );
  late List<double> _history = List.filled(_historyLength, 0);

  int get _historyLength => widget.bars ~/ 2 + 1;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _syncPulse();
  }

  @override
  void didUpdateWidget(VoiceWave oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.bars != widget.bars) _history = List.filled(_historyLength, 0);
    if (oldWidget.level != widget.level) {
      _history = [widget.level, ..._history.take(_historyLength - 1)];
    }
    _syncPulse();
  }

  void _syncPulse() {
    final reduced = MediaQuery.disableAnimationsOf(context);
    if (widget.active && !reduced) {
      if (!_pulse.isAnimating) _pulse.repeat();
    } else {
      _pulse.stop();
    }
  }

  @override
  void dispose() {
    _pulse.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => SizedBox(
    height: widget.height,
    width: double.infinity,
    child: RepaintBoundary(
      child: CustomPaint(
        painter: _WavePainter(
          history: _history,
          pulse: _pulse,
          bars: widget.bars,
          color: widget.color,
          active: widget.active,
        ),
      ),
    ),
  );
}

class _WavePainter extends CustomPainter {
  _WavePainter({
    required this.history,
    required this.pulse,
    required this.bars,
    required this.color,
    required this.active,
  }) : super(repaint: pulse);

  final List<double> history;
  final Animation<double> pulse;
  final int bars;
  final Color color;
  final bool active;

  @override
  void paint(Canvas canvas, Size size) {
    const gap = 4.0;
    final barWidth = math.max(2.0, (size.width - gap * (bars - 1)) / bars);
    final usedWidth = barWidth * bars + gap * (bars - 1);
    final startX = (size.width - usedWidth) / 2;
    final centre = bars ~/ 2;
    final minHeight = barWidth;
    final paint = Paint()..color = color;
    final phase = pulse.value * 2 * math.pi;

    for (var i = 0; i < bars; i++) {
      final distance = (i - centre).abs();
      final level = history[math.min(distance, history.length - 1)];
      final envelope = 0.45 + 0.55 * math.cos(distance / (centre + 1) * math.pi / 2);
      final breathe = active ? (math.sin(phase - distance * 0.55) + 1) / 2 * 0.12 : 0.0;
      final amount = (level * envelope + breathe).clamp(0.0, 1.0);
      final height = minHeight + (size.height - minHeight) * amount;
      final rect = RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: Offset(startX + i * (barWidth + gap) + barWidth / 2, size.height / 2),
          width: barWidth,
          height: height,
        ),
        Radius.circular(barWidth / 2),
      );
      paint.color = color.withValues(alpha: 0.35 + 0.65 * (1 - distance / (centre + 1)));
      canvas.drawRRect(rect, paint);
    }
  }

  @override
  bool shouldRepaint(_WavePainter old) =>
      old.history != history || old.active != active || old.color != color || old.bars != bars;
}

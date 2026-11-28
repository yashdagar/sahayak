import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../../../core/design/tokens.dart';

class VoiceWave extends StatefulWidget {
  const VoiceWave({
    super.key,
    required this.level,
    this.active = true,
    this.color = AppColors.ink,
    this.height = 96,
  });

  final double level;
  final bool active;
  final Color color;
  final double height;

  @override
  State<VoiceWave> createState() => _VoiceWaveState();
}

class _VoiceWaveState extends State<VoiceWave> with SingleTickerProviderStateMixin {
  static const _historyLength = 24;

  late final AnimationController _clock = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 6),
  );
  List<double> _history = List.filled(_historyLength, 0);

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _syncClock();
  }

  @override
  void didUpdateWidget(VoiceWave oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.level != widget.level) {
      _history = [widget.level, ..._history.take(_historyLength - 1)];
    }
    _syncClock();
  }

  void _syncClock() {
    final reduced = MediaQuery.disableAnimationsOf(context);
    if (widget.active && !reduced) {
      if (!_clock.isAnimating) _clock.repeat();
    } else {
      _clock.stop();
    }
  }

  @override
  void dispose() {
    _clock.dispose();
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
          clock: _clock,
          color: widget.color,
          active: widget.active,
        ),
      ),
    ),
  );
}

class _Ribbon {
  const _Ribbon(this.color, this.amplitude, this.speed, this.frequency, this.offset);

  final Color color;
  final double amplitude;
  final double speed;
  final double frequency;
  final double offset;
}

class _WavePainter extends CustomPainter {
  _WavePainter({
    required this.history,
    required this.clock,
    required this.color,
    required this.active,
  }) : super(repaint: clock);

  static const _samples = 64;

  final List<double> history;
  final Animation<double> clock;
  final Color color;
  final bool active;

  double _levelAt(double t) {
    final distance = (t - 0.5).abs() * 2;
    final position = distance * (history.length - 1);
    final i = position.floor().clamp(0, history.length - 1);
    final j = math.min(i + 1, history.length - 1);
    final f = position - i;
    return history[i] * (1 - f) + history[j] * f;
  }

  Path _ribbon(Size size, _Ribbon r, double time) {
    final mid = size.height / 2;
    final top = <Offset>[];
    final bottom = <Offset>[];
    for (var k = 0; k <= _samples; k++) {
      final t = k / _samples;
      final x = t * size.width;
      final envelope = math.pow(math.sin(math.pi * t), 1.6).toDouble();
      final breathe = active ? 0.08 + 0.04 * math.sin(time * 2 + t * 6) : 0.02;
      final amount = (_levelAt(t) * 0.92 + breathe) * envelope * r.amplitude * (mid - 2);
      final phase = time * r.speed + t * r.frequency * math.pi * 2 + r.offset;
      final upper = 0.55 + 0.45 * math.sin(phase);
      final lower = 0.55 + 0.45 * math.cos(phase * 0.9 + 1.3);
      top.add(Offset(x, mid - amount * upper));
      bottom.add(Offset(x, mid + amount * lower));
    }
    final path = Path()..moveTo(top.first.dx, top.first.dy);
    _smooth(path, top);
    final back = bottom.reversed.toList();
    path.lineTo(back.first.dx, back.first.dy);
    _smooth(path, back);
    return path..close();
  }

  void _smooth(Path path, List<Offset> points) {
    for (var k = 1; k < points.length; k++) {
      final previous = points[k - 1];
      final current = points[k];
      final control = Offset((previous.dx + current.dx) / 2, (previous.dy + current.dy) / 2);
      path.quadraticBezierTo(previous.dx, previous.dy, control.dx, control.dy);
    }
    path.lineTo(points.last.dx, points.last.dy);
  }

  @override
  void paint(Canvas canvas, Size size) {
    final time = clock.value * math.pi * 2 * 3;
    final mid = size.height / 2;
    final ribbons = [
      const _Ribbon(AppColors.accentSoft, 1.0, 1.1, 1.3, 0.0),
      _Ribbon(AppColors.accent.withValues(alpha: 0.75), 0.82, 1.7, 1.9, 1.7),
      _Ribbon(color.withValues(alpha: 0.9), 0.62, 2.3, 2.6, 3.1),
    ];

    final baseline = Paint()
      ..color = AppColors.border
      ..strokeWidth = 1.2;
    canvas.drawLine(Offset(0, mid), Offset(size.width, mid), baseline);

    for (final r in ribbons) {
      canvas.drawPath(_ribbon(size, r, time), Paint()..color = r.color);
    }

    final core = Paint()
      ..color = color
      ..strokeWidth = 2
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;
    final line = Path();
    for (var k = 0; k <= _samples; k++) {
      final t = k / _samples;
      final envelope = math.pow(math.sin(math.pi * t), 2).toDouble();
      final y = mid + math.sin(time * 2.8 + t * math.pi * 7) * _levelAt(t) * envelope * mid * 0.35;
      k == 0 ? line.moveTo(t * size.width, y) : line.lineTo(t * size.width, y);
    }
    canvas.drawPath(line, core);

    final sparks = Paint()..color = AppColors.accent;
    for (var k = 0; k < 7; k++) {
      final t = (k + 0.5) / 7;
      final level = _levelAt(t);
      if (level < 0.12) continue;
      final drift = (clock.value * 3 + k * 0.37) % 1;
      final x = t * size.width + math.sin(time + k) * 6;
      final y = mid - (0.3 + drift * 0.6) * mid * (k.isEven ? 1 : -1);
      sparks.color = AppColors.accent.withValues(alpha: (1 - drift) * level.clamp(0, 1));
      canvas.drawCircle(Offset(x, y), 1.6 + level * 1.8, sparks);
    }
  }

  @override
  bool shouldRepaint(_WavePainter old) =>
      old.history != history || old.active != active || old.color != color;
}

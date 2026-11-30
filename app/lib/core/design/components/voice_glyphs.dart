import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../tokens.dart';

class MicMark extends StatelessWidget {
  const MicMark({super.key, this.size = 44, this.color = AppColors.onInk});

  final double size;
  final Color color;

  @override
  Widget build(BuildContext context) => Image.asset(
    'assets/icons/mic.png',
    width: size,
    height: size,
    color: color,
    colorBlendMode: BlendMode.srcIn,
    filterQuality: FilterQuality.medium,
    excludeFromSemantics: true,
  );
}

class WaveMark extends StatelessWidget {
  const WaveMark({super.key, this.size = 44, this.level = 0, this.color = AppColors.onInk});

  final double size;
  final double level;
  final Color color;

  @override
  Widget build(BuildContext context) => AnimatedScale(
    scale: 0.82 + 0.28 * level.clamp(0.0, 1.0),
    duration: const Duration(milliseconds: 120),
    child: Image.asset(
      'assets/icons/graphic_eq.png',
      width: size,
      height: size,
      color: color,
      colorBlendMode: BlendMode.srcIn,
      filterQuality: FilterQuality.medium,
      excludeFromSemantics: true,
    ),
  );
}

class SoundBars extends StatefulWidget {
  const SoundBars({super.key, this.size = 28, this.color = AppColors.ink, this.bars = 5});

  final double size;
  final Color color;
  final int bars;

  @override
  State<SoundBars> createState() => _SoundBarsState();
}

class _SoundBarsState extends State<SoundBars> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1100),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context)) {
      _c
        ..stop()
        ..value = 0.25;
    } else if (!_c.isAnimating) {
      _c.repeat();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ExcludeSemantics(
    child: SizedBox(
      height: widget.size,
      child: AnimatedBuilder(
        animation: _c,
        builder: (context, _) => Row(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            for (var i = 0; i < widget.bars; i++) ...[
              if (i > 0) SizedBox(width: widget.size * 0.14),
              Container(
                width: widget.size * 0.16,
                height: widget.size * (0.3 + 0.7 * _wave(i)),
                decoration: BoxDecoration(
                  color: widget.color,
                  borderRadius: BorderRadius.circular(widget.size),
                ),
              ),
            ],
          ],
        ),
      ),
    ),
  );

  double _wave(int i) {
    final t = (_c.value + i / widget.bars) % 1.0;
    return 0.5 - 0.5 * math.cos(2 * math.pi * t);
  }
}

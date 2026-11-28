import 'package:lottie/lottie.dart';
import 'package:material_ui/material_ui.dart';

import '../assets.dart';

class AppLottie extends StatefulWidget {
  const AppLottie(this.animation, {super.key, this.size = 96});

  final AppAnimation animation;
  final double size;

  @override
  State<AppLottie> createState() => _AppLottieState();
}

class _AppLottieState extends State<AppLottie> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(vsync: this);
  bool _loaded = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_loaded) _play();
  }

  @override
  void didUpdateWidget(AppLottie oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.animation != widget.animation) _loaded = false;
  }

  void _play() {
    if (MediaQuery.disableAnimationsOf(context)) {
      _controller
        ..stop()
        ..value = widget.animation.still;
    } else if (widget.animation.loops) {
      if (!_controller.isAnimating) _controller.repeat();
    } else {
      _controller.forward(from: 0);
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ExcludeSemantics(
      child: SizedBox.square(
        dimension: widget.size,
        child: Lottie.asset(
          widget.animation.asset,
          key: ValueKey(widget.animation),
          controller: _controller,
          width: widget.size,
          height: widget.size,
          frameRate: FrameRate.max,
          errorBuilder: (_, _, _) => const SizedBox.shrink(),
          onLoaded: (composition) {
            _controller
              ..stop()
              ..duration = composition.duration;
            _loaded = true;
            _play();
          },
        ),
      ),
    );
  }
}

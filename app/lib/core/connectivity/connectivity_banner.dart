import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../design/theme.dart';
import '../design/tokens.dart';
import 'connectivity_controller.dart';

class ConnectivityOverlay extends StatelessWidget {
  const ConnectivityOverlay({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        child,
        Positioned(
          left: 0,
          right: 0,
          top: 0,
          child: SafeArea(
            bottom: false,
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 560),
                child: const ConnectivityBanner(),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class ConnectivityBanner extends ConsumerWidget {
  const ConnectivityBanner({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final connectivity = ref.watch(connectivityProvider);
    final content = switch (connectivity.status) {
      NetworkStatus.online => null,
      NetworkStatus.offline => _BannerContent(
        key: const ValueKey('offline'),
        icon: Icons.wifi_off_rounded,
        title: 'No internet',
        hindi: 'इंटरनेट नहीं है। वापस आते ही हम आगे बढ़ेंगे।',
        background: AppColors.textPrimary,
        foreground: AppColors.onInk,
        action: _RetryButton(
          checking: connectivity.checking,
          onPressed: () => ref.read(connectivityProvider.notifier).checkNow(),
        ),
      ),
      NetworkStatus.degraded => const _BannerContent(
        key: ValueKey('degraded'),
        icon: Icons.network_check_rounded,
        title: 'Slow network',
        hindi: 'नेटवर्क धीमा है, थोड़ा समय लग सकता है।',
        background: AppColors.accentSoft,
        foreground: AppColors.textPrimary,
      ),
      NetworkStatus.restored => const _BannerContent(
        key: ValueKey('restored'),
        icon: Icons.wifi_rounded,
        title: 'Back online',
        hindi: 'इंटरनेट वापस आ गया।',
        background: AppColors.successSoft,
        foreground: AppColors.success,
      ),
    };

    return AnimatedSwitcher(
      duration: AppMotion.base,
      switchInCurve: AppMotion.curve,
      switchOutCurve: Curves.easeIn,
      transitionBuilder: (child, animation) => SizeTransition(
        sizeFactor: animation,
        alignment: Alignment.topCenter,
        child: FadeTransition(opacity: animation, child: child),
      ),
      child: content ?? const SizedBox.shrink(key: ValueKey('none')),
    );
  }
}

class _BannerContent extends StatelessWidget {
  const _BannerContent({
    super.key,
    required this.icon,
    required this.title,
    required this.hindi,
    required this.background,
    required this.foreground,
    this.action,
  });

  final IconData icon;
  final String title;
  final String hindi;
  final Color background;
  final Color foreground;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      liveRegion: true,
      container: true,
      label: '$title. $hindi',
      child: Padding(
        padding: const EdgeInsets.all(AppSpace.sm),
        child: Material(
          color: background,
          elevation: 2,
          shadowColor: Colors.black26,
          borderRadius: BorderRadius.circular(AppRadius.lg),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.md, vertical: AppSpace.sm),
            child: Row(
              children: [
                Icon(icon, color: foreground, size: 26),
                const SizedBox(width: AppSpace.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(title, style: AppText.bodyStrong.copyWith(color: foreground)),
                      Text(hindi, style: AppText.hindi.copyWith(color: foreground)),
                    ],
                  ),
                ),
                if (action != null) ...[const SizedBox(width: AppSpace.xs), action!],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _RetryButton extends StatelessWidget {
  const _RetryButton({required this.checking, required this.onPressed});

  final bool checking;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: AppColors.onInk,
      shape: const StadiumBorder(),
      child: InkWell(
        customBorder: const StadiumBorder(),
        onTap: checking ? null : onPressed,
        child: SizedBox(
          height: AppSize.touchTarget,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.md),
            child: Center(
              child: checking
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2.2, color: AppColors.ink),
                    )
                  : Text('Try again', style: AppText.label.copyWith(color: AppColors.ink)),
            ),
          ),
        ),
      ),
    );
  }
}

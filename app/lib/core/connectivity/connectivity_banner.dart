import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../design/theme.dart';
import '../design/tokens.dart';
import 'connectivity_controller.dart';
import '../../l10n/app_localizations.dart';
import '../design/assets.dart';
import '../design/components/app_lottie.dart';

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
    final l = AppLocalizations.of(context);
    final connectivity = ref.watch(connectivityProvider);
    final content = switch (connectivity.status) {
      NetworkStatus.online => null,
      NetworkStatus.offline => _BannerContent(
        key: const ValueKey('offline'),
        icon: Icons.wifi_off_rounded,
        animation: AppAnimation.offline,
        title: l.offlineTitle,
        detail: l.offlineDetail,
        background: AppColors.textPrimary,
        foreground: AppColors.onInk,
        action: _RetryButton(
          checking: connectivity.checking,
          onPressed: () => ref.read(connectivityProvider.notifier).checkNow(),
        ),
      ),
      NetworkStatus.degraded => _BannerContent(
        key: const ValueKey('degraded'),
        icon: Icons.network_check_rounded,
        title: l.slowTitle,
        detail: l.slowDetail,
        background: AppColors.accentSoft,
        foreground: AppColors.textPrimary,
      ),
      NetworkStatus.restored => _BannerContent(
        key: const ValueKey('restored'),
        icon: Icons.wifi_rounded,
        title: l.restoredTitle,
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
    this.detail,
    required this.background,
    required this.foreground,
    this.action,
    this.animation,
  });

  final IconData icon;
  final String title;
  final String? detail;
  final Color background;
  final Color foreground;
  final Widget? action;
  final AppAnimation? animation;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      liveRegion: true,
      container: true,
      label: detail == null ? title : '$title. $detail',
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
                if (animation == null)
                  Icon(icon, color: foreground, size: 26)
                else
                  DecoratedBox(
                    decoration: BoxDecoration(
                      color: AppColors.surface,
                      borderRadius: BorderRadius.circular(AppRadius.sm),
                    ),
                    child: AppLottie(animation!, size: 36),
                  ),
                const SizedBox(width: AppSpace.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(title, style: AppText.bodyStrong.copyWith(color: foreground)),
                      if (detail != null)
                        Text(detail!, style: AppText.caption.copyWith(color: foreground)),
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
                  : Text(
                      AppLocalizations.of(context).tryAgain,
                      style: AppText.label.copyWith(color: AppColors.ink),
                    ),
            ),
          ),
        ),
      ),
    );
  }
}

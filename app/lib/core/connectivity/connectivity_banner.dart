import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../design/theme.dart';
import '../design/tokens.dart';
import 'connectivity_controller.dart';
import '../../l10n/app_localizations.dart';
import '../design/assets.dart';
import '../design/components/app_button.dart';
import '../design/components/app_lottie.dart';
import '../../core/design/components/app_icon.dart';

class ConnectivityOverlay extends StatelessWidget {
  const ConnectivityOverlay({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        child,
        const Positioned.fill(child: ServerUnreachable()),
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

class ServerUnreachable extends ConsumerWidget {
  const ServerUnreachable({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final connectivity = ref.watch(connectivityProvider);
    final down = connectivity.status == NetworkStatus.offline;
    final l = AppLocalizations.of(context);
    return IgnorePointer(
      ignoring: !down,
      child: AnimatedSwitcher(
        duration: AppMotion.base,
        child: !down
            ? const SizedBox.shrink(key: ValueKey('reachable'))
            : Semantics(
                key: const ValueKey('unreachable'),
                liveRegion: true,
                container: true,
                child: Material(
                  color: AppColors.canvas,
                  child: SafeArea(
                    child: Center(
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: AppSize.maxContentWidth),
                        child: SingleChildScrollView(
                          padding: const EdgeInsets.all(AppSpace.page),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const AppLottie(AppAnimation.connecting, size: 220),
                              const SizedBox(height: AppSpace.lg),
                              Text(
                                l.serverDownTitle,
                                style: AppText.title,
                                textAlign: TextAlign.center,
                              ),
                              const SizedBox(height: AppSpace.sm),
                              Text(
                                l.serverDownDetail,
                                style: AppText.body.copyWith(color: AppColors.textSecondary),
                                textAlign: TextAlign.center,
                              ),
                              const SizedBox(height: AppSpace.xl),
                              AppButton(
                                label: l.tryAgain,
                                loading: connectivity.checking,
                                onPressed: () => ref.read(connectivityProvider.notifier).checkNow(),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
      ),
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
      NetworkStatus.offline => null,
      NetworkStatus.degraded => _BannerContent(
        key: const ValueKey('degraded'),
        icon: Glyph.networkCheck,
        title: l.slowTitle,
        detail: l.slowDetail,
        background: AppColors.accentSoft,
        foreground: AppColors.textPrimary,
      ),
      NetworkStatus.restored => _BannerContent(
        key: const ValueKey('restored'),
        icon: Glyph.wifi,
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
  });

  final Glyph icon;
  final String title;
  final String? detail;
  final Color background;
  final Color foreground;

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
                AppIcon(icon, size: 26),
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
              ],
            ),
          ),
        ),
      ),
    );
  }
}

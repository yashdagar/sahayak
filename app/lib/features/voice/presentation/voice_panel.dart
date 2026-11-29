import 'dart:async';

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/components/app_button.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../application/voice_controller.dart';
import 'voice_copy.dart';
import 'voice_wave.dart';
import '../../../l10n/app_localizations.dart';
import '../../../core/design/components/app_lottie.dart';

class VoicePanel extends ConsumerStatefulWidget {
  const VoicePanel({super.key, this.web = kIsWeb, this.compact = false, this.paused = true});

  final bool web;
  final bool compact;
  final bool paused;

  @override
  ConsumerState<VoicePanel> createState() => _VoicePanelState();
}

class _VoicePanelState extends ConsumerState<VoicePanel> {
  late final AppLifecycleListener _lifecycle;

  @override
  void initState() {
    super.initState();
    _lifecycle = AppLifecycleListener(
      onHide: () => ref.read(voiceControllerProvider.notifier).appPaused(),
    );
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(voiceControllerProvider);
    final controller = ref.read(voiceControllerProvider.notifier);
    final l = AppLocalizations.of(context);
    final copy = voiceCopyFor(state, l, web: widget.web);
    final listening = state.phase == VoicePhase.listening;
    final showWave = !widget.compact && (listening || state.phase == VoicePhase.processing);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        AnimatedSwitcher(
          duration: AppMotion.base,
          switchInCurve: AppMotion.curve,
          transitionBuilder: (child, animation) => FadeTransition(
            opacity: animation,
            child: SizeTransition(sizeFactor: animation, child: child),
          ),
          child:
              widget.compact &&
                  (_quietPhases.contains(state.phase) ||
                      state.phase == VoicePhase.noAnswer && !widget.paused)
              ? const SizedBox(key: ValueKey('quiet'), width: double.infinity)
              : _StatusCard(
                  key: ValueKey((state.phase, state.interruption)),
                  copy: copy,
                  onAction: switch (copy.action) {
                    VoiceAction.allowMicrophone ||
                    VoiceAction.retryPermission => () => unawaited(controller.allowMicrophone()),
                    null => null,
                  },
                ),
        ),
        AnimatedSize(
          duration: AppMotion.slow,
          curve: AppMotion.curve,
          child: showWave
              ? Padding(
                  padding: const EdgeInsets.only(top: AppSpace.md),
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: AppSpace.lg,
                      vertical: AppSpace.md,
                    ),
                    decoration: BoxDecoration(
                      color: AppColors.surfaceMuted,
                      borderRadius: BorderRadius.circular(AppRadius.xl),
                    ),
                    child: VoiceWave(
                      key: const ValueKey('voice-wave'),
                      level: state.level,
                      color: listening ? AppColors.ink : AppColors.textTertiary,
                    ),
                  ),
                )
              : const SizedBox(width: double.infinity),
        ),
        SizedBox(height: widget.compact ? AppSpace.xs : AppSpace.xl),
        Center(
          child: TalkButton(
            size: widget.compact ? 88 : 112,
            listening: listening,
            enabled: state.canListen || listening,
            level: state.level,
            onStart: () => unawaited(controller.startListening()),
            onEnd: () => unawaited(controller.stopListening(byUser: true)),
          ),
        ),
      ],
    );
  }
}

const _quietPhases = {VoicePhase.ready, VoicePhase.listening, VoicePhase.processing};

class _StatusCard extends StatelessWidget {
  const _StatusCard({super.key, required this.copy, this.onAction});

  final VoiceCopy copy;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final (bg, fg, icon) = switch (copy.tone) {
      VoiceTone.calm => (AppColors.surface, AppColors.textPrimary, Icons.graphic_eq_rounded),
      VoiceTone.warning => (
        AppColors.accentSoft,
        AppColors.textPrimary,
        Icons.info_outline_rounded,
      ),
      VoiceTone.problem => (AppColors.dangerSoft, AppColors.danger, Icons.mic_off_rounded),
    };
    final l = AppLocalizations.of(context);
    final actionLabel = switch (copy.action) {
      VoiceAction.allowMicrophone => l.allowMicrophone,
      VoiceAction.retryPermission => l.tryAgain,
      null => null,
    };
    return Semantics(
      liveRegion: true,
      child: Container(
        padding: const EdgeInsets.all(AppSpace.md),
        decoration: BoxDecoration(
          color: bg,
          borderRadius: BorderRadius.circular(AppRadius.lg),
          border: Border.all(color: AppColors.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox.square(
                  dimension: 44,
                  child: Center(
                    child: copy.animation == null
                        ? Icon(icon, color: fg, size: 26)
                        : AppLottie(copy.animation!, size: 44),
                  ),
                ),
                const SizedBox(width: AppSpace.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(copy.title, style: AppText.bodyStrong.copyWith(color: fg)),
                      if (copy.detail != null) ...[
                        const SizedBox(height: AppSpace.xxs),
                        Text(
                          copy.detail!,
                          style: AppText.body.copyWith(color: AppColors.textSecondary),
                        ),
                      ],
                    ],
                  ),
                ),
              ],
            ),
            if (actionLabel != null) ...[
              const SizedBox(height: AppSpace.md),
              AppButton.secondary(label: actionLabel, onPressed: onAction),
            ],
          ],
        ),
      ),
    );
  }
}

class TalkButton extends StatelessWidget {
  const TalkButton({
    super.key,
    required this.listening,
    required this.enabled,
    required this.level,
    required this.onStart,
    required this.onEnd,
    this.size = 112,
  });

  final double size;

  final bool listening;
  final bool enabled;
  final double level;
  final VoidCallback onStart;
  final VoidCallback onEnd;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final label = listening ? l.tapWhenDone : l.tapToSpeak;
    final halo = listening ? 1.12 + level * 0.35 : 1.0;
    return Semantics(
      button: true,
      enabled: enabled,
      label: label,
      excludeSemantics: true,
      onTap: enabled ? (listening ? onEnd : onStart) : null,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          GestureDetector(
            onTap: enabled ? (listening ? onEnd : onStart) : null,
            child: AnimatedOpacity(
              duration: AppMotion.fast,
              opacity: enabled ? 1 : 0.4,
              child: SizedBox.square(
                dimension: size * 1.5,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    AnimatedScale(
                      duration: const Duration(milliseconds: 90),
                      scale: halo,
                      child: AnimatedOpacity(
                        duration: AppMotion.base,
                        opacity: listening ? 1 : 0,
                        child: Container(
                          width: size,
                          height: size,
                          decoration: const BoxDecoration(
                            color: AppColors.accentSoft,
                            shape: BoxShape.circle,
                          ),
                        ),
                      ),
                    ),
                    AnimatedScale(
                      duration: AppMotion.fast,
                      scale: listening ? 1.06 : 1,
                      child: Container(
                        width: size,
                        height: size,
                        decoration: BoxDecoration(
                          color: AppColors.ink,
                          shape: BoxShape.circle,
                          boxShadow: [
                            BoxShadow(
                              color: AppColors.ink.withValues(alpha: 0.18),
                              blurRadius: 24,
                              offset: const Offset(0, 10),
                            ),
                          ],
                        ),
                        child: Icon(
                          listening ? Icons.graphic_eq_rounded : Icons.mic_rounded,
                          color: AppColors.onInk,
                          size: 44,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          Text(label, style: AppText.bodyStrong),
        ],
      ),
    );
  }
}

import '../../../core/design/assets.dart';
import '../../../l10n/app_localizations.dart';
import '../application/voice_controller.dart';

enum VoiceTone { calm, warning, problem }

enum VoiceAction { allowMicrophone, retryPermission }

class VoiceCopy {
  const VoiceCopy(
    this.title, {
    this.detail,
    this.tone = VoiceTone.calm,
    this.action,
    this.animation,
  });

  final String title;
  final String? detail;
  final VoiceTone tone;
  final VoiceAction? action;
  final AppAnimation? animation;
}

VoiceCopy voiceCopyFor(VoiceState state, AppLocalizations l, {required bool web}) =>
    switch (state.phase) {
      VoicePhase.checking => VoiceCopy(l.micChecking, animation: AppAnimation.thinkingDots),
      VoicePhase.unsupported => VoiceCopy(
        l.micUnsupportedTitle,
        detail: l.micUnsupportedDetail,
        tone: VoiceTone.warning,
      ),
      VoicePhase.explainPermission => VoiceCopy(
        l.micExplainTitle,
        detail: l.micExplainDetail,
        action: VoiceAction.allowMicrophone,
        animation: AppAnimation.soundWaves,
      ),
      VoicePhase.requestingPermission => VoiceCopy(
        l.micRequesting,
        animation: AppAnimation.thinkingDots,
      ),
      VoicePhase.denied => VoiceCopy(
        l.micDeniedTitle,
        detail: l.micDeniedDetail,
        tone: VoiceTone.problem,
        action: VoiceAction.retryPermission,
      ),
      VoicePhase.blocked => VoiceCopy(
        web ? l.micBlockedWebTitle : l.micBlockedAppTitle,
        detail: web ? l.micBlockedWebDetail : l.micBlockedAppDetail,
        tone: VoiceTone.problem,
        action: VoiceAction.retryPermission,
      ),
      VoicePhase.ready => VoiceCopy(l.micReady),
      VoicePhase.listening => VoiceCopy(l.micListeningTitle, detail: l.micListeningDetail),
      VoicePhase.noAnswer => VoiceCopy(
        l.micNoAnswerTitle,
        detail: l.micNoAnswerDetail,
        tone: VoiceTone.warning,
      ),
      VoicePhase.noSpeech => VoiceCopy(
        l.micNoSpeechTitle,
        detail: l.speakAgainDetail,
        tone: VoiceTone.warning,
      ),
      VoicePhase.processing => VoiceCopy(l.micUnderstanding, animation: AppAnimation.thinkingDots),
      VoicePhase.interrupted => switch (state.interruption) {
        Interruption.phoneCall => VoiceCopy(
          l.micCallCutTitle,
          detail: l.micCallCutDetail,
          tone: VoiceTone.warning,
          animation: AppAnimation.callCut,
        ),
        Interruption.background => VoiceCopy(
          l.micBackgroundTitle,
          detail: l.speakAgainDetail,
          tone: VoiceTone.warning,
        ),
        Interruption.deviceChanged => VoiceCopy(
          l.micDeviceTitle,
          detail: l.speakAgainDetail,
          tone: VoiceTone.warning,
        ),
        Interruption.offline => VoiceCopy(
          l.micOfflineTitle,
          detail: l.micOfflineDetail,
          tone: VoiceTone.warning,
          animation: AppAnimation.offline,
        ),
        Interruption.voiceDown => VoiceCopy(
          l.micVoiceDownTitle,
          detail: l.micVoiceDownDetail,
          tone: VoiceTone.warning,
        ),
        Interruption.failed ||
        null => VoiceCopy(l.micFailedTitle, detail: l.micFailedDetail, tone: VoiceTone.problem),
      },
    };

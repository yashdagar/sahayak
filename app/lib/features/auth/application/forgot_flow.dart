import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/language/language.dart';
import '../../../l10n/app_localizations.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../voice/application/voice_commands.dart';
import '../../voice/application/voice_controller.dart';
import '../../voice/data/speaker.dart';
import '../data/auth_models.dart';
import '../data/validation.dart';
import 'auth_controller.dart';
import 'email_speech.dart';
import 'voice_signup.dart';

class ForgotState {
  const ForgotState({
    this.email = '',
    this.confirming = false,
    this.sent = false,
    this.speaking = false,
    this.speakingLevel = 0,
    this.handsFree = false,
    this.busy = false,
    this.hint,
  });

  final String email;
  final bool confirming;
  final bool sent;
  final bool speaking;
  final double speakingLevel;
  final bool handsFree;
  final bool busy;
  final String? hint;

  ForgotState copyWith({
    String? email,
    bool? confirming,
    bool? sent,
    bool? speaking,
    double? speakingLevel,
    bool? handsFree,
    bool? busy,
    String? Function()? hint,
  }) => ForgotState(
    email: email ?? this.email,
    confirming: confirming ?? this.confirming,
    sent: sent ?? this.sent,
    speaking: speaking ?? this.speaking,
    speakingLevel: speakingLevel ?? this.speakingLevel,
    handsFree: handsFree ?? this.handsFree,
    busy: busy ?? this.busy,
    hint: hint != null ? hint() : this.hint,
  );
}

final forgotFlowProvider = NotifierProvider.autoDispose<ForgotFlow, ForgotState>(ForgotFlow.new);

class ForgotFlow extends Notifier<ForgotState> {
  AppLocalizations? _l;
  Timer? _listenTimer;
  StreamSubscription<double>? _levels;
  int _turn = 0;

  late Speaker _speaker;

  @override
  ForgotState build() {
    final speaker = _speaker = ref.read(speakerProvider);
    ref.listen(voiceControllerProvider, _onVoice);
    _levels = speaker.levels.listen((level) {
      if (state.speaking) state = state.copyWith(speakingLevel: level);
    });
    ref.onDispose(() {
      _listenTimer?.cancel();
      unawaited(_levels?.cancel());
      unawaited(speaker.stop());
    });
    return ForgotState(handsFree: ref.read(handsFreeProvider));
  }

  void attach(AppLocalizations l) => _l = l;

  void start() {
    if (state.handsFree && !state.speaking) unawaited(_ask());
  }

  String question(AppLocalizations l, {String? spokenEmail}) {
    final s = state;
    final asked = s.sent
        ? l.forgotSent
        : s.confirming
        ? l.voiceEmailCheck(spokenEmail ?? s.email)
        : l.forgotVoiceAsk;
    final hint = s.hint;
    return hint == null ? asked : '$hint $asked';
  }

  Future<void> replay() async {
    state = state.copyWith(handsFree: true);
    await _ask();
  }

  Future<void> typed(String email) => _send(email.trim().toLowerCase());

  Future<void> yes() => _answer('yes', yesNo: true);

  Future<void> no() => _answer('no', yesNo: false);

  Future<void> _answer(String said, {bool? yesNo}) async {
    final l = _l;
    if (l == null || state.busy || state.sent) return;
    final turn = ++_turn;
    await _cancelListening();
    state = state.copyWith(hint: () => null);
    final s = state;
    final reading = switch (yesNo) {
      true => const Understood(Reading.yes),
      false => const Understood(Reading.no),
      null => await _read(s.confirming ? 'confirm_email' : 'login_email', question(l), said),
    };
    if (!ref.mounted || turn != _turn) return;
    switch ((s.confirming, reading.reading)) {
      case (_, Reading.repeat):
        return _ask();
      case (_, Reading.offTopic) when yesNo == null:
        if (await ref.read(voiceCommandsProvider).tapMeant(said, question: question(l))) return;
        return _again(s.confirming ? l.voiceYesNo : l.voiceEmailAgain);
      case (_, Reading.result):
        final email = (reading.fields['email'] ?? reading.result)?.toLowerCase();
        if (email == null || !isEmail(email)) return _again(l.voiceEmailAgain);
        state = state.copyWith(email: email, confirming: true);
        return _ask();
      case (true, Reading.yes):
        return _send(s.email);
      case (true, Reading.no):
        state = state.copyWith(email: '', confirming: false);
        return _ask();
      case (false, _):
        return _again(l.voiceEmailAgain);
      default:
        return _again(l.voiceYesNo);
    }
  }

  Future<void> _send(String email) async {
    final l = _l;
    if (l == null || !isEmail(email)) return;
    state = state.copyWith(busy: true, email: email, confirming: false);
    try {
      await ref.read(authApiProvider).forgotPassword(email);
      if (!ref.mounted) return;
      state = state.copyWith(busy: false, sent: true, hint: () => null);
    } on ApiException {
      if (!ref.mounted) return;
      state = state.copyWith(busy: false, hint: () => l.forgotNotSetUp);
    }
    await _ask(listen: !state.sent);
  }

  Future<Understood> _read(String ask, String asked, String said) async {
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    try {
      return await ref
          .read(authApiProvider)
          .understand(ask: ask, question: asked, heard: said, language: language.name)
          .timeout(const Duration(seconds: 6));
    } on Object {
      final email = isEmail(said.trim()) ? said.trim().toLowerCase() : spokenEmail(said);
      if (email != null) return Understood(Reading.result, result: email, fields: {'email': email});
      return switch (yesOrNo(said)) {
        true => const Understood(Reading.yes),
        false => const Understood(Reading.no),
        null => const Understood(Reading.unclear),
      };
    }
  }

  Future<void> _again(String hint) async {
    state = state.copyWith(hint: () => hint);
    await _ask();
  }

  Future<String?> _emailForSpeech(AppLanguage language) async {
    final s = state;
    if (!(s.confirming && !s.sent)) return null;
    return ref.read(emailSpeechProvider).forSpeech(s.email, language);
  }

  Future<void> _ask({bool listen = true}) async {
    final l = _l;
    if (l == null || !state.handsFree) return;
    final turn = ++_turn;
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    state = state.copyWith(speaking: true, speakingLevel: 0);
    try {
      await _speaker.speak(
        question(l, spokenEmail: await _emailForSpeech(language)),
        language: language.speechLocale,
      );
    } on Object {
      if (!ref.mounted) return;
    }
    if (!ref.mounted || turn != _turn) return;
    state = state.copyWith(speaking: false, speakingLevel: 0);
    if (listen && !state.sent) _listenForAnswer();
  }

  void _listenForAnswer() {
    _listenTimer?.cancel();
    _listenTimer = Timer(echoSettle, () {
      if (!ref.mounted || state.speaking || state.busy || !state.handsFree) return;
      if (!ref.read(voiceControllerProvider).canListen) return;
      unawaited(ref.read(voiceControllerProvider.notifier).startListening());
    });
  }

  Future<void> _cancelListening() async {
    _listenTimer?.cancel();
    await ref.read(voiceControllerProvider.notifier).cancelListening();
  }

  void _onVoice(VoiceState? previous, VoiceState next) {
    if (next.phase == VoicePhase.listening && previous?.phase != VoicePhase.listening) {
      state = state.copyWith(handsFree: true);
      if (state.speaking) {
        state = state.copyWith(speaking: false, speakingLevel: 0);
        unawaited(_speaker.stop());
      }
      return;
    }
    if (next.phase != VoicePhase.processing || previous?.phase == VoicePhase.processing) return;
    if (state.sent) return;
    final words = next.heard?.transcript?.trim() ?? '';
    ref.read(voiceControllerProvider.notifier).finishProcessing();
    if (words.isEmpty) {
      final l = _l;
      if (l != null) unawaited(_again(l.voiceSayAgain));
      return;
    }
    unawaited(_answer(words));
  }
}

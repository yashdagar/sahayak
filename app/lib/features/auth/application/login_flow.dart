import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/language/language.dart';
import '../../../l10n/app_localizations.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../voice/application/voice_commands.dart';
import '../../voice/application/voice_controller.dart';
import '../../voice/data/speaker.dart';
import '../data/auth_models.dart';
import '../data/password_keeper.dart';
import '../data/validation.dart';
import 'auth_controller.dart';
import 'email_speech.dart';
import 'voice_signup.dart';

enum LoginStep { email, password }

class LoginState {
  const LoginState({
    this.step = LoginStep.email,
    this.confirming = false,
    this.email = '',
    this.heard,
    this.speaking = false,
    this.speakingLevel = 0,
    this.handsFree = false,
    this.busy = false,
    this.hint,
  });

  final LoginStep step;
  final bool confirming;
  final String email;
  final String? heard;
  final bool speaking;
  final double speakingLevel;
  final bool handsFree;
  final bool busy;
  final String? hint;

  LoginState copyWith({
    LoginStep? step,
    bool? confirming,
    String? email,
    String? Function()? heard,
    bool? speaking,
    double? speakingLevel,
    bool? handsFree,
    bool? busy,
    String? Function()? hint,
  }) => LoginState(
    step: step ?? this.step,
    confirming: confirming ?? this.confirming,
    email: email ?? this.email,
    heard: heard != null ? heard() : this.heard,
    speaking: speaking ?? this.speaking,
    speakingLevel: speakingLevel ?? this.speakingLevel,
    handsFree: handsFree ?? this.handsFree,
    busy: busy ?? this.busy,
    hint: hint != null ? hint() : this.hint,
  );
}

final loginFlowProvider = NotifierProvider.autoDispose<LoginFlow, LoginState>(LoginFlow.new);

class LoginFlow extends Notifier<LoginState> {
  AppLocalizations? _l;
  Timer? _listenTimer;
  StreamSubscription<double>? _levels;
  int _turn = 0;

  late Speaker _speaker;

  @override
  LoginState build() {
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
    return LoginState(handsFree: ref.read(handsFreeProvider));
  }

  void attach(AppLocalizations l) => _l = l;

  Future<void> start() async {
    final saved = await ref.read(passwordKeeperProvider).saved();
    if (!ref.mounted) return;
    if (saved != null && await _loginWith(saved)) return;
    if (ref.mounted && state.handsFree && !state.speaking) await _ask();
  }

  Future<bool> _loginWith(SavedLogin saved) async {
    state = state.copyWith(busy: true, email: saved.email);
    try {
      await ref
          .read(authControllerProvider.notifier)
          .login(email: saved.email, password: saved.password, remember: false);
      return true;
    } on ApiException {
      if (ref.mounted) state = state.copyWith(busy: false, email: '');
      return false;
    }
  }

  String question(AppLocalizations l, {String? spokenEmail}) {
    final s = state;
    final asked = switch (s.step) {
      LoginStep.email when s.confirming => l.voiceEmailCheck(spokenEmail ?? s.email),
      LoginStep.email => l.loginVoiceAskEmail,
      LoginStep.password => l.loginVoiceAskPassword,
    };
    final hint = s.hint;
    return hint == null ? asked : '$hint $asked';
  }

  Future<void> replay() async {
    state = state.copyWith(handsFree: true);
    await _stopSpeaking();
    await _ask();
  }

  void changeEmail() {
    unawaited(_cancelListening());
    state = state.copyWith(
      step: LoginStep.email,
      confirming: false,
      email: '',
      heard: () => null,
      hint: () => null,
    );
    unawaited(_ask());
  }

  Future<void> yes() => _answer(_l?.valueYes ?? 'yes', yesNo: true);

  Future<void> no() => _answer(_l?.valueNo ?? 'no', yesNo: false);

  Future<void> _answer(String text, {bool? yesNo}) async {
    final l = _l;
    final said = text.trim();
    if (l == null || said.isEmpty || state.busy) return;
    final turn = ++_turn;
    await _cancelListening();
    await _stopSpeaking();
    final s = state;
    final password = s.step == LoginStep.password;
    state = state.copyWith(heard: () => password ? null : said, hint: () => null);
    if (password) return _password(l, said);
    final ask = s.confirming ? 'confirm_email' : 'login_email';
    final reading = switch (yesNo) {
      true => const Understood(Reading.yes),
      false => const Understood(Reading.no),
      null => await _read(ask, question(l), said),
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
        state = state.copyWith(step: LoginStep.password, confirming: false, heard: () => null);
        return _ask();
      case (true, Reading.no):
        state = state.copyWith(email: '', confirming: false);
        return _ask();
      case (false, _):
        return _again(l.voiceEmailAgain);
      default:
        return _again(l.voiceYesNo);
    }
  }

  Future<void> _password(AppLocalizations l, String said) async {
    final password = spokenPassword(said);
    if (password == null) return _again(l.loginVoicePasswordAgain);
    state = state.copyWith(busy: true);
    try {
      await ref.read(authControllerProvider.notifier).login(email: state.email, password: password);
    } on ApiException catch (e) {
      if (!ref.mounted) return;
      state = state.copyWith(busy: false);
      return _again(e.problem == ApiProblem.wrongLogin ? l.loginVoiceWrong : e.message(l));
    }
    if (ref.mounted) state = state.copyWith(busy: false);
  }

  Future<Understood> _read(String ask, String asked, String said) async {
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    try {
      return await ref
          .read(authApiProvider)
          .understand(ask: ask, question: asked, heard: said, language: language.name)
          .timeout(const Duration(seconds: 6));
    } on Object {
      return _byRules(ask, said);
    }
  }

  Understood _byRules(String ask, String said) {
    final email = isEmail(said.trim()) ? said.trim().toLowerCase() : spokenEmail(said);
    if (email != null) return Understood(Reading.result, result: email, fields: {'email': email});
    if (ask == 'login_email') return const Understood(Reading.unclear);
    return switch (yesOrNo(said)) {
      true => const Understood(Reading.yes),
      false => const Understood(Reading.no),
      null => const Understood(Reading.unclear),
    };
  }

  Future<void> _again(String hint) async {
    state = state.copyWith(hint: () => hint);
    await _ask();
  }

  Future<String?> _emailForSpeech(AppLanguage language) async {
    final s = state;
    if (!(s.step == LoginStep.email && s.confirming)) return null;
    return ref.read(emailSpeechProvider).forSpeech(s.email, language);
  }

  Future<void> _ask() async {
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
    _listenForAnswer();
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

  Future<void> _stopSpeaking() async {
    if (!state.speaking) return;
    state = state.copyWith(speaking: false, speakingLevel: 0);
    await _speaker.stop();
  }

  void _onVoice(VoiceState? previous, VoiceState next) {
    if (next.phase == VoicePhase.listening && previous?.phase != VoicePhase.listening) {
      state = state.copyWith(handsFree: true);
      unawaited(_stopSpeaking());
      return;
    }
    if (next.phase != VoicePhase.processing || previous?.phase == VoicePhase.processing) return;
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

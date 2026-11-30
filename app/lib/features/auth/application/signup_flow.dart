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

enum SignupStep { name, email, password, create }

class SignupState {
  const SignupState({
    this.step = SignupStep.name,
    this.confirming = false,
    this.name = '',
    this.email = '',
    this.password = '',
    this.passwordMade = false,
    this.heard,
    this.speaking = false,
    this.speakingLevel = 0,
    this.handsFree = false,
    this.busy = false,
    this.error,
    this.hint,
  });

  final SignupStep step;
  final bool confirming;
  final String name;
  final String email;
  final String password;
  final bool passwordMade;
  final String? heard;
  final bool speaking;
  final double speakingLevel;
  final bool handsFree;
  final bool busy;
  final ApiException? error;
  final String? hint;

  bool get asksYesNo => confirming || step == SignupStep.create;

  String? valueOf(SignupStep of) => switch (of) {
    SignupStep.name => name.isEmpty ? null : name,
    SignupStep.email => email.isEmpty ? null : email,
    SignupStep.password => password.isEmpty ? null : password,
    SignupStep.create => null,
  };

  SignupState copyWith({
    SignupStep? step,
    bool? confirming,
    String? name,
    String? email,
    String? password,
    bool? passwordMade,
    String? Function()? heard,
    bool? speaking,
    double? speakingLevel,
    bool? handsFree,
    bool? busy,
    ApiException? Function()? error,
    String? Function()? hint,
  }) => SignupState(
    step: step ?? this.step,
    confirming: confirming ?? this.confirming,
    name: name ?? this.name,
    email: email ?? this.email,
    password: password ?? this.password,
    passwordMade: passwordMade ?? this.passwordMade,
    heard: heard != null ? heard() : this.heard,
    speaking: speaking ?? this.speaking,
    speakingLevel: speakingLevel ?? this.speakingLevel,
    handsFree: handsFree ?? this.handsFree,
    busy: busy ?? this.busy,
    error: error != null ? error() : this.error,
    hint: hint != null ? hint() : this.hint,
  );
}

final signupFlowProvider = NotifierProvider.autoDispose<SignupFlow, SignupState>(SignupFlow.new);

class SignupFlow extends Notifier<SignupState> {
  AppLocalizations? _l;
  Timer? _listenTimer;
  StreamSubscription<double>? _levels;
  int _turn = 0;

  late Speaker _speaker;

  @override
  SignupState build() {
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
    return SignupState(handsFree: ref.read(handsFreeProvider));
  }

  void attach(AppLocalizations l) => _l = l;

  void start() {
    if (state.handsFree && !state.speaking) unawaited(_ask());
  }

  bool get _both => state.step == SignupStep.name && state.confirming && state.email.isNotEmpty;

  String question(AppLocalizations l, {String? spokenEmail}) {
    final s = state;
    final asked = switch (s.step) {
      SignupStep.name when _both => l.voiceDetailsCheck(s.name, spokenEmail ?? s.email),
      SignupStep.name => s.confirming ? l.voiceNameCheck(s.name) : l.voiceAskName,
      SignupStep.email =>
        s.confirming ? l.voiceEmailCheck(spokenEmail ?? s.email) : l.voiceAskEmail,
      SignupStep.password => l.signupPasswordAsk,
      SignupStep.create => l.signupCreateAsk(s.name),
    };
    final hint = s.hint;
    return hint == null ? asked : '$hint $asked';
  }

  Future<void> replay() async {
    state = state.copyWith(handsFree: true);
    await _stopSpeaking();
    await _ask();
  }

  void typed(String text) => unawaited(_answer(text, typed: true));

  void edit(SignupStep step) {
    unawaited(_cancelListening());
    state = state.copyWith(
      step: step,
      confirming: false,
      heard: () => null,
      hint: () => null,
      error: () => null,
    );
    unawaited(_ask());
  }

  Future<void> yes() => _answer(_l?.valueYes ?? 'yes', typed: true, yesNo: true);

  Future<void> no() => _answer(_l?.valueNo ?? 'no', typed: true, yesNo: false);

  Future<void> makePassword() async {
    final l = _l;
    final password = generatePassword();
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    final spoken = passwordForSpeech(password, hindi: language == AppLanguage.hi);
    state = state.copyWith(
      password: password,
      passwordMade: true,
      step: SignupStep.create,
      heard: () => null,
      hint: () => l?.signupPasswordMade(spoken),
    );
    await _ask();
  }

  Future<void> _answer(String text, {required bool typed, bool? yesNo}) async {
    final l = _l;
    final said = text.trim();
    if (l == null || said.isEmpty || state.busy) return;
    final turn = ++_turn;
    await _cancelListening();
    await _stopSpeaking();
    final s = state;
    final password = typed && yesNo == null && s.step == SignupStep.password;
    state = state.copyWith(
      heard: () => password ? null : said,
      error: () => null,
      hint: () => null,
    );
    if (password) {
      if (validateNewPassword(said, s.email, l) != null) return;
      state = state.copyWith(password: said, passwordMade: false);
      return _next(SignupStep.create);
    }
    final ask = _askOf(s);
    final reading = switch (yesNo) {
      true => const Understood(Reading.yes),
      false => const Understood(Reading.no),
      null when typed => _byRules(ask, said, typed: true),
      null => await _read(ask, question(l), said),
    };
    if (!ref.mounted || turn != _turn) return;
    await _act(l, s, reading, said, typed: typed);
  }

  String _askOf(SignupState s) => switch (s.step) {
    SignupStep.name when _both => 'confirm_details',
    SignupStep.name => s.confirming ? 'confirm_name' : 'name',
    SignupStep.email => s.confirming ? 'confirm_email' : 'email',
    _ => 'yes_no',
  };

  Future<Understood> _read(String ask, String asked, String said) async {
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    try {
      return await ref
          .read(authApiProvider)
          .understand(ask: ask, question: asked, heard: said, language: language.name)
          .timeout(const Duration(seconds: 6));
    } on Object {
      return _byRules(ask, said, typed: false);
    }
  }

  Understood _byRules(String ask, String said, {required bool typed}) {
    final value = switch (ask) {
      'name' => spokenName(said),
      'email' => typed && isEmail(said) ? said.toLowerCase() : spokenEmail(said),
      _ => null,
    };
    if (ask == 'name' || ask == 'email') {
      return value == null || value.isEmpty
          ? const Understood(Reading.unclear)
          : Understood(Reading.result, result: value, fields: {ask: value});
    }
    return switch (yesOrNo(said)) {
      true => const Understood(Reading.yes),
      false => const Understood(Reading.no),
      null => const Understood(Reading.unclear),
    };
  }

  Future<void> _act(
    AppLocalizations l,
    SignupState s,
    Understood reading,
    String said, {
    required bool typed,
  }) async {
    final unclear = switch (s.step) {
      SignupStep.name when !s.confirming => l.voiceSayAgain,
      SignupStep.email when !s.confirming => l.voiceEmailAgain,
      _ => l.voiceYesNo,
    };
    switch ((s.step, s.confirming, reading.reading)) {
      case (_, _, Reading.repeat):
        return _ask();
      case (_, _, Reading.offTopic):
        if (!typed && await ref.read(voiceCommandsProvider).tapMeant(said, question: question(l))) {
          return;
        }
        return _again(l.signupOffTopic);
      case (SignupStep.name || SignupStep.email, _, Reading.result):
        return _fill(l, s, reading.fields, typed: typed, unclear: unclear);
      case (SignupStep.name, true, Reading.yes):
        return _next(s.email.isNotEmpty ? SignupStep.password : SignupStep.email);
      case (SignupStep.email, true, Reading.yes):
        return _next(SignupStep.password);
      case (SignupStep.name, true, Reading.no):
        state = state.copyWith(name: '', email: '', confirming: false);
        return _ask();
      case (SignupStep.email, true, Reading.no):
        state = state.copyWith(email: '', confirming: false);
        return _ask();
      case (SignupStep.password, _, Reading.yes):
        return makePassword();
      case (SignupStep.password, _, Reading.no):
        return _again(l.signupPasswordOwn);
      case (SignupStep.create, _, Reading.yes):
        return create();
      case (SignupStep.create, _, Reading.no):
        state = state.copyWith(hint: () => l.voiceNotCreated);
        return;
      default:
        return _again(unclear);
    }
  }

  Future<void> _fill(
    AppLocalizations l,
    SignupState s,
    Map<String, String> fields, {
    required bool typed,
    required String unclear,
  }) async {
    final name = fields['name'];
    final email = fields['email']?.toLowerCase();
    final goodName = name != null && validateName(name, l) == null ? name : null;
    final goodEmail = email != null && isEmail(email) ? email : null;
    state = state.copyWith(name: goodName, email: goodEmail);
    final asked = s.step == SignupStep.name ? goodName : goodEmail;
    if (asked == null) {
      return goodName == null && goodEmail == null ? _again(unclear) : _ask();
    }
    state = state.copyWith(confirming: !typed);
    if (!typed) return _ask();
    return _next(s.step == SignupStep.name ? SignupStep.email : SignupStep.password);
  }

  Future<void> create() async {
    final s = state;
    if (s.busy) return;
    final keeper = ref.read(passwordKeeperProvider);
    await _cancelListening();
    state = state.copyWith(busy: true, error: () => null);
    try {
      await ref
          .read(authControllerProvider.notifier)
          .signup(name: s.name, email: s.email, password: s.password);
      unawaited(keeper.keep(email: s.email, password: s.password, name: s.name));
    } on ApiException catch (e) {
      if (!ref.mounted) return;
      final back = switch (e.problem) {
        ApiProblem.emailTaken => SignupStep.email,
        ApiProblem.weakPassword => SignupStep.password,
        _ => null,
      };
      final l = _l;
      state = state.copyWith(
        busy: false,
        error: () => e,
        step: back,
        confirming: back == null ? null : false,
        email: back == SignupStep.email ? '' : null,
        hint: () => l == null ? null : e.message(l),
      );
      await _ask();
      return;
    }
    if (ref.mounted) state = state.copyWith(busy: false);
  }

  Future<void> _again(String hint) async {
    state = state.copyWith(hint: () => hint);
    await _ask();
  }

  Future<void> _next(SignupStep step) async {
    final heardEmail = step == SignupStep.email && state.email.isNotEmpty;
    state = state.copyWith(step: step, confirming: heardEmail, heard: () => null);
    await _ask();
  }

  Future<String?> _emailForSpeech(AppLanguage language) async {
    final s = state;
    if (!((s.step == SignupStep.email && s.confirming) || _both)) return null;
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
    unawaited(_answer(words, typed: false));
  }
}

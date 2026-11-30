import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/microphone.dart';
import 'voice_commands.dart';
import '../data/sarvam_microphone.dart';
import '../data/speech_api.dart';
import '../../../core/config/env.dart';
import '../../../core/language/language.dart';

enum VoicePhase {
  checking,
  unsupported,
  explainPermission,
  requestingPermission,
  denied,
  blocked,
  ready,
  listening,
  noAnswer,
  noSpeech,
  processing,
  interrupted,
}

enum Interruption { phoneCall, background, deviceChanged, offline, failed, voiceDown }

class VoiceConfig {
  const VoiceConfig({
    this.noAnswer = const Duration(seconds: 5),
    this.endOfSpeech = const Duration(seconds: 2),
    this.maxTurn = const Duration(seconds: 25),
    this.speechLevel = 0.15,
  });

  final Duration noAnswer;
  final Duration endOfSpeech;
  final Duration maxTurn;
  final double speechLevel;
}

class VoiceState {
  const VoiceState({
    required this.phase,
    this.interruption,
    this.level = 0,
    this.heard,
    this.partial = '',
    this.heardSpeech = false,
  });

  final VoicePhase phase;
  final Interruption? interruption;
  final double level;
  final Heard? heard;
  final String partial;
  final bool heardSpeech;

  bool get canListen => const {
    VoicePhase.ready,
    VoicePhase.noAnswer,
    VoicePhase.noSpeech,
    VoicePhase.interrupted,
  }.contains(phase);

  VoiceState copyWith({double? level, String? partial, bool? heardSpeech}) => VoiceState(
    phase: phase,
    interruption: interruption,
    level: level ?? this.level,
    heard: heard,
    partial: partial ?? this.partial,
    heardSpeech: heardSpeech ?? this.heardSpeech,
  );
}

final speechApiProvider = Provider<SpeechApi>((ref) => HttpSpeechApi(apiBaseUrl()));

final microphoneProvider = Provider<Microphone>((ref) {
  final language = ref.watch(languageControllerProvider) ?? AppLanguage.hi;
  final mic = SarvamMicrophone(ref.watch(speechApiProvider), language: language.speechLocale);
  ref.onDispose(mic.dispose);
  return mic;
});

final voiceConfigProvider = Provider<VoiceConfig>((_) => const VoiceConfig());

final handsFreeProvider = NotifierProvider<HandsFree, bool>(HandsFree.new);

class HandsFree extends Notifier<bool> {
  @override
  bool build() => false;

  void on() => state = true;

  void off() => state = false;
}

const _maxMisses = 2;
const _settle = Duration(milliseconds: 600);

final voiceControllerProvider = NotifierProvider<VoiceController, VoiceState>(VoiceController.new);

class VoiceController extends Notifier<VoiceState> {
  late Microphone _mic;
  late VoiceConfig _config;
  int _denials = 0;
  Timer? _silenceTimer;
  Timer? _maxTurnTimer;
  StreamSubscription<double>? _levels;
  StreamSubscription<String>? _partials;
  StreamSubscription<CaptureEnd>? _endings;
  int _misses = 0;
  bool _claimed = false;

  void claim() => _claimed = true;

  @override
  VoiceState build() {
    _mic = ref.watch(microphoneProvider);
    _config = ref.watch(voiceConfigProvider);
    ref.onDispose(_teardown);
    unawaited(_check());
    return const VoiceState(phase: VoicePhase.checking);
  }

  Future<void> _check() async {
    if (!await _mic.isSupported()) {
      if (ref.mounted && state.phase == VoicePhase.checking) _go(VoicePhase.unsupported);
      return;
    }
    final granted = await _mic.hasPermission();
    if (!ref.mounted || state.phase != VoicePhase.checking) return;
    _go(granted ? VoicePhase.ready : VoicePhase.explainPermission);
  }

  Future<void> allowMicrophone() async {
    const asking = {VoicePhase.explainPermission, VoicePhase.denied, VoicePhase.blocked};
    if (!asking.contains(state.phase)) return;
    _go(VoicePhase.requestingPermission);
    final granted = await _mic.requestPermission();
    if (!ref.mounted) return;
    if (granted) {
      _denials = 0;
      _go(VoicePhase.ready);
      return;
    }
    _denials++;
    _go(_denials >= 2 ? VoicePhase.blocked : VoicePhase.denied);
  }

  Future<void> startListening() async {
    if (!state.canListen) return;
    ref.read(handsFreeProvider.notifier).on();
    _go(VoicePhase.listening);
    _levels = _mic.levels.listen(_onLevel);
    _partials = _mic.partials.listen(_onPartial);
    _endings = _mic.endings.listen((end) => _interrupt(_fromCapture(end)));
    try {
      await _mic.start();
    } on Object {
      await _interrupt(Interruption.failed);
      return;
    }
    if (!ref.mounted || state.phase != VoicePhase.listening) return;
    _maxTurnTimer = Timer(_config.maxTurn, () => unawaited(stopListening()));
    _armSilence();
  }

  Future<void> stopListening({bool byUser = false}) async {
    if (state.phase != VoicePhase.listening) return;
    final heard = state.heardSpeech;
    _stopTimers();
    _unsubscribe();
    if (!heard) {
      await _mic.cancel();
      _go(VoicePhase.noSpeech);
      _missed(closed: byUser);
      return;
    }
    final Heard result;
    try {
      result = await _mic.stop();
    } on VoiceUnavailable {
      ref.read(handsFreeProvider.notifier).off();
      _go(VoicePhase.interrupted, interruption: Interruption.voiceDown);
      return;
    } on Object {
      _go(VoicePhase.interrupted, interruption: Interruption.failed);
      return;
    }
    if (!ref.mounted) return;
    if (result.isEmpty) {
      _go(VoicePhase.noSpeech);
      _missed(closed: byUser);
      return;
    }
    _misses = 0;
    final words = result.transcript?.trim() ?? '';
    final commands = ref.read(voiceCommandsProvider);
    if (words.isNotEmpty && await commands.tapNamed(words)) {
      if (ref.mounted) _go(VoicePhase.ready);
      return;
    }
    if (!ref.mounted) return;
    state = VoiceState(phase: VoicePhase.processing, heard: result);
    if (words.isNotEmpty) scheduleMicrotask(() => unawaited(_ifUnclaimed(result, words)));
  }

  Future<void> _ifUnclaimed(Heard result, String words) async {
    if (!ref.mounted || state.phase != VoicePhase.processing) return;
    if (!identical(state.heard, result)) return;
    finishProcessing();
    final commands = ref.read(voiceCommandsProvider);
    if (await commands.tapMeant(words)) return;
    await commands.sayNotFound();
  }

  Future<void> cancelListening() async {
    if (state.phase != VoicePhase.listening) return;
    _stopTimers();
    _unsubscribe();
    await _mic.cancel();
    _go(VoicePhase.ready);
  }

  void finishProcessing() {
    if (state.phase == VoicePhase.processing) _go(VoicePhase.ready);
  }

  void appPaused() {
    if (state.phase == VoicePhase.listening) unawaited(_interrupt(Interruption.background));
  }

  void _onLevel(double level) {
    if (state.phase != VoicePhase.listening) return;
    final speaking = level >= _config.speechLevel;
    state = state.copyWith(level: level, heardSpeech: state.heardSpeech || speaking);
    if (speaking) _armSilence();
  }

  void _onPartial(String text) {
    if (state.phase != VoicePhase.listening || text.trim().isEmpty) return;
    state = state.copyWith(partial: text, heardSpeech: true);
    _armSilence();
  }

  void _armSilence() {
    _silenceTimer?.cancel();
    _silenceTimer = state.heardSpeech
        ? Timer(_config.endOfSpeech, () => unawaited(stopListening()))
        : Timer(_config.noAnswer, () => unawaited(_noAnswer()));
  }

  Future<void> _noAnswer() async {
    if (state.phase != VoicePhase.listening) return;
    _stopTimers();
    _unsubscribe();
    await _mic.cancel();
    _go(VoicePhase.noAnswer);
    _missed(closed: false);
  }

  void _missed({required bool closed}) {
    _claimed = false;
    scheduleMicrotask(() => unawaited(_sayMissed(closed: closed)));
  }

  Future<void> _sayMissed({required bool closed}) async {
    if (!ref.mounted || _claimed) return;
    final commands = ref.read(voiceCommandsProvider);
    if (closed) {
      _misses = 0;
      await commands.sayMicClosed();
      return;
    }
    _misses++;
    if (_misses > _maxMisses) return;
    await commands.sayNotHeard();
    await Future<void>.delayed(_settle);
    if (!ref.mounted || !state.canListen || !ref.read(handsFreeProvider)) return;
    await startListening();
  }

  Future<void> _interrupt(Interruption cause) async {
    if (state.phase != VoicePhase.listening) return;
    _go(VoicePhase.interrupted, interruption: cause);
    _stopTimers();
    _unsubscribe();
    await _mic.cancel();
    if (cause == Interruption.failed || cause == Interruption.deviceChanged) {
      _missed(closed: false);
    }
  }

  Interruption _fromCapture(CaptureEnd end) => switch (end) {
    CaptureEnd.phoneCall => Interruption.phoneCall,
    CaptureEnd.deviceChanged => Interruption.deviceChanged,
    CaptureEnd.offline => Interruption.offline,
    CaptureEnd.failed => Interruption.failed,
  };

  void _go(VoicePhase phase, {Interruption? interruption}) {
    if (!ref.mounted) return;
    state = VoiceState(phase: phase, interruption: interruption);
  }

  void _stopTimers() {
    _silenceTimer?.cancel();
    _maxTurnTimer?.cancel();
  }

  void _unsubscribe() {
    unawaited(_levels?.cancel());
    unawaited(_partials?.cancel());
    unawaited(_endings?.cancel());
    _levels = null;
    _partials = null;
    _endings = null;
  }

  void _teardown() {
    _stopTimers();
    _unsubscribe();
  }
}

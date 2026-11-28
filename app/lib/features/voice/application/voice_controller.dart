import 'dart:async';
import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/microphone.dart';

enum VoicePhase {
  checking,
  explainPermission,
  requestingPermission,
  denied,
  blocked,
  ready,
  listening,
  tooShort,
  noSpeech,
  processing,
  interrupted,
}

enum Interruption { phoneCall, background, deviceChanged, failed }

class VoiceConfig {
  const VoiceConfig({
    this.minHold = const Duration(milliseconds: 400),
    this.silenceLimit = const Duration(seconds: 8),
    this.maxTurn = const Duration(seconds: 60),
    this.speechLevel = 0.15,
  });

  final Duration minHold;
  final Duration silenceLimit;
  final Duration maxTurn;
  final double speechLevel;
}

class VoiceState {
  const VoiceState({
    required this.phase,
    this.interruption,
    this.level = 0,
    this.recording,
    this.heardSpeech = false,
  });

  final VoicePhase phase;
  final Interruption? interruption;
  final double level;
  final Uint8List? recording;
  final bool heardSpeech;

  bool get canListen => const {
    VoicePhase.ready,
    VoicePhase.tooShort,
    VoicePhase.noSpeech,
    VoicePhase.interrupted,
  }.contains(phase);

  VoiceState copyWith({double? level, bool? heardSpeech}) => VoiceState(
    phase: phase,
    interruption: interruption,
    level: level ?? this.level,
    recording: recording,
    heardSpeech: heardSpeech ?? this.heardSpeech,
  );
}

final microphoneProvider = Provider<Microphone>((ref) {
  final mic = RecordMicrophone();
  ref.onDispose(mic.dispose);
  return mic;
});

final voiceConfigProvider = Provider<VoiceConfig>((_) => const VoiceConfig());

final voiceControllerProvider = NotifierProvider<VoiceController, VoiceState>(VoiceController.new);

class VoiceController extends Notifier<VoiceState> {
  late Microphone _mic;
  late VoiceConfig _config;
  int _denials = 0;
  bool _held = false;
  Timer? _minHoldTimer;
  Timer? _silenceTimer;
  Timer? _maxTurnTimer;
  StreamSubscription<double>? _levels;
  StreamSubscription<CaptureEnd>? _endings;

  @override
  VoiceState build() {
    _mic = ref.watch(microphoneProvider);
    _config = ref.watch(voiceConfigProvider);
    ref.onDispose(_teardown);
    unawaited(_check());
    return const VoiceState(phase: VoicePhase.checking);
  }

  Future<void> _check() async {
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
    _go(VoicePhase.listening);
    _held = false;
    _levels = _mic.levels.listen(_onLevel);
    _endings = _mic.endings.listen((end) => _interrupt(_fromCapture(end)));
    try {
      await _mic.start();
    } on Object {
      await _interrupt(Interruption.failed);
      return;
    }
    if (!ref.mounted || state.phase != VoicePhase.listening) return;
    _minHoldTimer = Timer(_config.minHold, () => _held = true);
    _maxTurnTimer = Timer(_config.maxTurn, () => unawaited(stopListening()));
    _armSilence();
  }

  Future<void> stopListening() async {
    if (state.phase != VoicePhase.listening) return;
    final held = _held;
    final heard = state.heardSpeech;
    _stopTimers();
    _unsubscribe();
    if (!held) {
      await _mic.cancel();
      _go(VoicePhase.tooShort);
      return;
    }
    if (!heard) {
      await _mic.cancel();
      _go(VoicePhase.noSpeech);
      return;
    }
    final Uint8List audio;
    try {
      audio = await _mic.stop();
    } on Object {
      _go(VoicePhase.interrupted, interruption: Interruption.failed);
      return;
    }
    if (!ref.mounted) return;
    state = VoiceState(phase: VoicePhase.processing, recording: audio);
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
    if (speaking) _armSilence();
    state = state.copyWith(level: level, heardSpeech: state.heardSpeech || speaking);
  }

  void _armSilence() {
    _silenceTimer?.cancel();
    _silenceTimer = Timer(_config.silenceLimit, () => unawaited(_silenceReached()));
  }

  Future<void> _silenceReached() async {
    if (state.phase != VoicePhase.listening) return;
    _stopTimers();
    _unsubscribe();
    await _mic.cancel();
    _go(VoicePhase.noSpeech);
  }

  Future<void> _interrupt(Interruption cause) async {
    if (state.phase != VoicePhase.listening) return;
    _go(VoicePhase.interrupted, interruption: cause);
    _stopTimers();
    _unsubscribe();
    await _mic.cancel();
  }

  Interruption _fromCapture(CaptureEnd end) => switch (end) {
    CaptureEnd.phoneCall => Interruption.phoneCall,
    CaptureEnd.deviceChanged => Interruption.deviceChanged,
    CaptureEnd.failed => Interruption.failed,
  };

  void _go(VoicePhase phase, {Interruption? interruption}) {
    if (!ref.mounted) return;
    state = VoiceState(phase: phase, interruption: interruption);
  }

  void _stopTimers() {
    _minHoldTimer?.cancel();
    _silenceTimer?.cancel();
    _maxTurnTimer?.cancel();
  }

  void _unsubscribe() {
    unawaited(_levels?.cancel());
    unawaited(_endings?.cancel());
    _levels = null;
    _endings = null;
  }

  void _teardown() {
    _stopTimers();
    _unsubscribe();
  }
}

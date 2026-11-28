import 'dart:async';

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/widgets.dart';
import 'package:record/record.dart';
import 'package:speech_to_text/speech_recognition_error.dart';
import 'package:speech_to_text/speech_recognition_result.dart';
import 'package:speech_to_text/speech_to_text.dart';

import 'microphone.dart';

const _offline = {'network', 'error_network', 'error_network_timeout', 'error_server'};
const _harmless = {'no-speech', 'error_no_match', 'error_speech_timeout', 'aborted'};
const _captureLost = {
  'audio-capture',
  'error_audio',
  'error_audio_error',
  'error_busy',
  'error_client',
  'error_recognizer_busy',
};

CaptureEnd? captureEndForSpeechError(String code, {required bool appWasInterrupted}) {
  if (_harmless.contains(code)) return null;
  if (_offline.contains(code)) return CaptureEnd.offline;
  if (_captureLost.contains(code) && appWasInterrupted) return CaptureEnd.phoneCall;
  return CaptureEnd.failed;
}

double levelFromPlatform(double raw) {
  if (raw < -2) return levelFromDecibels(raw);
  return ((raw + 2) / 12).clamp(0.0, 1.0);
}

class PlatformSpeechMicrophone with WidgetsBindingObserver implements Microphone {
  PlatformSpeechMicrophone({
    SpeechToText? speech,
    AudioRecorder? permissions,
    this.localeId = 'hi_IN',
  }) : _speech = speech ?? SpeechToText(),
       _permissions = permissions ?? AudioRecorder() {
    WidgetsBinding.instance.addObserver(this);
  }

  static const _interruptWindow = Duration(seconds: 3);
  static const _finalWait = Duration(seconds: 2);

  final String localeId;
  final SpeechToText _speech;
  final AudioRecorder _permissions;
  final _levels = StreamController<double>.broadcast();
  final _partials = StreamController<String>.broadcast();
  final _endings = StreamController<CaptureEnd>.broadcast();
  bool _ready = false;
  bool _active = false;
  bool _gotLevels = false;
  String _words = '';
  Completer<String>? _final;
  DateTime? _interruptedAt;

  @override
  Stream<double> get levels => _levels.stream;

  @override
  Stream<String> get partials => _partials.stream;

  @override
  Stream<CaptureEnd> get endings => _endings.stream;

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed) _interruptedAt = DateTime.now();
  }

  bool get _recentlyInterrupted {
    final at = _interruptedAt;
    return at != null && DateTime.now().difference(at) < _interruptWindow;
  }

  Future<bool> _init() async {
    if (_ready) return true;
    _ready = await _speech.initialize(onError: _onError, onStatus: _onStatus);
    return _ready;
  }

  @override
  Future<bool> isSupported() async {
    if (!kIsWeb) return true;
    try {
      return await _speech.hasPermission;
    } on Object {
      return false;
    }
  }

  @override
  Future<bool> hasPermission() async {
    try {
      final mic = await _permissions.hasPermission(request: false);
      if (!mic) return false;
      return kIsWeb || await _speech.hasPermission;
    } on Object {
      return false;
    }
  }

  @override
  Future<bool> requestPermission() async {
    try {
      return await _permissions.hasPermission() && await _init();
    } on Object {
      return false;
    }
  }

  @override
  Future<void> start() async {
    if (!await _init()) throw StateError('Speech recognition is not available.');
    _words = '';
    _gotLevels = false;
    _final = null;
    _active = true;
    await _speech.listen(
      onResult: _onResult,
      onSoundLevelChange: _onSound,
      listenOptions: SpeechListenOptions(
        localeId: localeId,
        listenMode: ListenMode.dictation,
        listenFor: const Duration(seconds: 60),
        pauseFor: const Duration(seconds: 10),
      ),
    );
  }

  void _onResult(SpeechRecognitionResult result) {
    _words = result.recognizedWords;
    if (_words.isNotEmpty) {
      _partials.add(_words);
      if (!_gotLevels) _levels.add(0.55);
    }
    final pending = _final;
    if (result.finalResult && pending != null && !pending.isCompleted) pending.complete(_words);
  }

  void _onSound(double raw) {
    _gotLevels = true;
    if (_active) _levels.add(levelFromPlatform(raw));
  }

  void _onStatus(String status) {
    if (status != SpeechToText.doneStatus && status != SpeechToText.notListeningStatus) return;
    final pending = _final;
    if (pending != null && !pending.isCompleted) pending.complete(_words);
  }

  void _onError(SpeechRecognitionError error) {
    final pending = _final;
    if (pending != null && !pending.isCompleted) pending.complete(_words);
    if (!_active) return;
    final end = captureEndForSpeechError(error.errorMsg, appWasInterrupted: _recentlyInterrupted);
    if (end != null) _endings.add(end);
  }

  @override
  Future<Heard> stop() async {
    _active = false;
    final pending = _final = Completer<String>();
    await _speech.stop();
    final words = await pending.future.timeout(_finalWait, onTimeout: () => _words);
    return Heard(transcript: words.trim());
  }

  @override
  Future<void> cancel() async {
    _active = false;
    await _speech.cancel();
  }

  @override
  Future<void> dispose() async {
    WidgetsBinding.instance.removeObserver(this);
    await _speech.cancel();
    await _permissions.dispose();
    await _levels.close();
    await _partials.close();
    await _endings.close();
  }
}

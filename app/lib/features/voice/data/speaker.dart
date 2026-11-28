import 'dart:async';

import 'package:flutter_tts/flutter_tts.dart';

abstract interface class Speaker {
  Future<void> speak(String text, {required String language});
  Future<void> stop();
  Stream<double> get levels;
}

class TtsSpeaker implements Speaker {
  TtsSpeaker({FlutterTts? tts, this.rate = 0.45}) : _tts = tts ?? FlutterTts();

  final FlutterTts _tts;
  final double rate;
  String? _language;
  final _levels = StreamController<double>.broadcast();
  bool _configured = false;
  Completer<void>? _done;

  @override
  Stream<double> get levels => _levels.stream;

  Future<void> _configure() async {
    if (_configured) return;
    _configured = true;
    await _tts.setSpeechRate(rate);
    _tts
      ..setProgressHandler((text, start, end, word) => _levels.add(wordLevel(word)))
      ..setCompletionHandler(_finish)
      ..setCancelHandler(_finish)
      ..setErrorHandler((_) => _finish());
  }

  void _finish() {
    _levels.add(0);
    final done = _done;
    if (done != null && !done.isCompleted) done.complete();
  }

  @override
  Future<void> speak(String text, {required String language}) async {
    await _configure();
    if (_language != language) {
      _language = language;
      await _tts.setLanguage(language);
    }
    _finish();
    final done = _done = Completer<void>();
    _levels.add(0.5);
    final started = await _tts.speak(text);
    if (started != 1 && started != true) _finish();
    await done.future.timeout(Duration(seconds: 8 + text.length ~/ 8), onTimeout: _finish);
  }

  @override
  Future<void> stop() async {
    await _tts.stop();
    _finish();
  }
}

double wordLevel(String word) => (0.35 + word.runes.length * 0.07).clamp(0.35, 0.95);

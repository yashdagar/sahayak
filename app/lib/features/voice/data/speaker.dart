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
  int _generation = 0;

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
    final generation = ++_generation;
    for (final part in speechParts(text)) {
      if (generation != _generation) return;
      await _say(part);
    }
  }

  Future<void> _say(String part) async {
    _finish();
    final done = _done = Completer<void>();
    _levels.add(0.5);
    final started = await _tts.speak(part);
    if (speechRefused(started)) _finish();
    await done.future.timeout(speechTimeout(part), onTimeout: _finish);
  }

  @override
  Future<void> stop() async {
    _generation++;
    await _tts.stop();
    _finish();
  }
}

List<String> speechParts(String text, {int longest = 140}) {
  final sentences = RegExp(r'[^.!?।]+[.!?।]*').allMatches(text).map((m) => m.group(0)!.trim());
  final parts = <String>[];
  for (final sentence in sentences.where((s) => s.isNotEmpty)) {
    if (sentence.length <= longest) {
      parts.add(sentence);
      continue;
    }
    var current = '';
    for (final piece in sentence.split(RegExp(r'(?<=,)\s+'))) {
      if (current.isNotEmpty && current.length + piece.length + 1 > longest) {
        parts.add(current);
        current = piece;
      } else {
        current = current.isEmpty ? piece : '$current $piece';
      }
    }
    if (current.isNotEmpty) parts.add(current);
  }
  return parts;
}

bool speechRefused(Object? result) => result == 0 || result == false;

Duration speechTimeout(String part) => Duration(seconds: 6 + part.runes.length ~/ 4);

double wordLevel(String word) => (0.35 + word.runes.length * 0.07).clamp(0.35, 0.95);

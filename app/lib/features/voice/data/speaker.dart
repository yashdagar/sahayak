import 'dart:async';
import 'dart:math';
import 'dart:typed_data';

import 'package:audioplayers/audioplayers.dart';

import 'speech_api.dart';

abstract interface class Speaker {
  Future<void> speak(String text, {required String language});
  Future<void> stop();
  Stream<double> get levels;
}

class SarvamSpeaker implements Speaker {
  SarvamSpeaker(this._api, {AudioPlayer? player}) : _player = player ?? AudioPlayer();

  static const _pulseEvery = Duration(milliseconds: 90);

  final SpeechApi _api;
  final AudioPlayer _player;
  final _levels = StreamController<double>.broadcast();
  Completer<void>? _done;
  Timer? _pulse;
  int _generation = 0;

  @override
  Stream<double> get levels => _levels.stream;

  @override
  Future<void> speak(String text, {required String language}) async {
    final generation = ++_generation;
    final parts = speechParts(text, longest: 400);
    final audios = [
      for (final part in parts)
        _api.speak(part, language: language).then<Uint8List?>((a) => a, onError: (_) => null),
    ];
    for (var i = 0; i < parts.length; i++) {
      final audio = await audios[i];
      if (generation != _generation) return;
      if (audio == null || audio.isEmpty) continue;
      await _play(audio, parts[i]);
    }
  }

  Future<void> _play(Uint8List audio, String part) async {
    _finish();
    final done = _done = Completer<void>();
    final ended = _player.onPlayerComplete.listen((_) => _finish());
    try {
      await _player.play(BytesSource(audio, mimeType: 'audio/wav'));
      _startPulse();
      await done.future.timeout(speechTimeout(part), onTimeout: _finish);
    } on Object {
      _finish();
    } finally {
      await ended.cancel();
    }
  }

  void _startPulse() {
    _pulse?.cancel();
    var tick = 0;
    _pulse = Timer.periodic(_pulseEvery, (_) {
      tick++;
      _levels.add(0.45 + 0.4 * sin(tick * 0.9).abs());
    });
  }

  void _finish() {
    _pulse?.cancel();
    _pulse = null;
    _levels.add(0);
    final done = _done;
    if (done != null && !done.isCompleted) done.complete();
  }

  @override
  Future<void> stop() async {
    _generation++;
    _finish();
    await _player.stop();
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

Duration speechTimeout(String part) => Duration(seconds: 6 + part.runes.length ~/ 4);

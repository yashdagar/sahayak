import 'dart:async';
import 'dart:typed_data';

import 'package:sahayak/features/voice/data/microphone.dart';
import 'package:sahayak/features/voice/data/speech_api.dart';

class FakeMicrophone implements Microphone {
  FakeMicrophone({this.granted = true, this.grantOnRequest = true});

  bool granted;
  bool grantOnRequest;
  bool failOnStart = false;
  bool transcriptionDown = false;
  bool supported = true;
  int permissionRequests = 0;
  int starts = 0;
  int stops = 0;
  int cancels = 0;
  bool recording = false;
  final _levels = StreamController<double>.broadcast(sync: true);
  final _endings = StreamController<CaptureEnd>.broadcast(sync: true);
  final _partials = StreamController<String>.broadcast(sync: true);
  String? transcript;
  Uint8List? audio = Uint8List.fromList([1, 2, 3]);

  void speak([double level = 0.6]) => _levels.add(level);
  void hear(String words) {
    transcript = words;
    _partials.add(words);
  }

  void silence() => _levels.add(0.02);
  void end(CaptureEnd reason) => _endings.add(reason);

  @override
  Stream<double> get levels => _levels.stream;

  @override
  Stream<CaptureEnd> get endings => _endings.stream;

  @override
  Stream<String> get partials => _partials.stream;

  @override
  Future<bool> isSupported() async => supported;

  @override
  Future<bool> hasPermission() async => granted;

  @override
  Future<bool> requestPermission() async {
    permissionRequests++;
    granted = grantOnRequest;
    return granted;
  }

  @override
  Future<void> start() async {
    if (failOnStart) throw StateError('mic busy');
    starts++;
    recording = true;
  }

  @override
  Future<Heard> stop() async {
    stops++;
    recording = false;
    if (transcriptionDown) throw const VoiceUnavailable();
    return Heard(audio: audio, transcript: transcript);
  }

  @override
  Future<void> cancel() async {
    cancels++;
    recording = false;
  }

  @override
  Future<void> dispose() async {}
}

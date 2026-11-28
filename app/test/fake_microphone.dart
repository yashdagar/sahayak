import 'dart:async';
import 'dart:typed_data';

import 'package:sahayak/features/voice/data/microphone.dart';

class FakeMicrophone implements Microphone {
  FakeMicrophone({this.granted = true, this.grantOnRequest = true});

  bool granted;
  bool grantOnRequest;
  bool failOnStart = false;
  int permissionRequests = 0;
  int starts = 0;
  int stops = 0;
  int cancels = 0;
  bool recording = false;
  final _levels = StreamController<double>.broadcast(sync: true);
  final _endings = StreamController<CaptureEnd>.broadcast(sync: true);

  void speak([double level = 0.6]) => _levels.add(level);
  void silence() => _levels.add(0.02);
  void end(CaptureEnd reason) => _endings.add(reason);

  @override
  Stream<double> get levels => _levels.stream;

  @override
  Stream<CaptureEnd> get endings => _endings.stream;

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
  Future<Uint8List> stop() async {
    stops++;
    recording = false;
    return Uint8List.fromList([1, 2, 3]);
  }

  @override
  Future<void> cancel() async {
    cancels++;
    recording = false;
  }

  @override
  Future<void> dispose() async {}
}

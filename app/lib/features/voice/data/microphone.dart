import 'dart:async';
import 'dart:typed_data';

import 'package:record/record.dart';

enum CaptureEnd { phoneCall, deviceChanged, offline, failed }

class Heard {
  const Heard({this.audio, this.transcript});

  final Uint8List? audio;
  final String? transcript;

  bool get isEmpty => (audio == null || audio!.isEmpty) && (transcript ?? '').trim().isEmpty;
}

abstract interface class Microphone {
  Future<bool> isSupported();
  Future<bool> hasPermission();
  Future<bool> requestPermission();
  Future<void> start();
  Future<Heard> stop();
  Future<void> cancel();
  Stream<double> get levels;
  Stream<String> get partials;
  Stream<CaptureEnd> get endings;
  Future<void> dispose();
}

class RecordMicrophone implements Microphone {
  RecordMicrophone({AudioRecorder? recorder}) : _recorder = recorder ?? AudioRecorder();

  static const sampleRate = 16000;
  static const _levelInterval = Duration(milliseconds: 60);

  final AudioRecorder _recorder;
  final _levels = StreamController<double>.broadcast();
  final _endings = StreamController<CaptureEnd>.broadcast();
  final _buffer = BytesBuilder(copy: false);
  StreamSubscription<Uint8List>? _audio;
  StreamSubscription<Amplitude>? _amplitude;
  StreamSubscription<RecordStop>? _stops;

  @override
  Stream<double> get levels => _levels.stream;

  @override
  Stream<CaptureEnd> get endings => _endings.stream;

  @override
  Stream<String> get partials => const Stream.empty();

  @override
  Future<bool> isSupported() async => true;

  @override
  Future<bool> hasPermission() => _recorder.hasPermission(request: false);

  @override
  Future<bool> requestPermission() => _recorder.hasPermission();

  @override
  Future<void> start() async {
    _buffer.clear();
    final stream = await _recorder.startStream(
      const RecordConfig(encoder: AudioEncoder.pcm16bits, sampleRate: sampleRate, numChannels: 1),
    );
    _audio = stream.listen(_buffer.add);
    _amplitude = _recorder
        .onAmplitudeChanged(_levelInterval)
        .listen((a) => _levels.add(levelFromDecibels(a.current)));
    _stops = _recorder.onStopped().listen(_onStopped);
  }

  void _onStopped(RecordStop stop) {
    final end = switch (stop.reason) {
      RecordStopReason.interruption => CaptureEnd.phoneCall,
      RecordStopReason.routeChange => CaptureEnd.deviceChanged,
      RecordStopReason.error => CaptureEnd.failed,
      RecordStopReason.stop => null,
    };
    if (end != null) _endings.add(end);
  }

  Future<void> _detach() async {
    await _stops?.cancel();
    await _amplitude?.cancel();
    await _audio?.cancel();
    _stops = null;
    _amplitude = null;
    _audio = null;
  }

  @override
  Future<Heard> stop() async {
    final stops = _stops;
    _stops = null;
    await stops?.cancel();
    await _recorder.stop();
    await _detach();
    return Heard(audio: wavFromPcm16(_buffer.takeBytes(), sampleRate: sampleRate));
  }

  @override
  Future<void> cancel() async {
    final stops = _stops;
    _stops = null;
    await stops?.cancel();
    await _recorder.cancel();
    await _detach();
    _buffer.clear();
  }

  @override
  Future<void> dispose() async {
    await _detach();
    await _recorder.dispose();
    await _levels.close();
    await _endings.close();
  }
}

double levelFromDecibels(double db) {
  if (db.isNaN) return 0;
  return ((db + 50) / 50).clamp(0.0, 1.0);
}

Uint8List wavFromPcm16(Uint8List pcm, {required int sampleRate, int channels = 1}) {
  const bitsPerSample = 16;
  final byteRate = sampleRate * channels * bitsPerSample ~/ 8;
  final header = ByteData(44)
    ..setUint32(0, 0x52494646)
    ..setUint32(4, 36 + pcm.length, Endian.little)
    ..setUint32(8, 0x57415645)
    ..setUint32(12, 0x666d7420)
    ..setUint32(16, 16, Endian.little)
    ..setUint16(20, 1, Endian.little)
    ..setUint16(22, channels, Endian.little)
    ..setUint32(24, sampleRate, Endian.little)
    ..setUint32(28, byteRate, Endian.little)
    ..setUint16(32, channels * bitsPerSample ~/ 8, Endian.little)
    ..setUint16(34, bitsPerSample, Endian.little)
    ..setUint32(36, 0x64617461)
    ..setUint32(40, pcm.length, Endian.little);
  return (BytesBuilder(copy: false)
        ..add(header.buffer.asUint8List())
        ..add(pcm))
      .takeBytes();
}

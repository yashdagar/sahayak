import 'package:dio/dio.dart';

import 'microphone.dart';
import 'speech_api.dart';

class SarvamMicrophone implements Microphone {
  SarvamMicrophone(this._api, {required this.language, Microphone? recorder})
    : _recorder = recorder ?? RecordMicrophone();

  static const _wavHeader = 44;

  final SpeechApi _api;
  final Microphone _recorder;
  final String language;

  static bool _down(DioException e) {
    final status = e.response?.statusCode ?? 0;
    return status >= 500 ||
        status == 429 ||
        e.type == DioExceptionType.connectionTimeout ||
        e.type == DioExceptionType.receiveTimeout ||
        e.type == DioExceptionType.sendTimeout;
  }

  @override
  Future<bool> isSupported() => _api.available();

  @override
  Future<bool> hasPermission() => _recorder.hasPermission();

  @override
  Future<bool> requestPermission() => _recorder.requestPermission();

  @override
  Future<void> start() => _recorder.start();

  @override
  Future<Heard> stop() async {
    final audio = (await _recorder.stop()).audio;
    if (audio == null || audio.length <= _wavHeader) return const Heard();
    try {
      return Heard(transcript: await _api.transcribe(audio, language: language));
    } on DioException catch (e) {
      if (_down(e)) throw const VoiceUnavailable();
      rethrow;
    }
  }

  @override
  Future<void> cancel() => _recorder.cancel();

  @override
  Stream<double> get levels => _recorder.levels;

  @override
  Stream<String> get partials => const Stream.empty();

  @override
  Stream<CaptureEnd> get endings => _recorder.endings;

  @override
  Future<void> dispose() => _recorder.dispose();
}

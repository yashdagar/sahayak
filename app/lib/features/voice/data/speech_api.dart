import 'dart:typed_data';

import 'package:dio/dio.dart';

class VoiceUnavailable implements Exception {
  const VoiceUnavailable();
}

abstract interface class SpeechApi {
  Future<bool> available();
  Future<String> transcribe(Uint8List wav, {required String language});
  Future<Uint8List> speak(String text, {required String language});
}

class HttpSpeechApi implements SpeechApi {
  HttpSpeechApi(String baseUrl)
    : _dio = Dio(
        BaseOptions(
          baseUrl: baseUrl,
          connectTimeout: const Duration(seconds: 10),
          receiveTimeout: const Duration(seconds: 20),
        ),
      );

  final Dio _dio;
  bool? _available;

  @override
  Future<bool> available() async {
    final known = _available;
    if (known != null) return known;
    try {
      final response = await _dio.get<Map<String, dynamic>>('/api/config');
      final features = response.data?['features'];
      return _available = features is Map && features['sarvam'] == true;
    } on DioException {
      return false;
    }
  }

  @override
  Future<String> transcribe(Uint8List wav, {required String language}) async {
    final response = await _dio.post<Map<String, dynamic>>(
      '/api/speech/transcribe',
      queryParameters: {'language': language},
      data: wav,
      options: Options(contentType: 'audio/wav'),
    );
    return (response.data?['transcript'] as String? ?? '').trim();
  }

  @override
  Future<Uint8List> speak(String text, {required String language}) async {
    final response = await _dio.post<List<int>>(
      '/api/speech/speak',
      data: {'text': text, 'language': language},
      options: Options(contentType: Headers.jsonContentType, responseType: ResponseType.bytes),
    );
    return Uint8List.fromList(response.data ?? const []);
  }
}

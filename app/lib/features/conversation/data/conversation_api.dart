import 'dart:typed_data';

import 'package:dio/dio.dart';

import '../../auth/data/auth_api.dart';
import '../../auth/data/auth_models.dart';
import 'conversation_models.dart';

abstract interface class ConversationApi {
  Future<ConversationPage?> current(String token);
  Future<ConversationPage> start(String token, String key);
  Future<ConversationPage> turn(
    String token,
    String id,
    String text,
    String key, {
    Map<String, Object>? action,
  });
  Future<ConversationPage> sampleDocument(String token, String id, String doc, String key);
  Future<ConversationPage> uploadDocument(
    String token,
    String id,
    String doc,
    Uint8List bytes,
    String filename,
    String key,
  );
}

class HttpConversationApi implements ConversationApi {
  HttpConversationApi(String baseUrl)
    : _dio = Dio(
        BaseOptions(
          baseUrl: baseUrl,
          connectTimeout: const Duration(seconds: 10),
          receiveTimeout: const Duration(seconds: 30),
          contentType: Headers.jsonContentType,
        ),
      );

  final Dio _dio;

  Options _auth(String token, [String? key]) =>
      Options(headers: {'Authorization': 'Bearer $token', 'Idempotency-Key': ?key});

  Future<ConversationPage> _call(Future<Response<Map<String, dynamic>>> Function() request) async {
    try {
      final response = await request();
      return ConversationPage.fromJson(response.data!);
    } on DioException catch (e) {
      throw toApiException(e);
    }
  }

  @override
  Future<ConversationPage?> current(String token) async {
    try {
      return await _call(() => _dio.get('/api/conversations/current', options: _auth(token)));
    } on ApiException catch (e) {
      if (e.problem == ApiProblem.notFound) return null;
      rethrow;
    }
  }

  @override
  Future<ConversationPage> start(String token, String key) =>
      _call(() => _dio.post('/api/conversations', options: _auth(token, key)));

  @override
  Future<ConversationPage> turn(
    String token,
    String id,
    String text,
    String key, {
    Map<String, Object>? action,
  }) => _call(
    () => _dio.post(
      '/api/conversations/$id/turns',
      data: {'text': text, 'action': ?action},
      options: _auth(token, key),
    ),
  );

  @override
  Future<ConversationPage> sampleDocument(String token, String id, String doc, String key) => _call(
    () => _dio.post(
      '/api/conversations/$id/documents',
      data: {'doc': doc, 'demo': true},
      options: _auth(token, key),
    ),
  );

  @override
  Future<ConversationPage> uploadDocument(
    String token,
    String id,
    String doc,
    Uint8List bytes,
    String filename,
    String key,
  ) => _call(
    () => _dio.post(
      '/api/conversations/$id/documents/upload',
      data: FormData.fromMap({
        'doc': doc,
        'file': MultipartFile.fromBytes(bytes, filename: filename),
      }),
      options: _auth(token, key),
    ),
  );
}

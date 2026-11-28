import 'package:dio/dio.dart';

import 'auth_models.dart';

abstract interface class AuthApi {
  Future<Session> signup({required String name, required String email, required String password});
  Future<Session> login({required String email, required String password});
  Future<Session> refresh(String refreshToken);
  Future<void> logout(String refreshToken);
}

class HttpAuthApi implements AuthApi {
  HttpAuthApi(String baseUrl)
    : _dio = Dio(
        BaseOptions(
          baseUrl: baseUrl,
          connectTimeout: const Duration(seconds: 10),
          receiveTimeout: const Duration(seconds: 15),
          contentType: Headers.jsonContentType,
        ),
      );

  final Dio _dio;

  @override
  Future<Session> signup({required String name, required String email, required String password}) =>
      _session('/api/auth/signup', {'name': name, 'email': email, 'password': password});

  @override
  Future<Session> login({required String email, required String password}) =>
      _session('/api/auth/login', {'email': email, 'password': password});

  @override
  Future<Session> refresh(String refreshToken) =>
      _session('/api/auth/refresh', {'refresh_token': refreshToken});

  @override
  Future<void> logout(String refreshToken) async {
    try {
      await _dio.post<void>('/api/auth/logout', data: {'refresh_token': refreshToken});
    } on DioException catch (e) {
      throw toApiException(e);
    }
  }

  Future<Session> _session(String path, Map<String, String> body) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(path, data: body);
      return Session.fromJson(response.data!);
    } on DioException catch (e) {
      throw toApiException(e);
    }
  }
}

ApiException toApiException(DioException error) {
  final response = error.response;
  if (response == null) {
    return const ApiException('Could not reach Sahayak. Check your internet and try again.');
  }
  final status = response.statusCode;
  final data = response.data;
  final fields = <String, String>{};
  var message = switch (status) {
    429 => 'Too many attempts. Please wait a minute and try again.',
    423 => 'Too many failed attempts. Try again in 15 minutes.',
    _ => 'Something went wrong. Please try again.',
  };
  if (data is Map<String, dynamic>) {
    final detail = data['detail'];
    if (detail is String && status != 429) message = detail;
    if (detail is List && detail.isNotEmpty) {
      message = detail.join(' ');
      fields['password'] = detail.first.toString();
    }
    final rawFields = data['fields'];
    if (rawFields is List) {
      for (final f in rawFields.whereType<Map<String, dynamic>>()) {
        final name = f['field'] as String? ?? '';
        if (name.isNotEmpty) fields[name] = _friendlyField(name);
      }
      if (fields.isNotEmpty) message = 'Please fix the highlighted fields.';
    }
  }
  return ApiException(message, status: status, fieldErrors: fields);
}

String _friendlyField(String name) => switch (name) {
  'email' => 'Enter a valid email, like name@example.com',
  'name' => 'Enter your name',
  _ => 'Check this field',
};

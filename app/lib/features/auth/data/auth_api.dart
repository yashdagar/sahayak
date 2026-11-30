import 'package:dio/dio.dart';

import 'auth_models.dart';

abstract interface class AuthApi {
  Future<Session> signup({required String name, required String email, required String password});
  Future<Session> login({required String email, required String password});
  Future<Session> refresh(String refreshToken);
  Future<void> logout(String refreshToken);
  Future<Understood> understand({
    required String ask,
    required String question,
    required String heard,
    required String language,
    List<String> options = const [],
  });
  Future<String> sayEmail({required String email, required String language});
  Future<void> forgotPassword(String email);
  Future<Session> resetPassword({required String token, required String password});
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

  @override
  Future<Understood> understand({
    required String ask,
    required String question,
    required String heard,
    required String language,
    List<String> options = const [],
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/auth/understand',
        data: {
          'ask': ask,
          'question': question,
          'heard': heard,
          'language': language,
          if (options.isNotEmpty) 'options': options,
        },
      );
      return Understood.fromJson(response.data!);
    } on DioException catch (e) {
      throw toApiException(e);
    }
  }

  @override
  Future<String> sayEmail({required String email, required String language}) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/auth/say-email',
        data: {'email': email, 'language': language},
      );
      return response.data!['spoken'] as String;
    } on DioException catch (e) {
      throw toApiException(e);
    }
  }

  @override
  Future<void> forgotPassword(String email) async {
    try {
      await _dio.post<void>('/api/auth/forgot', data: {'email': email});
    } on DioException catch (e) {
      throw toApiException(e);
    }
  }

  @override
  Future<Session> resetPassword({required String token, required String password}) =>
      _session('/api/auth/reset', {'token': token, 'password': password});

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
  if (response == null) return const ApiException(ApiProblem.unreachable);
  final status = response.statusCode;
  final data = response.data;
  final fields = <String, FieldProblem>{};
  ({String en, String hi})? said;
  var problem = switch (status) {
    400 => ApiProblem.linkExpired,
    429 => ApiProblem.tooManyRequests,
    423 => ApiProblem.locked,
    401 => ApiProblem.wrongLogin,
    409 => ApiProblem.emailTaken,
    404 => ApiProblem.notFound,
    502 || 503 || 504 => ApiProblem.unreachable,
    _ => ApiProblem.unknown,
  };
  if (data is Map<String, dynamic>) {
    if (data['code'] == 'understanding_unavailable') problem = ApiProblem.understandingUnavailable;
    final (en, hi) = (data['detail'], data['detail_hi']);
    if (en is String && hi is String) said = (en: en, hi: hi);
    if (data['detail'] is List) {
      problem = ApiProblem.weakPassword;
      fields['password'] = FieldProblem.password;
    }
    final rawFields = data['fields'];
    if (rawFields is List) {
      for (final f in rawFields.whereType<Map<String, dynamic>>()) {
        final name = f['field'] as String? ?? '';
        if (name.isNotEmpty) fields[name] = _fieldProblem(name);
      }
      if (fields.isNotEmpty) problem = ApiProblem.invalidFields;
    }
  }
  return ApiException(problem, status: status, fieldErrors: fields, said: said);
}

FieldProblem _fieldProblem(String name) => switch (name) {
  'email' => FieldProblem.email,
  'name' => FieldProblem.name,
  'password' => FieldProblem.password,
  _ => FieldProblem.other,
};

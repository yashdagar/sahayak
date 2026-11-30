import 'dart:typed_data';

import 'package:dio/dio.dart';

import '../../../core/network/idempotency.dart';
import '../../auth/data/auth_api.dart';
import '../../auth/data/auth_models.dart';
import '../../conversation/data/conversation_models.dart';
import 'application_models.dart';

typedef OpenApplication = ({String conversationId, ApplicationForm? form});

abstract interface class ApplicationsApi {
  Future<OpenApplication?> current(String token);
  Future<List<ApplicationSummary>> mine(String token);
  Future<ApplicationForm> one(String token, String id);
  Future<TrackStatus> track(String token, String id);
  Future<Uint8List> document(String token, String id, DocumentKind kind);
  Future<GrievanceLetter> grievance(
    String token,
    String id,
    GrievanceCategory category,
    String note,
  );
  Future<Uint8List> grievanceDocument(
    String token,
    String id,
    GrievanceCategory category,
    String note,
  );
  Future<Uint8List> printable(String token, String conversationId);
  Future<ApplicationChange> start(String token, String conversationId, String schemeId);
  Future<ApplicationChange> fill(String token, String conversationId, Map<String, Object> values);
  Future<ApplicationChange> consent(String token, String conversationId, {required bool agree});
  Future<ApplicationChange> cancel(String token, String conversationId);
}

class HttpApplicationsApi implements ApplicationsApi {
  HttpApplicationsApi(String baseUrl, {String Function()? language})
    : _language = language ?? (() => 'hi'),
      _dio = Dio(
        BaseOptions(
          baseUrl: baseUrl,
          connectTimeout: const Duration(seconds: 10),
          receiveTimeout: const Duration(seconds: 30),
          contentType: Headers.jsonContentType,
        ),
      );

  final Dio _dio;
  final String Function() _language;

  Options _auth(String token) => Options(headers: {'Authorization': 'Bearer $token'});

  Options _keyed(String token) =>
      Options(headers: {'Authorization': 'Bearer $token', 'Idempotency-Key': newIdempotencyKey()});

  Future<T> _call<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on DioException catch (e) {
      throw toApiException(e);
    }
  }

  ApplicationChange _change(Map<String, dynamic> data) => ApplicationChange(
    ApplicationForm.fromJson(
      data['application'] as Map<String, dynamic>,
      id: data['id'] as String?,
    ),
    [
      for (final e in (data['events'] as List<dynamic>? ?? const []).cast<Map<String, dynamic>>())
        ConversationEvent.fromJson(e),
    ],
  );

  @override
  Future<OpenApplication?> current(String token) async {
    try {
      final data = await _call(
        () async => (await _dio.get<Map<String, dynamic>>(
          '/api/conversations/current',
          options: _auth(token),
        )).data!,
      );
      final conversation = data['conversation'] as Map<String, dynamic>;
      final application = data['application'] as Map<String, dynamic>?;
      return (
        conversationId: conversation['id'] as String,
        form: application == null ? null : ApplicationForm.fromJson(application),
      );
    } on ApiException catch (e) {
      if (e.problem == ApiProblem.notFound) return null;
      rethrow;
    }
  }

  @override
  Future<List<ApplicationSummary>> mine(String token) => _call(() async {
    final response = await _dio.get<List<dynamic>>('/api/applications', options: _auth(token));
    return [
      for (final a in (response.data ?? const []).cast<Map<String, dynamic>>())
        ApplicationSummary.fromJson(a),
    ];
  });

  @override
  Future<ApplicationForm> one(String token, String id) => _call(() async {
    final response = await _dio.get<Map<String, dynamic>>(
      '/api/applications/$id',
      options: _auth(token),
    );
    final data = response.data!;
    return ApplicationForm.fromJson(data['application'] as Map<String, dynamic>, id: id);
  });

  @override
  Future<TrackStatus> track(String token, String id) => _call(() async {
    final response = await _dio.get<Map<String, dynamic>>(
      '/api/applications/$id/status',
      options: _auth(token),
    );
    return TrackStatus.fromJson(response.data!);
  });

  @override
  Future<Uint8List> document(String token, String id, DocumentKind kind) => _call(() async {
    final response = await _dio.get<List<int>>(
      '/api/applications/$id/document',
      queryParameters: {'kind': kind.name, 'lang': _language()},
      options: _auth(token).copyWith(responseType: ResponseType.bytes),
    );
    final bytes = response.data;
    if (bytes == null || bytes.isEmpty) throw const ApiException(ApiProblem.unknown);
    return Uint8List.fromList(bytes);
  });

  @override
  Future<Uint8List> printable(String token, String conversationId) => _call(() async {
    final response = await _dio.get<List<int>>(
      '/api/conversations/$conversationId/application/printable',
      options: _auth(token).copyWith(responseType: ResponseType.bytes),
    );
    final bytes = response.data;
    if (bytes == null || bytes.isEmpty) throw const ApiException(ApiProblem.unknown);
    return Uint8List.fromList(bytes);
  });

  @override
  Future<GrievanceLetter> grievance(
    String token,
    String id,
    GrievanceCategory category,
    String note,
  ) => _call(() async {
    final response = await _dio.post<Map<String, dynamic>>(
      '/api/applications/$id/grievance',
      data: {'category': category.wire, 'note': note},
      options: _keyed(token),
    );
    return GrievanceLetter.fromJson(response.data!);
  });

  @override
  Future<Uint8List> grievanceDocument(
    String token,
    String id,
    GrievanceCategory category,
    String note,
  ) => _call(() async {
    final response = await _dio.post<List<int>>(
      '/api/applications/$id/grievance/letter',
      queryParameters: {'lang': _language()},
      data: {'category': category.wire, 'note': note},
      options: _keyed(token).copyWith(responseType: ResponseType.bytes),
    );
    final bytes = response.data;
    if (bytes == null || bytes.isEmpty) throw const ApiException(ApiProblem.unknown);
    return Uint8List.fromList(bytes);
  });

  Future<ApplicationChange> _post(String path, String token, Object body, {bool put = false}) =>
      _call(() async {
        final options = Options(
          headers: {'Authorization': 'Bearer $token', 'Idempotency-Key': newIdempotencyKey()},
        );
        final response = put
            ? await _dio.put<Map<String, dynamic>>(path, data: body, options: options)
            : await _dio.post<Map<String, dynamic>>(path, data: body, options: options);
        return _change(response.data!);
      });

  String _base(String conversationId) => '/api/conversations/$conversationId/application';

  @override
  Future<ApplicationChange> start(String token, String conversationId, String schemeId) =>
      _post(_base(conversationId), token, {'scheme_id': schemeId});

  @override
  Future<ApplicationChange> fill(String token, String conversationId, Map<String, Object> values) =>
      _post('${_base(conversationId)}/values', token, {'values': values}, put: true);

  @override
  Future<ApplicationChange> consent(String token, String conversationId, {required bool agree}) =>
      _post('${_base(conversationId)}/consent', token, {'agree': agree});

  @override
  Future<ApplicationChange> cancel(String token, String conversationId) =>
      _post('${_base(conversationId)}/cancel', token, const <String, Object>{});
}

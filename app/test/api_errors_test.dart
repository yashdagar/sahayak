import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/auth/data/auth_api.dart';
import 'package:sahayak/features/auth/data/auth_models.dart';

DioException answered(int status, [Object? body]) {
  final request = RequestOptions(path: '/api/x');
  return DioException(
    requestOptions: request,
    response: Response<Object?>(requestOptions: request, statusCode: status, data: body),
  );
}

void main() {
  test('no response at all means the server cannot be reached', () {
    final error = DioException(requestOptions: RequestOptions(path: '/api/x'));

    expect(toApiException(error).problem, ApiProblem.unreachable);
  });

  for (final status in [502, 503, 504]) {
    test('a $status from the proxy means the server cannot be reached', () {
      expect(toApiException(answered(status)).problem, ApiProblem.unreachable);
    });
  }

  test('a 503 that names the missing model key is reported as such', () {
    final error = answered(503, {'detail': 'LLM key not set', 'code': 'understanding_unavailable'});

    expect(toApiException(error).problem, ApiProblem.understandingUnavailable);
    expect(toApiException(error).isNetwork, isFalse);
  });

  test('field errors from the server point at the fields', () {
    final error = answered(422, {
      'detail': 'Invalid request.',
      'fields': [
        {'field': 'email', 'message': 'bad'},
      ],
    });

    final exception = toApiException(error);
    expect(exception.problem, ApiProblem.invalidFields);
    expect(exception.fieldErrors['email'], FieldProblem.email);
  });
}

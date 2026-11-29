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

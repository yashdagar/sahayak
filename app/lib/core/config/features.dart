import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'env.dart';

class ServerFeatures {
  const ServerFeatures({this.passwordReset = false});

  final bool passwordReset;
}

final serverFeaturesProvider = FutureProvider<ServerFeatures>((ref) async {
  final dio = Dio(BaseOptions(baseUrl: apiBaseUrl(), connectTimeout: const Duration(seconds: 10)));
  try {
    final response = await dio.get<Map<String, dynamic>>('/api/config');
    final features = response.data?['features'];
    return ServerFeatures(passwordReset: features is Map && features['password_reset'] == true);
  } on DioException {
    return const ServerFeatures();
  } finally {
    dio.close();
  }
});

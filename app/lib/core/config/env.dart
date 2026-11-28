import 'package:flutter/foundation.dart';

const _definedBaseUrl = String.fromEnvironment('API_BASE_URL');

String apiBaseUrl() {
  if (_definedBaseUrl.isNotEmpty) return _definedBaseUrl;
  if (kIsWeb) return Uri.base.origin;
  return defaultTargetPlatform == TargetPlatform.android
      ? 'http://10.0.2.2:8000'
      : 'http://localhost:8000';
}

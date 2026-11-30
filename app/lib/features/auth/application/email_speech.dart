import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/language/language.dart';
import 'auth_controller.dart';
import 'voice_signup.dart';

class EmailSpeech {
  EmailSpeech(this._ref);

  final Ref _ref;
  final _said = <String, String>{};

  Future<String> forSpeech(String email, AppLanguage language) async {
    final key = '${language.name}|$email';
    final known = _said[key];
    if (known != null) return known;
    try {
      final spoken = await _ref
          .read(authApiProvider)
          .sayEmail(email: email, language: language.name)
          .timeout(const Duration(seconds: 4));
      return _said[key] = spoken;
    } on Object {
      return spelledEmail(email);
    }
  }
}

final emailSpeechProvider = Provider<EmailSpeech>(EmailSpeech.new);

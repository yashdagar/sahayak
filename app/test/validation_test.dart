import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/auth/data/validation.dart';
import 'package:sahayak/l10n/app_localizations.dart';

final en = lookupAppLocalizations(const Locale('en'));

void main() {
  group('validateNewPassword', () {
    test('accepts a password that meets every rule', () {
      expect(validateNewPassword('Gaon2026pension', 'kamla@example.com', en), isNull);
    });

    test('rejects a common password', () {
      expect(validateNewPassword('password123', 'kamla@example.com', en), isNotNull);
    });

    test('rejects a password that contains the email name', () {
      expect(validateNewPassword('kamla2026x', 'kamla@example.com', en), isNotNull);
    });
  });
}

import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/auth/data/validation.dart';
import 'package:sahayak/l10n/app_localizations.dart';

final en = lookupAppLocalizations(const Locale('en'));

void main() {
  group('validateEmail', () {
    test('accepts a normal address', () {
      expect(validateEmail('kamla@example.com', en), isNull);
    });

    test('rejects an empty value', () {
      expect(validateEmail('  ', en), 'Enter your email');
    });

    test('rejects an address without a domain', () {
      expect(validateEmail('kamla@', en), isNotNull);
    });
  });

  group('validateNewPassword', () {
    test('accepts a password that meets every rule', () {
      expect(validateNewPassword('Gaon2026pension', 'kamla@example.com', en), isNull);
    });

    test('rejects a short password', () {
      expect(validateNewPassword('Ab1', 'kamla@example.com', en), 'At least 8 characters');
    });

    test('rejects a password without a number', () {
      expect(validateNewPassword('onlyletters', 'kamla@example.com', en), 'A letter and a number');
    });

    test('rejects a common password', () {
      expect(validateNewPassword('password123', 'kamla@example.com', en), isNotNull);
    });

    test('rejects a password that contains the email name', () {
      expect(validateNewPassword('kamla2026x', 'kamla@example.com', en), isNotNull);
    });
  });

  test('validateName requires a non-blank name', () {
    expect(validateName(' ', en), 'Enter your name');
    expect(validateName('Kamla Devi', en), isNull);
  });
}

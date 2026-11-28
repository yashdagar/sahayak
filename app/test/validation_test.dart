import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/auth/data/validation.dart';

void main() {
  group('validateEmail', () {
    test('accepts a normal address', () {
      expect(validateEmail('kamla@example.com'), isNull);
    });

    test('rejects an empty value', () {
      expect(validateEmail('  '), 'Enter your email');
    });

    test('rejects an address without a domain', () {
      expect(validateEmail('kamla@'), isNotNull);
    });
  });

  group('validateNewPassword', () {
    test('accepts a password that meets every rule', () {
      expect(validateNewPassword('Gaon2026pension', 'kamla@example.com'), isNull);
    });

    test('rejects a short password', () {
      expect(validateNewPassword('Ab1', 'kamla@example.com'), 'At least 8 characters');
    });

    test('rejects a password without a number', () {
      expect(validateNewPassword('onlyletters', 'kamla@example.com'), 'A letter and a number');
    });

    test('rejects a common password', () {
      expect(validateNewPassword('password123', 'kamla@example.com'), isNotNull);
    });

    test('rejects a password that contains the email name', () {
      expect(validateNewPassword('kamla2026x', 'kamla@example.com'), isNotNull);
    });
  });

  test('validateName requires a non-blank name', () {
    expect(validateName(' '), 'Enter your name');
    expect(validateName('Kamla Devi'), isNull);
  });
}

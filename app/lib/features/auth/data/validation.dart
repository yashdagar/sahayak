import '../../../l10n/app_localizations.dart';

enum PasswordRule { length, letterAndNumber, notCommon }

class PasswordCheck {
  const PasswordCheck(this.rule, this.met);

  final PasswordRule rule;
  final bool met;

  String label(AppLocalizations l) => switch (rule) {
    PasswordRule.length => l.ruleLength,
    PasswordRule.letterAndNumber => l.ruleLetterNumber,
    PasswordRule.notCommon => l.ruleNotCommon,
  };
}

const _common = {
  'password',
  'password1',
  'password123',
  '12345678',
  '123456789',
  '1234567890',
  'qwerty123',
  'iloveyou',
  'admin123',
  'welcome1',
  'abc12345',
  'india123',
  'sahayak123',
  'letmein1',
  '11111111',
  '00000000',
};

final _emailPattern = RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]{2,}$');

bool isEmail(String value) => _emailPattern.hasMatch(value);

List<PasswordCheck> passwordChecks(String password, String email) {
  final local = email.split('@').first.toLowerCase();
  return [
    PasswordCheck(PasswordRule.length, password.length >= 8),
    PasswordCheck(
      PasswordRule.letterAndNumber,
      RegExp('[A-Za-z]').hasMatch(password) && RegExp(r'\d').hasMatch(password),
    ),
    PasswordCheck(
      PasswordRule.notCommon,
      password.isNotEmpty &&
          !_common.contains(password.toLowerCase()) &&
          !(local.length >= 4 && password.toLowerCase().contains(local)),
    ),
  ];
}

String? validateName(String? value, AppLocalizations l) {
  final v = value?.trim() ?? '';
  if (v.isEmpty) return l.nameRequired;
  if (v.length > 80) return l.nameTooLong;
  return null;
}

String? validateEmail(String? value, AppLocalizations l) {
  final v = value?.trim() ?? '';
  if (v.isEmpty) return l.emailRequired;
  if (!isEmail(v)) return l.emailInvalid;
  return null;
}

String? validateLoginPassword(String? value, AppLocalizations l) {
  if ((value ?? '').isEmpty) return l.passwordRequired;
  return null;
}

String? validateNewPassword(String? value, String email, AppLocalizations l) {
  final v = value ?? '';
  if (v.isEmpty) return l.passwordChoose;
  if (v.length > 128) return l.passwordTooLong;
  final unmet = passwordChecks(v, email).where((c) => !c.met).toList();
  return unmet.isEmpty ? null : unmet.first.label(l);
}

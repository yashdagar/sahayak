class PasswordCheck {
  const PasswordCheck(this.label, this.met);

  final String label;
  final bool met;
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

List<PasswordCheck> passwordChecks(String password, String email) {
  final local = email.split('@').first.toLowerCase();
  return [
    PasswordCheck('At least 8 characters', password.length >= 8),
    PasswordCheck(
      'A letter and a number',
      RegExp('[A-Za-z]').hasMatch(password) && RegExp(r'\d').hasMatch(password),
    ),
    PasswordCheck(
      'Not a common password or your email name',
      password.isNotEmpty &&
          !_common.contains(password.toLowerCase()) &&
          !(local.length >= 4 && password.toLowerCase().contains(local)),
    ),
  ];
}

String? validateName(String? value) {
  final v = value?.trim() ?? '';
  if (v.isEmpty) return 'Enter your name';
  if (v.length > 80) return 'Use 80 characters or fewer';
  return null;
}

String? validateEmail(String? value) {
  final v = value?.trim() ?? '';
  if (v.isEmpty) return 'Enter your email';
  if (!_emailPattern.hasMatch(v)) return 'Enter a valid email, like name@example.com';
  return null;
}

String? validateLoginPassword(String? value) {
  if ((value ?? '').isEmpty) return 'Enter your password';
  return null;
}

String? validateNewPassword(String? value, String email) {
  final v = value ?? '';
  if (v.isEmpty) return 'Choose a password';
  if (v.length > 128) return 'Use 128 characters or fewer';
  final unmet = passwordChecks(v, email).where((c) => !c.met).toList();
  return unmet.isEmpty ? null : unmet.first.label;
}

class AppUser {
  const AppUser({required this.id, required this.name, required this.email});

  factory AppUser.fromJson(Map<String, dynamic> json) => AppUser(
    id: json['id'] as String,
    name: json['name'] as String,
    email: json['email'] as String,
  );

  final String id;
  final String name;
  final String email;

  String get firstName => name.trim().split(RegExp(r'\s+')).first;
}

class Session {
  const Session({required this.user, required this.accessToken, required this.refreshToken});

  factory Session.fromJson(Map<String, dynamic> json) => Session(
    user: AppUser.fromJson(json['user'] as Map<String, dynamic>),
    accessToken: json['access_token'] as String,
    refreshToken: json['refresh_token'] as String,
  );

  final AppUser user;
  final String accessToken;
  final String refreshToken;
}

class ApiException implements Exception {
  const ApiException(this.message, {this.status, this.fieldErrors = const {}});

  final String message;
  final int? status;
  final Map<String, String> fieldErrors;

  bool get isNetwork => status == null;

  @override
  String toString() => message;
}

import '../../../l10n/app_localizations.dart';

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

enum ApiProblem {
  unreachable,
  tooManyRequests,
  locked,
  wrongLogin,
  emailTaken,
  weakPassword,
  invalidFields,
  understandingUnavailable,
  notFound,
  linkExpired,
  unknown,
}

enum FieldProblem { email, name, password, other }

class ApiException implements Exception {
  const ApiException(this.problem, {this.status, this.fieldErrors = const {}, this.said});

  final ApiProblem problem;
  final int? status;
  final Map<String, FieldProblem> fieldErrors;
  final ({String en, String hi})? said;

  bool get isNetwork => problem == ApiProblem.unreachable;

  String message(AppLocalizations l) {
    final said = this.said;
    if (said != null) return l.localeName == 'hi' ? said.hi : said.en;
    return _message(l);
  }

  String _message(AppLocalizations l) => switch (problem) {
    ApiProblem.unreachable => l.errorUnreachable,
    ApiProblem.tooManyRequests => l.errorTooMany,
    ApiProblem.locked => l.errorLocked,
    ApiProblem.wrongLogin => l.errorWrongLogin,
    ApiProblem.emailTaken => l.errorEmailTaken,
    ApiProblem.weakPassword => l.errorWeakPassword,
    ApiProblem.invalidFields => l.errorFixFields,
    ApiProblem.understandingUnavailable => l.errorUnderstanding,
    ApiProblem.notFound => l.errorGeneric,
    ApiProblem.linkExpired => l.resetLinkExpired,
    ApiProblem.unknown => l.errorGeneric,
  };

  String? fieldMessage(String field, AppLocalizations l) => switch (fieldErrors[field]) {
    FieldProblem.email => l.emailInvalid,
    FieldProblem.name => l.nameRequired,
    FieldProblem.password => l.errorWeakPassword,
    FieldProblem.other => l.checkField,
    null => null,
  };

  @override
  String toString() => '$problem ($status)';
}

enum Reading { result, yes, no, repeat, unclear, offTopic }

class Understood {
  const Understood(this.reading, {this.result, this.fields = const {}});

  factory Understood.fromJson(Map<String, dynamic> json) => Understood(
    switch (json['type']) {
      'result' => Reading.result,
      'yes' => Reading.yes,
      'no' => Reading.no,
      'repeat' => Reading.repeat,
      'off_topic' => Reading.offTopic,
      _ => Reading.unclear,
    },
    result: json['result'] as String?,
    fields: {
      for (final MapEntry(:key, :value) in ((json['fields'] as Map?) ?? const {}).entries)
        if (value is String) key as String: value,
    },
  );

  final Reading reading;
  final String? result;
  final Map<String, String> fields;
}

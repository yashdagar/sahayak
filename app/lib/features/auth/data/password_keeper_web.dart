import 'dart:js_interop';
import 'dart:js_interop_unsafe';

import 'package:web/web.dart' as web;

import 'password_keeper.dart';
import 'password_keeper_none.dart';

PasswordKeeper passwordKeeper() =>
    globalContext.has('PasswordCredential') ? BrowserPasswordKeeper() : const NoPasswordKeeper();

extension type _PasswordCredential(JSObject _) implements JSObject {
  external String get id;
  external String get type;
  external String get password;
}

class BrowserPasswordKeeper implements PasswordKeeper {
  web.CredentialsContainer get _credentials => web.window.navigator.credentials;

  @override
  Future<bool> keep({required String email, required String password, required String name}) async {
    try {
      final data = web.PasswordCredentialData(
        id: email,
        password: password,
        name: name,
        origin: web.window.location.origin,
      );
      final credential = await _credentials
          .create(web.CredentialCreationOptions(password: data))
          .toDart;
      if (credential == null) return false;
      await _credentials.store(credential).toDart;
      return true;
    } on Object {
      return false;
    }
  }

  @override
  Future<SavedLogin?> saved() async {
    try {
      final found = await _credentials
          .get(web.CredentialRequestOptions(password: true, mediation: 'optional'))
          .toDart;
      if (found == null) return null;
      final credential = _PasswordCredential(found);
      if (credential.type != 'password' || credential.password.isEmpty) return null;
      return (email: credential.id, password: credential.password);
    } on Object {
      return null;
    }
  }
}

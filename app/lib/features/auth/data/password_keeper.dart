import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'password_keeper_none.dart'
    if (dart.library.js_interop) 'password_keeper_web.dart'
    as platform;

typedef SavedLogin = ({String email, String password});

abstract interface class PasswordKeeper {
  Future<bool> keep({required String email, required String password, required String name});

  Future<SavedLogin?> saved();
}

final passwordKeeperProvider = Provider<PasswordKeeper>((_) => platform.passwordKeeper());

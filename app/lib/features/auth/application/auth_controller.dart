import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/config/env.dart';
import '../../../core/connectivity/connectivity_controller.dart';
import '../../../core/network/session_store.dart';
import '../data/auth_api.dart';
import '../data/auth_models.dart';
import '../data/password_keeper.dart';

final authApiProvider = Provider<AuthApi>((ref) => HttpAuthApi(apiBaseUrl()));

final sessionStoreProvider = Provider<SessionStore>((ref) => SecureSessionStore());

final authControllerProvider = AsyncNotifierProvider<AuthController, Session?>(AuthController.new);

class AuthController extends AsyncNotifier<Session?> {
  AuthApi get _api => ref.read(authApiProvider);
  SessionStore get _store => ref.read(sessionStoreProvider);

  @override
  Future<Session?> build() async {
    final saved = await _store.readRefreshToken();
    if (saved == null) return null;
    while (true) {
      try {
        final session = await _api.refresh(saved);
        await _store.writeRefreshToken(session.refreshToken);
        return session;
      } on ApiException catch (e) {
        if (!e.isNetwork) {
          await _store.clear();
          return null;
        }
        ref.read(connectivityProvider.notifier).reportFailure();
        await _untilReachable();
      }
    }
  }

  Future<void> _untilReachable() {
    final reachable = Completer<void>();
    final subscription = ref.listen(connectivityProvider, (_, next) {
      final back = next.status == NetworkStatus.online || next.status == NetworkStatus.restored;
      if (back && !reachable.isCompleted) reachable.complete();
    });
    return reachable.future.whenComplete(subscription.close);
  }

  Future<void> login({
    required String email,
    required String password,
    bool remember = true,
  }) async {
    await _signIn(() => _api.login(email: email.trim(), password: password));
    if (remember) _remember(email, password);
  }

  Future<void> signup({
    required String name,
    required String email,
    required String password,
  }) async {
    await _signIn(() => _api.signup(name: name.trim(), email: email.trim(), password: password));
    _remember(email, password);
  }

  void _remember(String email, String password) {
    final name = state.value?.user.name ?? '';
    unawaited(
      ref.read(passwordKeeperProvider).keep(email: email.trim(), password: password, name: name),
    );
  }

  Future<void> resetPassword({required String token, required String password}) =>
      _signIn(() => _api.resetPassword(token: token, password: password));

  Future<Session?>? _refreshing;

  Future<Session?> refreshSession() =>
      _refreshing ??= _refresh().whenComplete(() => _refreshing = null);

  Future<Session?> _refresh() async {
    final current = state.value;
    if (current == null) return null;
    try {
      final session = await _api.refresh(current.refreshToken);
      await _store.writeRefreshToken(session.refreshToken);
      state = AsyncData(session);
      return session;
    } on ApiException catch (e) {
      if (e.isNetwork) rethrow;
      await _store.clear();
      state = const AsyncData(null);
      return null;
    }
  }

  Future<void> logout() async {
    final current = state.value;
    state = const AsyncData(null);
    await _store.clear();
    if (current != null) {
      try {
        await _api.logout(current.refreshToken);
      } on ApiException {
        return;
      }
    }
  }

  Future<void> _signIn(Future<Session> Function() call) async {
    final Session session;
    try {
      session = await call();
    } on ApiException catch (e) {
      if (e.isNetwork) ref.read(connectivityProvider.notifier).reportFailure();
      rethrow;
    }
    await _store.writeRefreshToken(session.refreshToken);
    state = AsyncData(session);
  }
}

Future<T> withSession<T>(Ref ref, Future<T> Function(String token) call) async {
  final auth = ref.read(authControllerProvider.notifier);
  final session =
      ref.read(authControllerProvider).value ?? await ref.read(authControllerProvider.future);
  if (session == null) throw const ApiException(ApiProblem.unknown, status: 401);
  try {
    return await call(session.accessToken);
  } on ApiException catch (e) {
    if (e.status != 401) rethrow;
    final fresh = await auth.refreshSession();
    if (fresh == null) rethrow;
    return call(fresh.accessToken);
  }
}

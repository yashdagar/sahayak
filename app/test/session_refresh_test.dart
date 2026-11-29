import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/network/session_store.dart';
import 'package:sahayak/features/auth/application/auth_controller.dart';

import 'helpers.dart';

void main() {
  test('two refreshes at the same time keep the person signed in', () async {
    final api = FakeAuthApi()..validRefresh['saved'] = kamla;
    final store = MemorySessionStore();
    await store.writeRefreshToken('saved');
    final container = ProviderContainer(
      overrides: [
        authApiProvider.overrideWithValue(api),
        sessionStoreProvider.overrideWithValue(store),
      ],
    );
    addTearDown(container.dispose);
    await container.read(authControllerProvider.future);
    final auth = container.read(authControllerProvider.notifier);

    final both = await Future.wait([auth.refreshSession(), auth.refreshSession()]);

    expect(both, everyElement(isNotNull));
    expect(container.read(authControllerProvider).value, isNotNull);
  });
}

import 'package:fake_async/fake_async.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/connectivity/connectivity_controller.dart';

import 'helpers.dart';

(ProviderContainer, FakeHealthProbe) start(FakeAsync async, {Duration? result}) {
  final probe = FakeHealthProbe(result);
  final container = ProviderContainer(overrides: [healthProbeProvider.overrideWithValue(probe)]);
  container.listen(connectivityProvider, (_, _) {});
  async.flushMicrotasks();
  async.elapse(Duration.zero);
  return (container, probe);
}

NetworkStatus statusOf(ProviderContainer c) => c.read(connectivityProvider).status;

void main() {
  test('starts online and checks the server straight away', () {
    fakeAsync((async) {
      final (container, probe) = start(async, result: const Duration(milliseconds: 40));

      expect(statusOf(container), NetworkStatus.online);
      expect(probe.calls, 1);
      container.dispose();
    });
  });

  test('a failed check marks the app offline', () {
    fakeAsync((async) {
      final (container, _) = start(async);

      expect(statusOf(container), NetworkStatus.offline);
      container.dispose();
    });
  });

  test('while offline it checks again every 5 seconds', () {
    fakeAsync((async) {
      final (container, probe) = start(async);

      async.elapse(const Duration(seconds: 15));

      expect(probe.calls, 4);
      container.dispose();
    });
  });

  test('while online it checks only every 30 seconds', () {
    fakeAsync((async) {
      final (container, probe) = start(async, result: const Duration(milliseconds: 40));

      async.elapse(const Duration(seconds: 29));
      final before = probe.calls;
      async.elapse(const Duration(seconds: 1));

      expect(before, 1);
      expect(probe.calls, 2);
      container.dispose();
    });
  });

  test('coming back online shows restored, then settles to online', () {
    fakeAsync((async) {
      final (container, probe) = start(async);
      probe.result = const Duration(milliseconds: 40);

      async.elapse(const Duration(seconds: 5));
      final restored = statusOf(container);
      async.elapse(const Duration(seconds: 3));

      expect(restored, NetworkStatus.restored);
      expect(statusOf(container), NetworkStatus.online);
      container.dispose();
    });
  });

  test('a slow server is reported as a degraded network', () {
    fakeAsync((async) {
      final (container, _) = start(async, result: const Duration(seconds: 4));

      expect(statusOf(container), NetworkStatus.degraded);
      container.dispose();
    });
  });

  test('a failed request elsewhere marks the app offline immediately', () {
    fakeAsync((async) {
      final (container, probe) = start(async, result: const Duration(milliseconds: 40));
      probe.result = null;

      container.read(connectivityProvider.notifier).reportFailure();
      final status = statusOf(container);
      async.elapse(const Duration(seconds: 5));

      expect(status, NetworkStatus.offline);
      expect(probe.calls, 2);
      container.dispose();
    });
  });

  test('try again checks right away instead of waiting for the next poll', () {
    fakeAsync((async) {
      final (container, probe) = start(async);
      probe.result = const Duration(milliseconds: 40);

      container.read(connectivityProvider.notifier).checkNow();
      async.flushMicrotasks();

      expect(statusOf(container), NetworkStatus.restored);
      expect(probe.calls, 2);
      container.dispose();
    });
  });
}

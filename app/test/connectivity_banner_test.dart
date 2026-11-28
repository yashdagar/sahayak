import 'package:flutter_test/flutter_test.dart';

import 'package:sahayak/core/connectivity/connectivity_banner.dart';

import 'helpers.dart';

void main() {
  testWidgets('nothing blocks the app while the server answers', (tester) async {
    await pumpApp(tester);

    expect(find.text('Connecting to Sahayak'), findsNothing);
  });

  testWidgets('an unreachable server blocks the whole app with a try again button', (tester) async {
    await pumpApp(tester, probe: FakeHealthProbe(null));

    expect(find.text('Connecting to Sahayak'), findsOneWidget);
    expect(find.textContaining('We check again every 5 seconds'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
    expect(find.byType(ServerUnreachable).hitTestable(), findsOneWidget);
  });

  testWidgets('the welcome buttons cannot be pressed while the server is unreachable', (
    tester,
  ) async {
    await pumpApp(tester, probe: FakeHealthProbe(null));

    expect(find.text('Create account').hitTestable(), findsNothing);
  });

  testWidgets('try again tells the user the internet is back, then hides', (tester) async {
    final probe = FakeHealthProbe(null);
    await pumpApp(tester, probe: probe);
    probe.result = const Duration(milliseconds: 40);

    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    final restored = find.text('Back online').evaluate().length;
    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();

    expect(restored, 1);
    expect(find.text('Back online'), findsNothing);
  });

  testWidgets('a slow server shows a slow network notice', (tester) async {
    await pumpApp(tester, probe: FakeHealthProbe(const Duration(seconds: 4)));

    expect(find.text('Slow network'), findsOneWidget);
  });
}

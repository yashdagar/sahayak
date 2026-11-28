import 'package:flutter_test/flutter_test.dart';

import 'helpers.dart';

void main() {
  testWidgets('no banner is shown while the internet works', (tester) async {
    await pumpApp(tester);

    expect(find.text('No internet'), findsNothing);
  });

  testWidgets('losing the internet shows a clear banner with a try again button', (tester) async {
    await pumpApp(tester, probe: FakeHealthProbe(null));

    expect(find.text('No internet'), findsOneWidget);
    expect(find.text('We will carry on as soon as you are back online.'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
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

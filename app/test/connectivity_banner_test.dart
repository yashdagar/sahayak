import 'package:flutter_test/flutter_test.dart';

import 'package:sahayak/core/connectivity/connectivity_banner.dart';

import 'helpers.dart';

void main() {
  testWidgets('an unreachable server blocks the whole app with a try again button', (tester) async {
    await pumpApp(tester, probe: FakeHealthProbe(null));

    expect(find.text('Connecting to Sahayak'), findsOneWidget);
    expect(find.textContaining('Nothing you said is lost'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
    expect(find.byType(ServerUnreachable).hitTestable(), findsOneWidget);
  });
}

import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/network/session_store.dart';
import 'package:sahayak/features/voice/data/microphone.dart';
import 'package:sahayak/features/voice/presentation/voice_copy.dart';
import 'package:sahayak/features/voice/presentation/voice_panel.dart';

import 'fake_microphone.dart';
import 'helpers.dart';

Future<void> openHome(WidgetTester tester, FakeMicrophone mic) async {
  final api = FakeAuthApi();
  api.validRefresh['saved'] = kamla;
  final store = MemorySessionStore();
  await store.writeRefreshToken('saved');
  await pumpApp(tester, api: api, store: store, mic: mic);
}

Future<TestGesture> holdButton(WidgetTester tester) async {
  final button = find.byType(HoldToSpeakButton);
  await tester.ensureVisible(button);
  await tester.pumpAndSettle();
  final gesture = await tester.startGesture(tester.getCenter(button));
  await tester.pump(const Duration(milliseconds: 50));
  return gesture;
}

void main() {
  testWidgets('home asks for the microphone before using it', (tester) async {
    final mic = FakeMicrophone(granted: false);
    await openHome(tester, mic);

    expect(find.text('Sahayak needs your microphone to hear you'), findsOneWidget);
    expect(mic.permissionRequests, 0);

    await tester.ensureVisible(find.text('Allow microphone'));
    await tester.tap(find.text('Allow microphone'));
    await tester.pumpAndSettle();

    expect(mic.permissionRequests, 1);
    expect(find.text('Hold the button and speak'), findsOneWidget);
  });

  testWidgets('a refused microphone offers to try again', (tester) async {
    final mic = FakeMicrophone(granted: false, grantOnRequest: false);
    await openHome(tester, mic);

    await tester.ensureVisible(find.text('Allow microphone'));
    await tester.tap(find.text('Allow microphone'));
    await tester.pumpAndSettle();

    expect(find.text('The microphone was not allowed'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
  });

  testWidgets('holding the button shows listening and the voice wave', (tester) async {
    final mic = FakeMicrophone();
    await openHome(tester, mic);

    final gesture = await holdButton(tester);
    mic.speak();
    await tester.pump(const Duration(milliseconds: 300));

    expect(find.text('Listening'), findsOneWidget);
    expect(find.text('Release to send'), findsOneWidget);
    expect(find.byKey(const ValueKey('voice-wave')), findsOneWidget);

    await tester.pump(const Duration(seconds: 1));
    await gesture.up();
    await tester.pump(const Duration(milliseconds: 500));

    expect(find.text('Got your voice'), findsOneWidget);
    expect(mic.stops, 1);
  });

  testWidgets('a call during speaking says the voice was cut off by the call', (tester) async {
    final mic = FakeMicrophone();
    await openHome(tester, mic);

    final gesture = await holdButton(tester);
    mic.speak();
    await tester.pump(const Duration(seconds: 1));
    mic.end(CaptureEnd.phoneCall);
    await tester.pump(const Duration(milliseconds: 500));
    await gesture.up();
    await tester.pumpAndSettle();

    expect(find.text(callCutMessage), findsOneWidget);
    expect(find.text('That looks like your voice got cut off due to the call.'), findsOneWidget);
    expect(find.byKey(const ValueKey('voice-wave')), findsNothing);
    expect(mic.stops, 0);
  });

  testWidgets('a quick tap explains that the button must be held', (tester) async {
    final mic = FakeMicrophone();
    await openHome(tester, mic);

    final gesture = await holdButton(tester);
    await gesture.up();
    await tester.pumpAndSettle();

    expect(find.text('Keep holding the button while you speak'), findsOneWidget);
  });

  testWidgets('silence while holding says nothing was heard', (tester) async {
    final mic = FakeMicrophone();
    await openHome(tester, mic);

    final gesture = await holdButton(tester);
    await tester.pump(const Duration(seconds: 9));
    await gesture.up();
    await tester.pumpAndSettle();

    expect(find.text('I could not hear anything'), findsOneWidget);
  });
}

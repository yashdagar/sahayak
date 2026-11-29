import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/network/session_store.dart';
import 'package:sahayak/features/voice/presentation/voice_panel.dart';

import 'fake_microphone.dart';
import 'helpers.dart';

Future<void> settle(WidgetTester tester) async {
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 200));
  }
}

Future<void> say(WidgetTester tester, FakeMicrophone mic, String words) async {
  mic.hear(words);
  await tester.pump(const Duration(seconds: 2));
  await settle(tester);
}

Future<void> tapMic(WidgetTester tester) async {
  final button = find.byType(TalkButton);
  await tester.ensureVisible(button);
  await tester.tap(button);
  await tester.pump(const Duration(milliseconds: 50));
}

void main() {
  testWidgets('saying the name of a button on screen presses it', (tester) async {
    final api = FakeAuthApi()..validRefresh['saved'] = kamla;
    final store = MemorySessionStore();
    await store.writeRefreshToken('saved');
    final mic = FakeMicrophone();
    await pumpApp(tester, api: api, store: store, mic: mic);

    await tapMic(tester);
    await say(tester, mic, 'log out karo');
    await tester.pumpAndSettle();

    expect(find.text('Speak. We fill the form.'), findsOneWidget);
    expect(api.loggedOut, isNotEmpty);
  });
}

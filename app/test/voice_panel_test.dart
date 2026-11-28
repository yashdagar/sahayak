import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/network/session_store.dart';
import 'package:sahayak/features/voice/data/microphone.dart';
import 'package:sahayak/features/voice/presentation/voice_panel.dart';

import 'fake_conversation.dart';
import 'fake_microphone.dart';
import 'helpers.dart';

Future<void> openHome(
  WidgetTester tester,
  FakeMicrophone mic, {
  FakeConversationApi? conversations,
}) async {
  final api = FakeAuthApi();
  api.validRefresh['saved'] = kamla;
  final store = MemorySessionStore();
  await store.writeRefreshToken('saved');
  await pumpApp(tester, api: api, store: store, mic: mic, conversations: conversations);
}

Future<void> tapButton(WidgetTester tester) async {
  final button = find.byType(TalkButton);
  await tester.ensureVisible(button);
  await tester.pumpAndSettle();
  await tester.tap(button);
  await tester.pump(const Duration(milliseconds: 50));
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
    expect(find.text('Sahayak needs your microphone to hear you'), findsNothing);
    expect(find.text('Tap to speak'), findsOneWidget);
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

  testWidgets('speaking shows the words live, sends them, and listens again after the reply', (
    tester,
  ) async {
    final mic = FakeMicrophone();
    final conversations = FakeConversationApi();
    await openHome(tester, mic, conversations: conversations);

    await tapButton(tester);
    expect(find.text('Listening. Tap when done'), findsOneWidget);
    expect(find.byKey(const ValueKey('voice-wave')), findsOneWidget);

    mic.hear('main 64 saal ki hoon');
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('main 64 saal ki hoon'), findsOneWidget);

    await tester.pump(const Duration(seconds: 2));
    await tester.pump(const Duration(milliseconds: 500));
    await tester.pump(const Duration(milliseconds: 500));

    expect(conversations.turns, ['main 64 saal ki hoon']);
    expect(find.text('I understood: main 64 saal ki hoon. Is that right?'), findsOneWidget);
    expect(find.text('Listening. Tap when done'), findsOneWidget);
  });

  testWidgets('a call during speaking says the voice was cut off by the call', (tester) async {
    final mic = FakeMicrophone();
    await openHome(tester, mic);

    await tapButton(tester);
    mic.speak();
    await tester.pump(const Duration(seconds: 1));
    mic.end(CaptureEnd.phoneCall);
    await tester.pumpAndSettle();

    expect(find.text('That looks like your voice got cut off due to the call.'), findsOneWidget);
    expect(find.byKey(const ValueKey('voice-wave')), findsNothing);
    expect(mic.stops, 0);
  });

  testWidgets('tapping while listening sends what was said straight away', (tester) async {
    final mic = FakeMicrophone();
    final conversations = FakeConversationApi();
    await openHome(tester, mic, conversations: conversations);

    await tapButton(tester);
    mic.hear('64 saal');
    await tester.pump(const Duration(milliseconds: 300));
    await tapButton(tester);
    await tester.pump(const Duration(milliseconds: 500));

    expect(conversations.turns, ['64 saal']);
  });
}

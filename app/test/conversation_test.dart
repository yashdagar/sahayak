import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/conversation/data/document_picker.dart';
import 'package:sahayak/core/language/language.dart';
import 'package:sahayak/core/network/session_store.dart';
import 'package:sahayak/features/conversation/data/conversation_models.dart';

import 'fake_conversation.dart';
import 'fake_microphone.dart';
import 'helpers.dart';

Future<void> settle(WidgetTester tester) async {
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 200));
  }
}

Future<(FakeAuthApi, FakeConversationApi, FakeSpeaker, FakeHealthProbe)> openChat(
  WidgetTester tester, {
  FakeConversationApi? conversations,
  FakeSpeaker? speaker,
  FakeMicrophone? mic,
  AppLanguage language = AppLanguage.en,
  List<Override> overrides = const [],
  DocumentPicker? picker,
}) async {
  final api = FakeAuthApi();
  api.validRefresh['saved'] = kamla;
  final store = MemorySessionStore();
  await store.writeRefreshToken('saved');
  final chat = conversations ?? FakeConversationApi();
  final voice = speaker ?? FakeSpeaker();
  final probe = FakeHealthProbe();
  await pumpApp(
    tester,
    api: api,
    store: store,
    mic: mic,
    conversations: chat,
    speaker: voice,
    probe: probe,
    language: language,
    overrides: overrides,
    picker: picker,
  );
  await settle(tester);
  return (api, chat, voice, probe);
}

Future<void> typeAnswer(WidgetTester tester, String text) async {
  final field = find.byType(EditableText).last;
  await tester.ensureVisible(field);
  await tester.enterText(field, text);
  await tester.testTextInput.receiveAction(TextInputAction.send);
  await settle(tester);
}

void main() {
  testWidgets('a first visit starts a conversation and speaks the greeting', (tester) async {
    final (_, chat, speaker, _) = await openChat(tester);

    expect(chat.currents, 1);
    expect(chat.starts, 1);
    expect(find.text(greetingEn), findsOneWidget);
    expect(speaker.spoken, [greetingEn]);
    expect(speaker.languages, ['en-IN']);
  });

  testWidgets('an open conversation is resumed instead of starting over, and not re-spoken', (
    tester,
  ) async {
    final chat = FakeConversationApi()
      ..resumable = const ConversationPage(
        id: 'c9',
        phase: 'asking',
        events: [
          ConversationEvent(
            seq: 4,
            type: 'agent.speaking',
            payload: {'hi': 'आपकी सालाना आय कितनी है?', 'en': 'What is your yearly income?'},
          ),
        ],
      );
    final (_, _, speaker, _) = await openChat(tester, conversations: chat);

    expect(chat.starts, 0);
    expect(find.text('What is your yearly income?'), findsOneWidget);
    expect(speaker.spoken, isEmpty);
  });

  testWidgets('every turn carries its own idempotency key', (tester) async {
    final (_, chat, _, _) = await openChat(tester);

    await typeAnswer(tester, '64 saal');
    await typeAnswer(tester, 'haan');

    expect(chat.keys.toSet(), hasLength(3));
    expect(chat.keys.every((k) => RegExp(r'^[0-9a-f]{32}$').hasMatch(k)), isTrue);
  });

  testWidgets('losing the server mid-turn blocks the app, then sends the same turn once', (
    tester,
  ) async {
    final (_, chat, _, probe) = await openChat(tester);
    chat.offline = true;
    probe.result = null;

    await typeAnswer(tester, '64 saal');

    expect(find.text('Connecting to Sahayak'), findsOneWidget);
    expect(chat.turns, isEmpty);

    chat.offline = false;
    probe.result = const Duration(milliseconds: 40);
    await tester.tap(find.text('Try again'));
    await settle(tester);

    expect(chat.turns, ['64 saal']);
    expect(find.text('Connecting to Sahayak'), findsNothing);
    expect(find.text('I understood: 64 saal. Is that right?'), findsOneWidget);
  });

  testWidgets('a turn the server got before the connection dropped is not applied twice', (
    tester,
  ) async {
    final (_, chat, _, probe) = await openChat(tester);
    chat.loseResponse = true;
    probe.result = null;

    await typeAnswer(tester, '64 saal');
    probe.result = const Duration(milliseconds: 40);
    await tester.tap(find.text('Try again'));
    await settle(tester);

    expect(chat.turns, ['64 saal']);
    expect(chat.keys[1], chat.keys[2]);
    expect(find.text('I understood: 64 saal. Is that right?'), findsOneWidget);
  });

  testWidgets('an expired sign-in is refreshed and the turn goes through', (tester) async {
    final (_, chat, _, _) = await openChat(tester);
    chat.expiredCalls = 1;

    await typeAnswer(tester, '64 saal');

    expect(chat.turns, ['64 saal']);
    expect(find.text('I understood: 64 saal. Is that right?'), findsOneWidget);
  });
}

import 'dart:async';

import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/language/language.dart';
import 'package:sahayak/core/network/session_store.dart';
import 'package:sahayak/features/auth/data/auth_models.dart';
import 'package:sahayak/features/conversation/data/conversation_models.dart';
import 'package:sahayak/features/voice/presentation/voice_panel.dart';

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

Map<String, dynamic> scheme(String id, String status, {List<String> docs = const []}) => {
  'scheme_id': id,
  'name_en': id,
  'name_hi': 'योजना $id',
  'status': status,
  'failed': <Map<String, dynamic>>[],
  'missing': [
    for (final d in docs) {'field': 'x', 'document_en': d, 'document_hi': 'खतौनी'},
  ],
  'source_url': 'https://www.myscheme.gov.in/schemes/$id',
  'benefit_en': 'Monthly pension',
  'benefit_hi': 'हर महीने पेंशन',
  'choose_one_of': <String>[],
};

void main() {
  testWidgets('a first visit starts a conversation and speaks the greeting', (tester) async {
    final (_, chat, speaker, _) = await openChat(tester);

    expect(chat.currents, 1);
    expect(chat.starts, 1);
    expect(find.text(greetingEn), findsOneWidget);
    expect(speaker.spoken, [greetingEn]);
    expect(speaker.languages, ['en-IN']);
  });

  testWidgets('in Hindi the greeting is shown and spoken in Hindi', (tester) async {
    final (_, _, speaker, _) = await openChat(tester, language: AppLanguage.hi);

    expect(find.text(greetingHi), findsOneWidget);
    expect(speaker.spoken, [greetingHi]);
    expect(speaker.languages, ['hi-IN']);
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

  testWidgets('a typed answer is shown, sent, and read back', (tester) async {
    final (_, chat, speaker, _) = await openChat(tester);

    await typeAnswer(tester, 'main 64 saal ki hoon');

    expect(chat.turns, ['main 64 saal ki hoon']);
    expect(find.text('main 64 saal ki hoon'), findsOneWidget);
    expect(find.text('I understood: main 64 saal ki hoon. Is that right?'), findsOneWidget);
    expect(speaker.spoken.last, 'I understood: main 64 saal ki hoon. Is that right?');
  });

  testWidgets('every turn carries its own idempotency key', (tester) async {
    final (_, chat, _, _) = await openChat(tester);

    await typeAnswer(tester, '64 saal');
    await typeAnswer(tester, 'haan');

    expect(chat.keys.toSet(), hasLength(3));
    expect(chat.keys.every((k) => RegExp(r'^[0-9a-f]{32}$').hasMatch(k)), isTrue);
  });

  testWidgets('facts waiting for a yes are listed as understood', (tester) async {
    await openChat(tester);

    await typeAnswer(tester, '64 saal');

    expect(find.text('What Sahayak understood'), findsOneWidget);
    expect(find.text('Age'), findsOneWidget);
    expect(find.text('64'), findsOneWidget);
  });

  for (final (language, label, shown) in [
    (AppLanguage.en, 'Name', 'Kamla Devi'),
    (AppLanguage.hi, 'नाम', 'कमला देवी'),
  ]) {
    testWidgets('a name being read back is shown in ${language.name} script', (tester) async {
      final chat = FakeConversationApi()
        ..reply = (_) => [
          (
            'profile.updated',
            {
              'profile': <String, dynamic>{},
              'pending': {
                'name': {'hi': 'कमला देवी', 'en': 'Kamla Devi'},
              },
              'unknown': <String>[],
            },
          ),
        ];
      await openChat(tester, conversations: chat, language: language);

      await typeAnswer(tester, 'mera naam kamla devi hai');

      expect(find.text(label), findsOneWidget);
      expect(find.text(shown), findsOneWidget);
    });
  }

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

  testWidgets('an answer the server cannot understand is apologised for aloud, not in text', (
    tester,
  ) async {
    final (_, chat, speaker, _) = await openChat(tester);
    chat.failNext = const ApiException(ApiProblem.understandingUnavailable, status: 503);

    await typeAnswer(tester, '64 saal');

    expect(speaker.spoken.last, 'Sorry, I did not catch that. Please say it again.');
    expect(find.textContaining('key'), findsNothing);
    expect(find.textContaining('server'), findsNothing);
  });

  testWidgets('an expired sign-in is refreshed and the turn goes through', (tester) async {
    final (_, chat, _, _) = await openChat(tester);
    chat.expiredCalls = 1;

    await typeAnswer(tester, '64 saal');

    expect(chat.turns, ['64 saal']);
    expect(find.text('I understood: 64 saal. Is that right?'), findsOneWidget);
  });

  testWidgets('holding the button while Sahayak speaks stops the speech', (tester) async {
    final speaker = FakeSpeaker();
    await openChat(tester, speaker: speaker);
    speaker.hold = Completer();
    await typeAnswer(tester, '64 saal');

    final button = find.byType(TalkButton);
    await tester.ensureVisible(button);
    final gesture = await tester.startGesture(tester.getCenter(button));
    await tester.pump(const Duration(milliseconds: 100));

    expect(speaker.stops, greaterThan(0));
    await gesture.up();
    await settle(tester);
  });

  testWidgets('a voice that cannot be played still shows the words', (tester) async {
    await openChat(tester, speaker: FakeSpeaker()..fail = true);

    expect(find.text(greetingEn), findsOneWidget);
  });

  testWidgets('the result shows a card per scheme and the user can start again', (tester) async {
    final chat = FakeConversationApi()
      ..reply = (_) => [
        (
          'eligibility.result',
          {
            'results': [
              scheme('up_widow_pension', 'eligible'),
              scheme('pm_kisan', 'missing_proof', docs: ['land record (khatauni)']),
              scheme('up_old_age_pension', 'not_eligible'),
            ],
            'closest_scheme_id': null,
          },
        ),
        ('agent.speaking', says('आप योग्य हैं।', 'You qualify.', kind: 'result')),
      ];
    await openChat(tester, conversations: chat);
    chat.phase = 'done';

    await typeAnswer(tester, 'haan');

    tester.view.physicalSize = const Size(1170, 9000);
    await settle(tester);

    expect(find.text('You qualify'), findsOneWidget);
    expect(find.text('Document needed'), findsOneWidget);
    expect(find.text('land record (khatauni)'), findsOneWidget);
    expect(find.text('Not eligible'), findsOneWidget);

    chat.phase = 'asking';
    await tester.ensureVisible(find.text('Start again'));
    await tester.tap(find.text('Start again'));
    await settle(tester);

    expect(chat.starts, 2);
    expect(find.text('You qualify'), findsNothing);
  });
}

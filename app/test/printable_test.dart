import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/applications/application/application_controller.dart';
import 'package:sahayak/features/conversation/data/conversation_models.dart';
import 'package:sahayak/features/conversation/presentation/conversation_view.dart';

import 'conversation_test.dart';
import 'fake_conversation.dart';

FakeConversationApi withFallback() => FakeConversationApi()
  ..resumable = const ConversationPage(
    id: 'c9',
    phase: 'asking',
    events: [
      ConversationEvent(
        seq: 3,
        type: 'form.fallback',
        payload: {'reason_en': 'x', 'reason_hi': 'x', 'printable_url': '/p'},
      ),
      ConversationEvent(
        seq: 4,
        type: 'agent.speaking',
        payload: {'hi': 'फिर कोशिश?', 'en': 'Shall I try again?', 'kind': 'question'},
      ),
    ],
  );

void main() {
  testWidgets('when the portal cannot be reached the printed form can be downloaded', (
    tester,
  ) async {
    final saved = <String>[];
    await openChat(
      tester,
      conversations: withFallback(),
      overrides: [
        canSaveFileProvider.overrideWithValue(true),
        printableDownloaderProvider.overrideWithValue((id) async {
          saved.add(id);
          return true;
        }),
      ],
    );

    expect(find.text('Download the printed form'), findsOneWidget);

    await tester.tap(find.text('Download the printed form'));
    await tester.pump();

    expect(saved, ['c9']);
  });

  test('the name question moves to typing after two asks, the others after three', () {
    ChatLine ask(String field) => ChatLine(who: Who.agent, text: 'q', field: field);

    expect(typeSuggested([ask('name'), ask('name')]), isTrue);
    expect(typeSuggested([ask('age'), ask('age')]), isFalse);
    expect(typeSuggested([ask('age'), ask('age'), ask('age')]), isTrue);
  });

  testWidgets('a failed save of the printed form says so', (tester) async {
    await openChat(
      tester,
      conversations: withFallback(),
      overrides: [
        canSaveFileProvider.overrideWithValue(true),
        printableDownloaderProvider.overrideWithValue((id) async => false),
      ],
    );

    await tester.tap(find.text('Download the printed form'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Could not save the file'), findsOneWidget);
  });

  testWidgets('where files cannot be saved there is no printed form card', (tester) async {
    await openChat(
      tester,
      conversations: withFallback(),
      overrides: [canSaveFileProvider.overrideWithValue(false)],
    );

    expect(find.text('Download the printed form'), findsNothing);
  });

  testWidgets('cancelling the form removes the printed form card', (tester) async {
    final conversations = FakeConversationApi()
      ..resumable = const ConversationPage(
        id: 'c9',
        phase: 'asking',
        events: [
          ConversationEvent(
            seq: 3,
            type: 'form.fallback',
            payload: {'reason_en': 'x', 'reason_hi': 'x', 'printable_url': '/p'},
          ),
          ConversationEvent(seq: 4, type: 'form.cancelled', payload: {}),
          ConversationEvent(
            seq: 5,
            type: 'agent.speaking',
            payload: {'hi': 'ठीक है', 'en': 'Okay', 'kind': 'question'},
          ),
        ],
      );
    await openChat(
      tester,
      conversations: conversations,
      overrides: [canSaveFileProvider.overrideWithValue(true)],
    );

    expect(find.text('Download the printed form'), findsNothing);
  });
}

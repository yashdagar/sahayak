import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/voice/application/voice_controller.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'conversation_test.dart' show openChat, settle, typeAnswer;
import 'fake_conversation.dart';

List<(String, Map<String, dynamic>)> asks(String en, {required String field}) => [
  ('agent.speaking', says('प्रश्न', en, field: field)),
];

void main() {
  testWidgets('only the question being asked now is on screen', (tester) async {
    final chat = FakeConversationApi()
      ..reply = (_) => asks('Are you a woman or a man?', field: 'gender');
    await openChat(tester, conversations: chat);

    await typeAnswer(tester, 'kamla devi');

    expect(find.text('Are you a woman or a man?'), findsOneWidget);
    expect(find.text(greetingEn), findsNothing);
  });

  testWidgets('what the person said is shown under the question', (tester) async {
    await openChat(tester);

    await typeAnswer(tester, 'main 64 saal ki hoon');

    expect(find.text('You said'), findsOneWidget);
    expect(find.text('main 64 saal ki hoon'), findsOneWidget);
  });

  testWidgets('a read back can be confirmed with a tap on Yes', (tester) async {
    final (_, chat, _, _) = await openChat(tester);
    await typeAnswer(tester, '64 saal');

    await tester.tap(find.widgetWithText(FilledButton, 'Yes'));
    await settle(tester);

    expect(chat.turns, ['64 saal', 'Yes']);
  });

  testWidgets('a read back can be rejected with a tap on No', (tester) async {
    final (_, chat, _, _) = await openChat(tester);
    await typeAnswer(tester, '64 saal');

    await tester.tap(find.widgetWithText(OutlinedButton, 'No'));
    await settle(tester);

    expect(chat.turns.last, 'No');
  });

  for (final (field, question, answers) in [
    ('gender', 'Are you a woman or a man?', ['Woman', 'Man']),
    ('area', 'Do you live in a village or a town?', ['Village', 'Town']),
    ('area_type', 'Do you live in a village or a town?', ['Village', 'Town']),
    ('other_pension', 'Do you get any government pension now?', ['Yes', 'No']),
  ]) {
    testWidgets('the $field question offers ${answers.join(' and ')} to tap', (tester) async {
      final chat = FakeConversationApi()..reply = (_) => asks(question, field: field);
      await openChat(tester, conversations: chat);
      await typeAnswer(tester, 'kamla devi');

      await tester.tap(find.text(answers.first));
      await settle(tester);

      expect(find.text(answers.last), findsOneWidget);
      expect(chat.turns.last, answers.first);
    });
  }

  testWidgets('an open question like the name has no buttons to tap', (tester) async {
    await openChat(tester);

    expect(find.byType(FilledButton), findsNothing);
    expect(find.text('Yes'), findsNothing);
  });

  testWidgets('after the name is asked three times the type box is focused', (tester) async {
    final chat = FakeConversationApi()
      ..reply = (_) => asks('Please spell your name, or type it below.', field: 'name');
    await openChat(tester, conversations: chat);

    await typeAnswer(tester, 'kamla');
    expect(find.text('Type it here instead'), findsNothing);

    await typeAnswer(tester, 'kamla');

    expect(find.text('Type it here instead'), findsOneWidget);
    final field = tester.widget<EditableText>(find.byType(EditableText).last);
    expect(field.focusNode.hasFocus, isTrue);
  });

  testWidgets('the speaker button reads the question again', (tester) async {
    final (_, _, speaker, _) = await openChat(tester);

    await tester.tap(find.byTooltip('Hear it again'));
    await settle(tester);

    expect(speaker.spoken, [greetingEn, greetingEn]);
  });

  testWidgets('progress starts at a tenth and grows as details are confirmed', (tester) async {
    final chat = FakeConversationApi()
      ..reply = (_) => [
        (
          'profile.updated',
          {
            'profile': {'age': 64},
            'pending': <String, dynamic>{},
            'unknown': <String>[],
          },
        ),
        ...asks('Are you a woman or a man?', field: 'gender'),
      ];
    await openChat(tester, conversations: chat);
    double bar() =>
        tester.widget<LinearProgressIndicator>(find.byType(LinearProgressIndicator)).value!;
    expect(bar(), closeTo(0.1, 0.001));
    expect(find.textContaining('saved'), findsNothing);

    await typeAnswer(tester, 'haan');

    expect(bar(), greaterThan(0.1));
  });

  testWidgets('buttons are hidden while the person is speaking', (tester) async {
    final chat = FakeConversationApi()
      ..reply = (_) => asks('Are you a woman or a man?', field: 'gender');
    await openChat(tester, conversations: chat);
    await typeAnswer(tester, 'kamla devi');
    final container = ProviderScope.containerOf(tester.element(find.byType(Scaffold).first));

    await container.read(voiceControllerProvider.notifier).startListening();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Woman'), findsNothing);
    expect(find.text('Listening'), findsOneWidget);
  });
}

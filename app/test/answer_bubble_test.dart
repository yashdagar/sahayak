import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:sahayak/features/conversation/data/conversation_models.dart';

import 'conversation_test.dart';
import 'fake_conversation.dart';

void main() {
  testWidgets('an answer and the question after it show as two paragraphs in one bubble', (
    tester,
  ) async {
    await openChat(
      tester,
      conversations: FakeConversationApi()
        ..resumable = const ConversationPage(
          id: 'c9',
          phase: 'asking',
          events: [
            ConversationEvent(
              seq: 3,
              type: 'agent.speaking',
              payload: {
                'hi': 'जवाब\n\nसवाल',
                'en': 'The pension is paid monthly.\n\nHow much does the family earn?',
                'kind': 'clarify',
                'field': 'annual_income',
              },
            ),
          ],
        ),
    );

    expect(find.text('The pension is paid monthly.'), findsOneWidget);
    expect(find.text('How much does the family earn?'), findsOneWidget);
    final answer = tester.widget<Text>(find.text('The pension is paid monthly.'));
    final question = tester.widget<Text>(find.text('How much does the family earn?'));
    expect(question.style!.fontSize!, greaterThan(answer.style!.fontSize!));
  });
}

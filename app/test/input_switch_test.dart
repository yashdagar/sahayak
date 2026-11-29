import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/conversation/data/conversation_models.dart';

import 'conversation_test.dart';
import 'fake_conversation.dart';

FakeConversationApi asking(Map<String, Object?> payload) => FakeConversationApi()
  ..resumable = ConversationPage(
    id: 'c9',
    phase: 'asking',
    events: [
      ConversationEvent(
        seq: 4,
        type: 'agent.speaking',
        payload: {'hi': 'सवाल', 'en': 'A question', 'kind': 'question', ...payload},
      ),
    ],
  );

void main() {
  testWidgets('a masked number question shows a labelled keypad field that takes digits only', (
    tester,
  ) async {
    await openChat(
      tester,
      conversations: asking({
        'field': 'bank_account_number',
        'expects': 'number',
        'input': {
          'field': 'bank_account_number',
          'label_hi': 'बैंक खाता नंबर',
          'label_en': 'Bank account number',
          'type': 'number',
          'max_length': 18,
          'masked': true,
        },
      }),
    );

    expect(find.text('Bank account number'), findsOneWidget);
    final field = tester.widget<EditableText>(find.byType(EditableText).last);
    expect(field.obscureText, isTrue);
    expect(field.keyboardType, TextInputType.number);

    await tester.enterText(find.byType(EditableText).last, '12ab34');
    expect(tester.widget<EditableText>(find.byType(EditableText).last).controller.text, '1234');
  });

  testWidgets('a tap question shows one big button that sends its label', (tester) async {
    final (_, chat, _, _) = await openChat(
      tester,
      conversations: asking({
        'expects': 'tap',
        'input': {'label_hi': 'हाँ, भेजिए', 'label_en': 'Yes, send it'},
      }),
    );

    await tester.tap(find.widgetWithText(FilledButton, 'Yes, send it'));
    await settle(tester);

    expect(chat.turns, ['Yes, send it']);
  });

  testWidgets('an open question keeps the plain speak or type box', (tester) async {
    await openChat(tester, conversations: asking({'expects': 'open'}));

    expect(find.text('Speak or type'), findsOneWidget);
    final field = tester.widget<EditableText>(find.byType(EditableText).last);
    expect(field.obscureText, isFalse);
  });
}

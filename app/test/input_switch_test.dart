import 'dart:async';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/language/language.dart';
import 'package:sahayak/features/auth/data/auth_models.dart';
import 'package:sahayak/features/conversation/data/document_picker.dart';
import 'package:sahayak/features/conversation/presentation/input_cards.dart';
import 'package:material_ui/material_ui.dart';
import 'package:sahayak/features/conversation/data/conversation_models.dart';

import 'conversation_test.dart';
import 'helpers.dart';
import 'fake_conversation.dart';

FakeConversationApi asking(Map<String, Object?> payload) =>
    FakeConversationApi()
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

  testWidgets('a masked number is sent as typed but never shown back on screen', (tester) async {
    final (_, chat, _, _) = await openChat(
      tester,
      conversations: asking({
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

    await typeAnswer(tester, '123456789012');

    expect(chat.turns, ['123456789012']);
    expect(find.text('123456789012'), findsNothing);
    expect(find.text('••••••••••••'), findsOneWidget);
  });

  testWidgets('a zero max length from the server is ignored instead of crashing', (tester) async {
    await openChat(
      tester,
      conversations: asking({
        'expects': 'open',
        'input': {
          'field': 'name',
          'label_en': 'Name',
          'label_hi': 'नाम',
          'type': 'text',
          'max_length': 0,
        },
      }),
    );

    expect(find.text('Name'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('a document question shows the frame and sends a sample on tap', (tester) async {
    final (_, chat, _, _) = await openChat(
      tester,
      conversations: asking({
        'expects': 'document',
        'input': {
          'doc': 'income_certificate',
          'label_hi': 'आय प्रमाण पत्र',
          'label_en': 'Income certificate',
          'outline': 'page',
        },
      }),
    );

    expect(find.text('Income certificate'), findsWidgets);
    expect(find.text('Page goes here'), findsOneWidget);

    await tester.tap(find.widgetWithText(OutlinedButton, 'Use a sample'));
    await settle(tester);

    expect(chat.samples, ['income_certificate']);
  });

  testWidgets('taking a photo uploads the picked file for that document', (tester) async {
    final picker = FakeDocumentPicker(
      PickedDocument(bytes: Uint8List.fromList([1, 2, 3]), name: 'aadhaar.jpg'),
    );
    final (_, chat, _, _) = await openChat(
      tester,
      picker: picker,
      conversations: asking({
        'expects': 'document',
        'input': {'doc': 'aadhaar_copy', 'label_hi': 'आधार', 'label_en': 'Aadhaar copy'},
      }),
    );

    await tester.tap(find.widgetWithText(FilledButton, 'Take a photo'));
    await settle(tester);

    expect(picker.asked, [PickSource.camera]);
    expect(chat.uploads, [('aadhaar_copy', 'aadhaar.jpg', 3)]);
  });

  testWidgets('choosing a file asks the file picker, and a cancelled pick sends nothing', (
    tester,
  ) async {
    final picker = FakeDocumentPicker();
    final (_, chat, _, _) = await openChat(
      tester,
      picker: picker,
      conversations: asking({
        'expects': 'document',
        'input': {'doc': 'aadhaar_copy', 'label_hi': 'आधार', 'label_en': 'Aadhaar copy'},
      }),
    );

    await tester.tap(find.widgetWithText(OutlinedButton, 'Choose a file'));
    await settle(tester);

    expect(picker.asked, [PickSource.files]);
    expect(chat.uploads, isEmpty);
  });

  testWidgets('saying there is no document sends that as the answer', (tester) async {
    final (_, chat, _, _) = await openChat(
      tester,
      conversations: asking({
        'expects': 'document',
        'input': {'doc': 'ration_card', 'label_hi': 'राशन कार्ड', 'label_en': 'Ration card'},
      }),
    );

    await tester.tap(find.widgetWithText(OutlinedButton, 'I do not have it'));
    await settle(tester);

    expect(chat.turns, ['I do not have it']);
  });

  testWidgets('a captcha shows its picture area and the typed letters are sent', (tester) async {
    final (_, chat, _, _) = await openChat(
      tester,
      conversations: asking({
        'expects': 'tap',
        'input': {
          'captcha': true,
          'image_url': 'https://example.com/captcha.png',
          'label_hi': 'अक्षर',
          'label_en': 'Letters',
        },
      }),
    );

    expect(find.text('Type the letters you see'), findsOneWidget);

    await tester.enterText(find.byType(EditableText).last, 'k7Pq');
    await tester.testTextInput.receiveAction(TextInputAction.send);
    await settle(tester);

    expect(chat.turns, ['k7Pq']);
  });

  testWidgets('the document buttons stay above the voice panel on a small phone', (tester) async {
    await openChat(
      tester,
      conversations: asking({
        'expects': 'document',
        'input': {
          'doc': 'income_certificate',
          'label_hi': 'आय प्रमाण पत्र',
          'label_en': 'Income certificate',
          'outline': 'page',
        },
      }),
    );
    tester.view.physicalSize = const Size(480, 852);
    tester.view.devicePixelRatio = 1.5;
    tester.platformDispatcher.textScaleFactorTestValue = 1.5;
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    await tester.pump(const Duration(milliseconds: 300));

    await tester.scrollUntilVisible(
      find.widgetWithText(OutlinedButton, 'I do not have it'),
      100,
      scrollable: find.byType(Scrollable).first,
    );

    expect(tester.takeException(), isNull);
    expect(find.widgetWithText(OutlinedButton, 'Use a sample'), findsOneWidget);
  });

  testWidgets('the document question works in Hindi', (tester) async {
    final (_, chat, _, _) = await openChat(
      tester,
      language: AppLanguage.hi,
      conversations: asking({
        'expects': 'document',
        'input': {'doc': 'ration_card', 'label_hi': 'राशन कार्ड', 'label_en': 'Ration card'},
      }),
    );

    expect(find.text('नमूना इस्तेमाल करें'), findsOneWidget);

    await tester.tap(find.widgetWithText(OutlinedButton, 'मेरे पास नहीं है'));
    await settle(tester);

    expect(chat.turns, ['मेरे पास नहीं है']);
  });

  testWidgets('the sample button goes away while the document is being sent', (tester) async {
    final conversations = asking({
      'expects': 'document',
      'input': {'doc': 'ration_card', 'label_hi': 'राशन कार्ड', 'label_en': 'Ration card'},
    });
    final (_, chat, _, _) = await openChat(tester, conversations: conversations);
    chat.sampleHold = Completer<void>();

    await tester.tap(find.widgetWithText(OutlinedButton, 'Use a sample'));
    await tester.pump();
    expect(find.widgetWithText(OutlinedButton, 'Use a sample'), findsNothing);
    chat.sampleHold!.complete();
    await settle(tester);

    expect(chat.samples, ['ration_card']);
  });

  testWidgets('a sample that fails to send says so and keeps the question', (tester) async {
    final conversations = asking({
      'expects': 'document',
      'input': {'doc': 'ration_card', 'label_hi': 'राशन कार्ड', 'label_en': 'Ration card'},
    });
    final (_, chat, speaker, _) = await openChat(tester, conversations: conversations);
    chat.failNext = const ApiException(ApiProblem.unknown, status: 500);

    await tester.tap(find.widgetWithText(OutlinedButton, 'Use a sample'));
    await settle(tester);

    expect(speaker.spoken.last, 'Sorry, that did not go through. Please try again.');
    expect(find.widgetWithText(OutlinedButton, 'Use a sample'), findsOneWidget);
  });

  test('a captcha picture on the API host is allowed and a foreign http one is not', () {
    expect(
      resolveCaptchaUrl('/api/captcha.png', 'https://api.example.com'),
      'https://api.example.com/api/captcha.png',
    );
    expect(
      resolveCaptchaUrl('https://other.example.com/c.png', 'https://api.example.com'),
      'https://other.example.com/c.png',
    );
    expect(resolveCaptchaUrl('http://other.example.com/c.png', 'https://api.example.com'), isNull);
    expect(
      resolveCaptchaUrl('http://localhost:8000/c.png', 'http://localhost:8000'),
      'http://localhost:8000/c.png',
    );
    expect(resolveCaptchaUrl('', 'https://api.example.com'), isNull);
  });

  test('a captcha path without a leading slash stays on the API host', () {
    expect(
      resolveCaptchaUrl('captcha/x.png', 'https://api.example.com'),
      'https://api.example.com/captcha/x.png',
    );
  });
}

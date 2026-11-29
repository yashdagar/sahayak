import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/auth/application/voice_signup.dart';
import 'package:sahayak/features/auth/data/auth_models.dart';
import 'package:sahayak/features/auth/data/validation.dart';
import 'package:sahayak/features/voice/presentation/voice_panel.dart';

import 'fake_conversation.dart';
import 'fake_microphone.dart';
import 'helpers.dart';

Future<void> settle(WidgetTester tester) async {
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 200));
  }
}

Future<(FakeAuthApi, FakeMicrophone, FakeSpeaker)> openSignup(WidgetTester tester) async {
  final mic = FakeMicrophone();
  final speaker = FakeSpeaker();
  final (api, _) = await pumpApp(tester, mic: mic, speaker: speaker);
  await tester.tap(find.text('Create account').last);
  await tester.pumpAndSettle();
  return (api, mic, speaker);
}

Future<void> tapMic(WidgetTester tester) async {
  final button = find.byType(TalkButton);
  await tester.ensureVisible(button);
  await tester.tap(button);
  await tester.pump(const Duration(milliseconds: 50));
}

Future<void> say(WidgetTester tester, FakeMicrophone mic, String words) async {
  mic.hear(words);
  await tester.pump(const Duration(seconds: 2));
  await settle(tester);
}

void main() {
  group('spokenEmail', () {
    test('turns spoken at and dot into an email', () {
      expect(spokenEmail('kamla devi at gmail dot com'), 'kamladevi@gmail.com');
    });

    test('understands at the rate and Hindi dot', () {
      expect(spokenEmail('Kamla 62 at the rate gmail डॉट com'), 'kamla62@gmail.com');
    });

    test('keeps an email already written out', () {
      expect(spokenEmail('kamla@gmail.com.'), 'kamla@gmail.com');
    });

    test('gives nothing for words that are not an email', () {
      expect(spokenEmail('mera naam kamla hai'), isNull);
    });
  });

  group('yesOrNo', () {
    test('hears yes in Hindi, Hinglish and English', () {
      expect(yesOrNo('हाँ'), isTrue);
      expect(yesOrNo('haan ji sahi hai'), isTrue);
      expect(yesOrNo('yes'), isTrue);
    });

    test('a no wins over a yes word in the same reply', () {
      expect(yesOrNo('sahi nahi hai'), isFalse);
      expect(yesOrNo('नहीं'), isFalse);
    });

    test('gives nothing when there is no yes or no', () {
      expect(yesOrNo('kamla'), isNull);
    });
  });

  test('a made password passes the sign-up password rules', () {
    for (var seed = 0; seed < 50; seed++) {
      final password = generatePassword(Random(seed));
      expect(passwordChecks(password, 'kamla@gmail.com').every((c) => c.met), isTrue);
      expect(password.length, 16);
    }
  });

  testWidgets('the welcome screen greets out loud when it opens', (tester) async {
    final speaker = FakeSpeaker();
    await pumpApp(tester, speaker: speaker);

    expect(speaker.spoken.first, startsWith('Namaste! I am Sahayak.'));
  });

  testWidgets('the name said aloud is read back with yes and no buttons', (tester) async {
    final (_, mic, speaker) = await openSignup(tester);

    await tapMic(tester);
    await say(tester, mic, 'kamla devi');

    expect(speaker.spoken.last, 'Your name is Kamla Devi. Is that right?');
    expect(find.text('Your name is Kamla Devi. Is that right?'), findsOneWidget);
    expect(find.text('Yes'), findsOneWidget);
    expect(find.text('No'), findsOneWidget);
  });

  testWidgets('a correction at the read-back is what is read back next', (tester) async {
    final (api, mic, speaker) = await openSignup(tester);
    api.readings.addAll(const [
      Understood(Reading.result, result: 'Kamla', fields: {'name': 'Kamla'}),
      Understood(Reading.result, result: 'Kamla Devi', fields: {'name': 'Kamla Devi'}),
    ]);

    await tapMic(tester);
    await say(tester, mic, 'mera naam kamla hai');
    await say(tester, mic, 'nahi, kamla devi');

    expect(speaker.spoken.last, 'Your name is Kamla Devi. Is that right?');
  });

  testWidgets('a name and email said together fill both and the email is only read back', (
    tester,
  ) async {
    final (api, mic, speaker) = await openSignup(tester);
    api.readings.addAll(const [
      Understood(
        Reading.result,
        result: 'Kamla Devi',
        fields: {'name': 'Kamla Devi', 'email': 'kamla@gmail.com'},
      ),
      Understood(Reading.yes),
    ]);

    await tapMic(tester);
    await say(tester, mic, 'mera naam kamla devi hai, email kamla at gmail dot com');
    await say(tester, mic, 'haan');

    expect(speaker.spoken.last, 'Your email is k a m l a at gmail dot com. Is that right?');
    expect(find.text('Step 2 of 4'), findsOneWidget);
  });

  testWidgets('words are shown on screen while they are being heard', (tester) async {
    final (_, mic, _) = await openSignup(tester);

    await tapMic(tester);
    mic.hear('kamla');
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Listening'), findsOneWidget);
    expect(find.text('kamla'), findsOneWidget);
  });

  testWidgets('after one tap the whole account is made by voice alone', (tester) async {
    final (api, mic, speaker) = await openSignup(tester);

    await tapMic(tester);
    await say(tester, mic, 'kamla devi');
    await say(tester, mic, 'haan');
    expect(speaker.spoken.last, 'Now say your email, like kamla at gmail dot com.');
    await say(tester, mic, 'kamla at gmail dot com');
    expect(speaker.spoken.last, 'Your email is k a m l a at gmail dot com. Is that right?');
    await say(tester, mic, 'haan');
    expect(speaker.spoken.last, startsWith('Shall I make a safe password for you?'));
    await say(tester, mic, 'haan');
    expect(speaker.spoken.last, 'All set. Shall I create the account for Kamla Devi?');
    await say(tester, mic, 'haan');
    await tester.pumpAndSettle();

    expect(api.accounts.keys, ['kamla@gmail.com']);
    expect(find.text('Namaste, Kamla'), findsOneWidget);
  });

  testWidgets('each confirmed detail stays on screen as done', (tester) async {
    final (_, mic, _) = await openSignup(tester);

    await tapMic(tester);
    await say(tester, mic, 'kamla devi');
    await say(tester, mic, 'haan');

    expect(find.text('Full name'), findsOneWidget);
    expect(find.text('Kamla Devi'), findsOneWidget);
    expect(find.text('Step 2 of 4'), findsOneWidget);
  });

  testWidgets('a no to the read-back name asks for it again', (tester) async {
    final (_, mic, speaker) = await openSignup(tester);

    await tapMic(tester);
    await say(tester, mic, 'kamla');
    await say(tester, mic, 'nahi');

    expect(speaker.spoken.last, 'What is your full name?');
    expect(find.text('Step 1 of 4'), findsOneWidget);
  });

  testWidgets('an unclear email is asked for again slowly', (tester) async {
    final (_, mic, speaker) = await openSignup(tester);

    await tapMic(tester);
    await say(tester, mic, 'kamla devi');
    await say(tester, mic, 'haan');
    await say(tester, mic, 'kamla gmail');

    expect(speaker.spoken.last, startsWith('I did not catch a full email.'));
  });

  testWidgets('change on a done detail goes back to that question', (tester) async {
    final (_, mic, _) = await openSignup(tester);
    await tapMic(tester);
    await say(tester, mic, 'kamla devi');
    await say(tester, mic, 'haan');

    await tester.tap(find.text('Change'));
    await settle(tester);

    expect(find.text('Step 1 of 4'), findsOneWidget);
    expect(find.text('What is your full name?'), findsOneWidget);
  });
}

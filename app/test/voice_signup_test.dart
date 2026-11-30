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

Future<(FakeAuthApi, FakeMicrophone, FakeSpeaker)> openSignup(
  WidgetTester tester, {
  FakePasswordKeeper? keeper,
}) async {
  final mic = FakeMicrophone();
  final speaker = FakeSpeaker();
  final (api, _) = await pumpApp(tester, mic: mic, speaker: speaker, keeper: keeper);
  await tester.ensureVisible(find.text('Create account').last);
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
  test('a made password passes the sign-up password rules', () {
    for (var seed = 0; seed < 50; seed++) {
      final password = generatePassword(Random(seed));
      expect(passwordChecks(password, 'kamla@gmail.com').every((c) => c.met), isTrue);
    }
  });

  test('a made password is read aloud as four words and two digits', () {
    final password = generatePassword(Random(7));
    final english = passwordForSpeech(password, hindi: false).split(' ');
    final hindi = passwordForSpeech(password, hindi: true).split(' ');

    expect(english.join(), password);
    expect(english.where((p) => RegExp(r'^[A-Z][a-z]+$').hasMatch(p)), hasLength(4));
    expect(english.where((p) => RegExp(r'^\d$').hasMatch(p)), hasLength(2));
    expect(hindi.take(4).every((w) => passwordWords.any((p) => p.$2 == w)), isTrue);
  });

  testWidgets('a name and email said together are read back in one question', (tester) async {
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
    expect(
      speaker.spoken.last,
      'Your name is Kamla Devi and your email is spoken kamla at gmail dot com. Is that right?',
    );
    await say(tester, mic, 'haan');

    expect(speaker.spoken.last, startsWith('Shall I make a safe password for you?'));
    expect(find.text('Step 3 of 4'), findsOneWidget);
  });

  testWidgets('after one tap the whole account is made by voice alone', (tester) async {
    final (api, mic, speaker) = await openSignup(tester);

    await tapMic(tester);
    await say(tester, mic, 'kamla devi');
    await say(tester, mic, 'haan');
    expect(speaker.spoken.last, 'Now say your email, like kamla at gmail dot com.');
    await say(tester, mic, 'kamla at gmail dot com');
    expect(speaker.spoken.last, 'Your email is spoken kamla at gmail dot com. Is that right?');
    expect(api.said, ['kamla@gmail.com']);
    await say(tester, mic, 'haan');
    expect(speaker.spoken.last, startsWith('Shall I make a safe password for you?'));
    await say(tester, mic, 'haan');
    expect(speaker.spoken.last, startsWith('I made your password: '));
    expect(speaker.spoken.last, endsWith('All set. Shall I create the account for Kamla Devi?'));
    await say(tester, mic, 'haan');
    await tester.pumpAndSettle();

    expect(api.accounts.keys, ['kamla@gmail.com']);
    expect(find.text('Namaste, Kamla'), findsOneWidget);
  });

  testWidgets('a made password is offered to the phone to save once the account exists', (
    tester,
  ) async {
    final keeper = FakePasswordKeeper();
    final (api, mic, _) = await openSignup(tester, keeper: keeper);

    await tapMic(tester);
    for (final words in ['kamla devi', 'haan', 'kamla at gmail dot com', 'haan', 'haan', 'haan']) {
      await say(tester, mic, words);
    }
    await tester.pumpAndSettle();

    expect(keeper.kept, [
      (email: 'kamla@gmail.com', password: api.accounts['kamla@gmail.com']!.$2),
    ]);
  });

  testWidgets('an email is spelled out letter by letter when the server cannot break it down', (
    tester,
  ) async {
    final (api, mic, speaker) = await openSignup(tester);
    api.sayFails = true;

    await tapMic(tester);
    await say(tester, mic, 'kamla devi');
    await say(tester, mic, 'haan');
    await say(tester, mic, 'kamla at gmail dot com');

    expect(speaker.spoken.last, 'Your email is k a m l a at gmail dot com. Is that right?');
  });
}

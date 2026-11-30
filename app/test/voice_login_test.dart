import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/auth/application/voice_signup.dart';
import 'package:sahayak/features/auth/data/auth_models.dart';
import 'package:sahayak/features/voice/presentation/voice_panel.dart';

import 'fake_conversation.dart';
import 'fake_microphone.dart';
import 'helpers.dart';

const kamlaGmail = AppUser(id: 'u1', name: 'Kamla Devi', email: 'kamla@gmail.com');

Future<void> settle(WidgetTester tester) async {
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 200));
  }
}

Future<void> say(WidgetTester tester, FakeMicrophone mic, String words) async {
  mic.hear(words);
  await tester.pump(const Duration(seconds: 2));
  await settle(tester);
}

Future<(FakeAuthApi, FakeMicrophone, FakeSpeaker)> openWelcome(
  WidgetTester tester, {
  FakePasswordKeeper? keeper,
}) async {
  final api = FakeAuthApi()..addAccount(kamlaGmail, 'AamKelaSeb42');
  final mic = FakeMicrophone();
  final speaker = FakeSpeaker();
  await pumpApp(tester, api: api, mic: mic, speaker: speaker, keeper: keeper);
  final button = find.byType(TalkButton);
  await tester.ensureVisible(button);
  await tester.tap(button);
  await tester.pump(const Duration(milliseconds: 50));
  return (api, mic, speaker);
}

Future<void> sayEmail(WidgetTester tester, FakeMicrophone mic) async {
  await say(tester, mic, 'mera khata hai');
  await say(tester, mic, 'kamla at gmail dot com');
  await say(tester, mic, 'haan');
}

void main() {
  test('a spoken password is read in English or Hindi words with digits', () {
    expect(spokenPassword('aam kela seb char do'), 'AamKelaSeb42');
    expect(spokenPassword('आम केला सेब 4 2'), 'AamKelaSeb42');
    expect(spokenPassword('Aam, Kela, Seb, four two.'), 'AamKelaSeb42');
  });

  test('every password word is heard back in English and Hindi, and never as a digit', () {
    for (final (latin, hindi) in passwordWords) {
      expect(spokenPassword('$latin 4 2'), '${latin}42');
      expect(spokenPassword('$hindi 4 2'), '${latin}42');
    }
  });

  test('similar Hindi words in a password are not mixed up', () {
    expect(spokenPassword('केला काला 4 2'), 'KelaKaala42');
    expect(spokenPassword('गेहूं सब्जी 4 2'), 'GehunSabzi42');
  });

  test('a spoken password with an unknown word or no digit is not guessed', () {
    expect(spokenPassword('aam kela kambal 4 2'), isNull);
    expect(spokenPassword('aam kela seb'), isNull);
  });

  test('new and existing accounts are told apart from what is said', () {
    expect(spokenStart('naya khata banana hai'), 'signup');
    expect(spokenStart('I have an account'), 'login');
    expect(spokenStart('मेरा खाता पहले से है'), 'login');
    expect(spokenStart('kya?'), isNull);
  });

  test('a sentence that only happens to contain hai or have is not taken as login', () {
    expect(spokenStart('mujhe pension chahiye hai'), isNull);
    expect(spokenStart("I don't have an account"), 'signup');
    expect(spokenStart('mera koi khata nahi hai'), 'signup');
  });

  testWidgets('saying you have an account on the welcome screen opens login by voice', (
    tester,
  ) async {
    final (_, mic, speaker) = await openWelcome(tester);

    await say(tester, mic, 'mera khata hai');

    expect(find.text('Welcome back'), findsOneWidget);
    expect(speaker.spoken.last, 'Say the email of your account, like kamla at gmail dot com.');
  });

  testWidgets('an unclear answer on the welcome screen asks for the choice again', (tester) async {
    final (_, mic, speaker) = await openWelcome(tester);

    await say(tester, mic, 'kya?');

    expect(speaker.spoken.last, 'Please say "new account", or "I have an account".');
  });

  testWidgets('saying the email and the word password logs in', (tester) async {
    final (_, mic, speaker) = await openWelcome(tester);

    await sayEmail(tester, mic);
    expect(speaker.spoken.last, 'Now say your password: the four words and two numbers.');
    await say(tester, mic, 'aam kela seb char do');
    await tester.pumpAndSettle();

    expect(find.text('Namaste, Kamla'), findsOneWidget);
  });

  testWidgets('a wrong spoken password is said aloud and asked again', (tester) async {
    final (_, mic, speaker) = await openWelcome(tester);

    await sayEmail(tester, mic);
    await say(tester, mic, 'aam kela doodh char do');

    expect(
      speaker.spoken.last,
      'That password does not match this email. '
      'Now say your password: the four words and two numbers.',
    );
    expect(find.text('Welcome back'), findsOneWidget);
  });

  testWidgets('the spoken password is never sent for understanding or shown', (tester) async {
    final (api, mic, _) = await openWelcome(tester);

    await sayEmail(tester, mic);
    mic.hear('aam kela doodh char do');
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.textContaining('doodh'), findsNothing);
    await tester.pump(const Duration(seconds: 2));
    await settle(tester);

    expect(api.understood, isNot(contains('aam kela doodh char do')));
  });

  testWidgets('a password saved on this phone logs in without asking', (tester) async {
    final api = FakeAuthApi()..addAccount(kamlaGmail, 'AamKelaSeb42');
    final keeper = FakePasswordKeeper((email: 'kamla@gmail.com', password: 'AamKelaSeb42'));
    await pumpApp(tester, api: api, keeper: keeper);

    await tester.ensureVisible(find.text('I already have an account'));
    await tester.tap(find.text('I already have an account'));
    await tester.pumpAndSettle();

    expect(find.text('Namaste, Kamla'), findsOneWidget);
  });

  testWidgets('a saved password that no longer works leaves the person on login', (tester) async {
    final api = FakeAuthApi()..addAccount(kamlaGmail, 'AamKelaSeb42');
    final keeper = FakePasswordKeeper((email: 'kamla@gmail.com', password: 'OldPassword12'));
    await pumpApp(tester, api: api, keeper: keeper);

    await tester.ensureVisible(find.text('I already have an account'));
    await tester.tap(find.text('I already have an account'));
    await tester.pumpAndSettle();

    expect(find.text('Welcome back'), findsOneWidget);
    expect(
      find.text('Say the email of your account, like kamla at gmail dot com.'),
      findsOneWidget,
    );
  });

  testWidgets('a spoken login offers the password to the browser to save', (tester) async {
    final keeper = FakePasswordKeeper();
    final (_, mic, _) = await openWelcome(tester, keeper: keeper);

    await sayEmail(tester, mic);
    await say(tester, mic, 'aam kela seb char do');
    await tester.pumpAndSettle();

    expect(keeper.kept, [(email: 'kamla@gmail.com', password: 'AamKelaSeb42')]);
  });

  testWidgets('a login from a password already saved is not offered to be saved again', (
    tester,
  ) async {
    final api = FakeAuthApi()..addAccount(kamlaGmail, 'AamKelaSeb42');
    final keeper = FakePasswordKeeper((email: 'kamla@gmail.com', password: 'AamKelaSeb42'));
    await pumpApp(tester, api: api, keeper: keeper);

    await tester.ensureVisible(find.text('I already have an account'));
    await tester.tap(find.text('I already have an account'));
    await tester.pumpAndSettle();

    expect(keeper.kept, isEmpty);
  });
}

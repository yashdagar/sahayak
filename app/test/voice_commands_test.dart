import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:sahayak/core/network/session_store.dart';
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

Future<void> tapMic(WidgetTester tester) async {
  final button = find.byType(TalkButton);
  await tester.ensureVisible(button);
  await tester.tap(button);
  await tester.pump(const Duration(milliseconds: 50));
}

Future<void> tapText(WidgetTester tester, String text) async {
  await tester.ensureVisible(find.text(text).last);
  await tester.tap(find.text(text).last);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('saying the name of a button on screen presses it', (tester) async {
    final api = FakeAuthApi()..validRefresh['saved'] = kamla;
    final store = MemorySessionStore();
    await store.writeRefreshToken('saved');
    final mic = FakeMicrophone();
    await pumpApp(tester, api: api, store: store, mic: mic);

    await tapMic(tester);
    await say(tester, mic, 'log out karo');
    await tester.pumpAndSettle();

    expect(find.text('Speak. We fill the form.'), findsOneWidget);
    expect(api.loggedOut, isNotEmpty);
  });

  testWidgets('forgot password by voice sends a link to the confirmed email', (tester) async {
    final api = FakeAuthApi()..addAccount(kamlaGmail, 'AamKelaSebDoodh42');
    final mic = FakeMicrophone();
    final speaker = FakeSpeaker();
    await pumpApp(tester, api: api, mic: mic, speaker: speaker);
    await tapText(tester, 'I already have an account');
    await tapText(tester, 'Forgot password?');

    await tapMic(tester);
    await say(tester, mic, 'kamla at gmail dot com');
    await say(tester, mic, 'haan');

    expect(api.resetRequests, ['kamla@gmail.com']);
    expect(speaker.spoken.last, startsWith('If that email has an account, a link is on its way.'));
  });

  testWidgets('a reset link with a made password logs in and offers it to the phone', (
    tester,
  ) async {
    final api = FakeAuthApi()
      ..addAccount(kamlaGmail, 'OldPassword12')
      ..resetTokens['link-token'] = 'kamla@gmail.com';
    final keeper = FakePasswordKeeper();
    await pumpApp(tester, api: api, keeper: keeper);
    GoRouter.of(tester.element(find.text('Speak. We fill the form.')))
        .go('/reset-password?token=link-token');
    await tester.pumpAndSettle();

    await tapText(tester, 'Make one for me');

    expect(find.text('Namaste, Kamla'), findsOneWidget);
    expect(keeper.kept.single.email, 'kamla@gmail.com');
    expect(keeper.kept.single.password, api.accounts['kamla@gmail.com']!.$2);
    expect(keeper.kept.single.password, isNot('OldPassword12'));
  });
}

import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/conversation/application/conversation_controller.dart';
import 'package:sahayak/features/voice/data/speaker.dart';
import 'package:sahayak/features/voice/presentation/voice_panel.dart';

import 'conversation_test.dart' show openChat, settle, typeAnswer;
import 'fake_conversation.dart';
import 'fake_microphone.dart';

const nudge = 'Are you there? Say "repeat" to hear the question again.';

Future<void> tapMic(WidgetTester tester) async {
  final button = find.byType(TalkButton);
  await tester.ensureVisible(button);
  await tester.tap(button);
  await tester.pump(const Duration(milliseconds: 50));
}

Future<void> waitSilently(WidgetTester tester) async {
  await tester.pump(const Duration(seconds: 5));
  await settle(tester);
}

void main() {
  testWidgets('after one tap, Sahayak listens again by itself once it has replied', (tester) async {
    final mic = FakeMicrophone();
    final (_, chat, _, _) = await openChat(tester, mic: mic);

    await tapMic(tester);
    mic.hear('64 saal');
    await tester.pump(const Duration(seconds: 2));
    await settle(tester);

    expect(chat.turns, ['64 saal']);
    expect(mic.starts, 2);
    expect(mic.recording, isTrue);
  });

  testWidgets('five quiet seconds bring an are-you-there prompt, then it listens again', (
    tester,
  ) async {
    final mic = FakeMicrophone();
    final speaker = FakeSpeaker();
    await openChat(tester, mic: mic, speaker: speaker);

    await tapMic(tester);
    await waitSilently(tester);

    expect(speaker.spoken.last, nudge);
    expect(mic.recording, isTrue);
    expect(mic.starts, 2);
  });

  testWidgets('a second silence reads the question again', (tester) async {
    final mic = FakeMicrophone();
    final speaker = FakeSpeaker();
    await openChat(tester, mic: mic, speaker: speaker);

    await tapMic(tester);
    await waitSilently(tester);
    await waitSilently(tester);

    expect(speaker.spoken, [greetingEn, nudge, greetingEn]);
    expect(mic.recording, isTrue);
  });

  testWidgets('the waiting card is not shown while Sahayak is still prompting', (tester) async {
    final mic = FakeMicrophone();
    await openChat(tester, mic: mic);

    await tapMic(tester);
    await waitSilently(tester);

    expect(find.text('Waiting for you'), findsNothing);
  });

  testWidgets('a third silence stops listening and waits for a tap', (tester) async {
    final mic = FakeMicrophone();
    await openChat(tester, mic: mic);

    await tapMic(tester);
    await waitSilently(tester);
    await waitSilently(tester);
    await waitSilently(tester);

    expect(mic.recording, isFalse);
    expect(find.text('Waiting for you'), findsOneWidget);
  });

  testWidgets('an answer resets the count of silences', (tester) async {
    final mic = FakeMicrophone();
    final speaker = FakeSpeaker();
    await openChat(tester, mic: mic, speaker: speaker);

    await tapMic(tester);
    await waitSilently(tester);
    mic.hear('64 saal');
    await tester.pump(const Duration(seconds: 2));
    await settle(tester);
    await waitSilently(tester);

    expect(speaker.spoken.last, nudge);
    expect(mic.recording, isTrue);
  });

  testWidgets('typing an answer while listening stops the microphone', (tester) async {
    final mic = FakeMicrophone();
    final (_, chat, _, _) = await openChat(tester, mic: mic);

    await tapMic(tester);
    await typeAnswer(tester, '64 saal');

    expect(chat.turns, ['64 saal']);
    expect(mic.cancels, greaterThan(0));
  });

  testWidgets('without a tap, Sahayak never opens the microphone by itself', (tester) async {
    final mic = FakeMicrophone();
    await openChat(tester, mic: mic);

    await typeAnswer(tester, '64 saal');

    expect(mic.starts, 0);
  });

  testWidgets('hearing its own question back is ignored and it keeps listening', (tester) async {
    final mic = FakeMicrophone();
    final (_, chat, _, _) = await openChat(tester, mic: mic);

    await tapMic(tester);
    mic.hear('Namaste! I am Sahayak. How old are you?');
    await tester.pump(const Duration(seconds: 2));
    await settle(tester);

    expect(chat.turns, isEmpty);
    expect(mic.recording, isTrue);
  });

  group('echo', () {
    test('its own sentence heard back through the speaker is an echo', () {
      expect(isEcho('aapki umar kitni hai', 'Aapki umar kitni hai?'), isTrue);
      expect(isEcho('आपकी उम्र कितनी है', 'आपकी उम्र कितनी है?'), isTrue);
    });

    test('a real answer is not an echo', () {
      expect(isEcho('meri umar chausath saal hai', 'Aapki umar kitni hai?'), isFalse);
      expect(isEcho('haan', 'Is that right? haan or nahi'), isFalse);
    });
  });

  group('speech parts', () {
    test('a reply is spoken one sentence at a time', () {
      expect(speechParts('मैंने समझा: 64 साल। क्या यह सही है?'), [
        'मैंने समझा: 64 साल।',
        'क्या यह सही है?',
      ]);
    });

    test('a very long sentence is split at commas', () {
      final long = List.filled(8, 'a long piece of the sentence here').join(', ');

      final parts = speechParts(long, longest: 80);

      expect(parts.length, greaterThan(1));
      expect(parts.every((p) => p.length <= 80), isTrue);
      expect(parts.join(' '), long);
    });

    test('a speak call that returns nothing, as on the web, still waits for the end', () {
      expect(speechRefused(null), isFalse);
      expect(speechRefused(1), isFalse);
      expect(speechRefused(0), isTrue);
      expect(speechRefused(false), isTrue);
    });

    test('longer parts are given more time before giving up', () {
      expect(speechTimeout('क' * 200), greaterThan(speechTimeout('क' * 20)));
      expect(speechTimeout('क' * 200), greaterThanOrEqualTo(const Duration(seconds: 50)));
    });
  });
}

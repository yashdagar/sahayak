import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/voice/presentation/voice_panel.dart';

import 'conversation_test.dart' show openChat, settle, typeAnswer;
import 'fake_microphone.dart';

const nudge = 'Are you there? Say "repeat" to hear the question again.';

Future<void> tapMic(WidgetTester tester) async {
  final button = find.byType(TalkButton);
  await tester.ensureVisible(button);
  await tester.tap(button);
  await tester.pump(const Duration(milliseconds: 50));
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

  testWidgets('without a tap, Sahayak never opens the microphone by itself', (tester) async {
    final mic = FakeMicrophone();
    await openChat(tester, mic: mic);

    await typeAnswer(tester, '64 saal');

    expect(mic.starts, 0);
  });

  testWidgets('when speech recognition is down the person is told and the mic stays shut', (
    tester,
  ) async {
    final mic = FakeMicrophone()..transcriptionDown = true;
    final (_, chat, _, _) = await openChat(tester, mic: mic);

    await tapMic(tester);
    mic.speak();
    await tester.pump(const Duration(seconds: 3));
    await settle(tester);

    expect(
      find.textContaining('Voice is not working right now', findRichText: true),
      findsOneWidget,
    );

    await typeAnswer(tester, '64 saal');
    await tester.pump(const Duration(seconds: 3));

    expect(chat.turns, ['64 saal']);
    expect(mic.starts, 1);
  });
}

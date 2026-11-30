import 'dart:typed_data';

import 'package:fake_async/fake_async.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/conversation/application/conversation_controller.dart';
import 'package:sahayak/features/voice/application/voice_controller.dart';
import 'package:sahayak/features/voice/data/microphone.dart';

import 'fake_conversation.dart';
import 'fake_microphone.dart';

typedef Voice = ({
  ProviderContainer container,
  FakeMicrophone mic,
  FakeAsync async,
  FakeSpeaker speaker,
});

void main() {
  void withVoice(void Function(Voice v) body, {FakeMicrophone? mic}) {
    fakeAsync((async) {
      final fake = mic ?? FakeMicrophone();
      final speaker = FakeSpeaker();
      final container = ProviderContainer(
        overrides: [
          microphoneProvider.overrideWithValue(fake),
          speakerProvider.overrideWithValue(speaker),
        ],
      );
      container.listen(voiceControllerProvider, (_, _) {});
      async.flushMicrotasks();
      body((container: container, mic: fake, async: async, speaker: speaker));
      container.dispose();
    });
  }

  VoiceState stateOf(Voice v) => v.container.read(voiceControllerProvider);
  VoiceController controllerOf(Voice v) => v.container.read(voiceControllerProvider.notifier);

  void press(Voice v) {
    controllerOf(v).startListening();
    v.async.flushMicrotasks();
  }

  void release(Voice v) {
    controllerOf(v).stopListening();
    v.async.flushMicrotasks();
  }

  void talkFor(Voice v, Duration duration) {
    press(v);
    v.mic.speak();
    v.async.elapse(duration);
  }

  group('a turn', () {
    test('tapping again after speaking hands the recording on', () {
      withVoice((v) {
        talkFor(v, const Duration(seconds: 2));
        release(v);
        expect(stateOf(v).phase, VoicePhase.processing);
        expect(stateOf(v).heard?.audio, [1, 2, 3]);
      });
    });

    test('five seconds with no answer stops listening and says so', () {
      withVoice((v) {
        press(v);
        v.async.elapse(const Duration(seconds: 5));
        expect(stateOf(v).phase, VoicePhase.noAnswer);
        expect(v.mic.recording, isFalse);
        expect(v.mic.stops, 0);
      });
    });
  });

  group('when nothing is heard', () {
    test('closing the mic without speaking says the mic is closed', () {
      withVoice((v) {
        press(v);
        controllerOf(v).stopListening(byUser: true);
        v.async.elapse(const Duration(seconds: 1));
        expect(v.speaker.spoken, ['माइक बंद है। जब तैयार हों, उसे दबाकर बोलिए।']);
      });
    });

    test('silence is answered aloud and listened for again, twice at most', () {
      withVoice((v) {
        press(v);
        for (var i = 0; i < 3; i++) {
          v.async.elapse(const Duration(seconds: 6));
        }
        expect(v.speaker.spoken, [
          'मुझे कुछ सुनाई नहीं दिया। क्या आप फिर से बोल सकते हैं?',
          'मुझे कुछ सुनाई नहीं दिया। क्या आप फिर से बोल सकते हैं?',
        ]);
        expect(stateOf(v).phase, VoicePhase.noAnswer);
      });
    });
  });

  group('interruptions', () {
    test('a phone call cuts the turn and discards the partial audio', () {
      withVoice((v) {
        talkFor(v, const Duration(seconds: 1));
        v.mic.end(CaptureEnd.phoneCall);
        v.async.flushMicrotasks();
        expect(stateOf(v).phase, VoicePhase.interrupted);
        expect(stateOf(v).interruption, Interruption.phoneCall);
        expect(stateOf(v).heard, isNull);
        expect(v.mic.cancels, 1);
        expect(v.mic.stops, 0);
      });
    });
  });

  group('when speech recognition is down', () {
    test('the turn ends as voice down and the person is left to type', () {
      withVoice(mic: FakeMicrophone()..transcriptionDown = true, (v) {
        talkFor(v, const Duration(seconds: 2));
        release(v);
        expect(stateOf(v).phase, VoicePhase.interrupted);
        expect(stateOf(v).interruption, Interruption.voiceDown);
      });
    });

    test('it stops listening again on its own', () {
      withVoice(mic: FakeMicrophone()..transcriptionDown = true, (v) {
        talkFor(v, const Duration(seconds: 2));
        release(v);
        v.async.elapse(const Duration(seconds: 30));
        expect(v.mic.starts, 1);
        expect(v.container.read(handsFreeProvider), isFalse);
      });
    });
  });

  test('recordings are wrapped as 16 kHz mono WAV', () {
    final wav = wavFromPcm16(Uint8List.fromList([0, 0, 1, 0]), sampleRate: 16000);
    expect(String.fromCharCodes(wav.sublist(0, 4)), 'RIFF');
    expect(String.fromCharCodes(wav.sublist(8, 12)), 'WAVE');
    expect(wav.length, 48);
    expect(wav.buffer.asByteData().getUint32(24, Endian.little), 16000);
  });
}

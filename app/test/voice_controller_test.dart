import 'dart:typed_data';

import 'package:fake_async/fake_async.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/voice/application/voice_controller.dart';
import 'package:sahayak/features/voice/data/microphone.dart';
import 'package:sahayak/features/voice/data/platform_speech.dart';

import 'fake_microphone.dart';

typedef Voice = ({ProviderContainer container, FakeMicrophone mic, FakeAsync async});

void main() {
  void withVoice(void Function(Voice v) body, {FakeMicrophone? mic}) {
    fakeAsync((async) {
      final fake = mic ?? FakeMicrophone();
      final container = ProviderContainer(overrides: [microphoneProvider.overrideWithValue(fake)]);
      container.listen(voiceControllerProvider, (_, _) {});
      async.flushMicrotasks();
      body((container: container, mic: fake, async: async));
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

  group('permission', () {
    test('goes straight to ready when the microphone is already allowed', () {
      withVoice((v) => expect(stateOf(v).phase, VoicePhase.ready));
    });

    test('explains why the microphone is needed before the system prompt', () {
      withVoice((v) {
        expect(stateOf(v).phase, VoicePhase.explainPermission);
        expect(v.mic.permissionRequests, 0);
      }, mic: FakeMicrophone(granted: false));
    });

    test('becomes ready once the user allows the microphone', () {
      withVoice((v) {
        controllerOf(v).allowMicrophone();
        v.async.flushMicrotasks();
        expect(stateOf(v).phase, VoicePhase.ready);
        expect(v.mic.permissionRequests, 1);
      }, mic: FakeMicrophone(granted: false));
    });

    test('shows denied after the first refusal', () {
      withVoice((v) {
        controllerOf(v).allowMicrophone();
        v.async.flushMicrotasks();
        expect(stateOf(v).phase, VoicePhase.denied);
      }, mic: FakeMicrophone(granted: false, grantOnRequest: false));
    });

    test('shows blocked with settings guidance after a second refusal', () {
      withVoice((v) {
        controllerOf(v).allowMicrophone();
        v.async.flushMicrotasks();
        controllerOf(v).allowMicrophone();
        v.async.flushMicrotasks();
        expect(stateOf(v).phase, VoicePhase.blocked);
      }, mic: FakeMicrophone(granted: false, grantOnRequest: false));
    });

    test('a browser without speech recognition says so and never listens', () {
      withVoice((v) {
        press(v);
        expect(stateOf(v).phase, VoicePhase.unsupported);
        expect(v.mic.starts, 0);
      }, mic: FakeMicrophone()..supported = false);
    });

    test('ignores the speak button until the microphone is allowed', () {
      withVoice((v) {
        press(v);
        expect(stateOf(v).phase, VoicePhase.explainPermission);
        expect(v.mic.starts, 0);
      }, mic: FakeMicrophone(granted: false));
    });
  });

  group('a turn', () {
    test('tapping the button listens', () {
      withVoice((v) {
        press(v);
        expect(stateOf(v).phase, VoicePhase.listening);
        expect(v.mic.recording, isTrue);
      });
    });

    test('tapping again after speaking hands the recording on', () {
      withVoice((v) {
        talkFor(v, const Duration(seconds: 2));
        release(v);
        expect(stateOf(v).phase, VoicePhase.processing);
        expect(stateOf(v).heard?.audio, [1, 2, 3]);
      });
    });

    test('words recognised so far count as speech when no level is reported', () {
      withVoice((v) {
        press(v);
        v.mic.hear('mere pati');
        v.async.elapse(const Duration(seconds: 1));
        release(v);
        expect(stateOf(v).phase, VoicePhase.processing);
        expect(stateOf(v).heard?.transcript, 'mere pati');
      });
    });

    test('partial words are shown while listening', () {
      withVoice((v) {
        press(v);
        v.mic.hear('mere pati');
        expect(stateOf(v).partial, 'mere pati');
      });
    });

    test('recognised words keep the no-answer timer from firing', () {
      withVoice((v) {
        press(v);
        v.async.elapse(const Duration(seconds: 4));
        v.mic.hear('mere');
        v.async.elapse(const Duration(milliseconds: 1500));
        expect(stateOf(v).phase, VoicePhase.listening);
      });
    });

    test('two seconds of quiet after speaking sends the turn by itself', () {
      withVoice((v) {
        press(v);
        v.mic.hear('mere pati guzar gaye');
        v.async.elapse(const Duration(seconds: 2));
        v.async.flushMicrotasks();
        expect(stateOf(v).phase, VoicePhase.processing);
        expect(stateOf(v).heard?.transcript, 'mere pati guzar gaye');
      });
    });

    test('a turn that comes back empty is treated as nothing heard', () {
      withVoice((v) {
        v.mic.audio = null;
        talkFor(v, const Duration(seconds: 1));
        release(v);
        expect(stateOf(v).phase, VoicePhase.noSpeech);
      });
    });

    test('the live level follows the voice while listening', () {
      withVoice((v) {
        press(v);
        v.mic.speak(0.8);
        expect(stateOf(v).level, 0.8);
      });
    });

    test('the user can cancel listening without sending anything', () {
      withVoice((v) {
        press(v);
        v.mic.hear('mere');
        controllerOf(v).cancelListening();
        v.async.flushMicrotasks();
        expect(stateOf(v).phase, VoicePhase.ready);
        expect(v.mic.stops, 0);
      });
    });

    test('tapping again without any speech says nothing was heard', () {
      withVoice((v) {
        press(v);
        v.mic.silence();
        v.async.elapse(const Duration(seconds: 2));
        release(v);
        expect(stateOf(v).phase, VoicePhase.noSpeech);
        expect(stateOf(v).heard, isNull);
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

    test('speaking keeps listening open until the speaker goes quiet', () {
      withVoice((v) {
        press(v);
        v.async.elapse(const Duration(seconds: 4));
        v.mic.speak();
        v.async.elapse(const Duration(milliseconds: 1500));
        expect(stateOf(v).phase, VoicePhase.listening);
      });
    });

    test('a very long turn is sent after a minute', () {
      withVoice((v) {
        press(v);
        for (var i = 0; i < 60; i++) {
          v.mic.speak();
          v.async.elapse(const Duration(seconds: 1));
        }
        expect(stateOf(v).phase, VoicePhase.processing);
      });
    });

    test('the user can speak again after a turn is handled', () {
      withVoice((v) {
        talkFor(v, const Duration(seconds: 1));
        release(v);
        controllerOf(v).finishProcessing();
        expect(stateOf(v).phase, VoicePhase.ready);
        press(v);
        expect(stateOf(v).phase, VoicePhase.listening);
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

    test('tapping the button after a call cut does not send anything', () {
      withVoice((v) {
        talkFor(v, const Duration(seconds: 1));
        v.mic.end(CaptureEnd.phoneCall);
        v.async.flushMicrotasks();
        release(v);
        expect(stateOf(v).phase, VoicePhase.interrupted);
        expect(v.mic.stops, 0);
      });
    });

    test('leaving the app while listening stops and discards the turn', () {
      withVoice((v) {
        talkFor(v, const Duration(seconds: 1));
        controllerOf(v).appPaused();
        v.async.flushMicrotasks();
        expect(stateOf(v).interruption, Interruption.background);
        expect(v.mic.recording, isFalse);
      });
    });

    test('unplugging earphones while listening is reported', () {
      withVoice((v) {
        press(v);
        v.mic.end(CaptureEnd.deviceChanged);
        v.async.flushMicrotasks();
        expect(stateOf(v).interruption, Interruption.deviceChanged);
      });
    });

    test('speech recognition losing the internet is reported', () {
      withVoice((v) {
        press(v);
        v.mic.end(CaptureEnd.offline);
        v.async.flushMicrotasks();
        expect(stateOf(v).interruption, Interruption.offline);
      });
    });

    test('a microphone that fails to start is reported', () {
      withVoice((v) {
        v.mic.failOnStart = true;
        press(v);
        expect(stateOf(v).phase, VoicePhase.interrupted);
        expect(stateOf(v).interruption, Interruption.failed);
      });
    });

    test('the user can speak again right after an interruption', () {
      withVoice((v) {
        press(v);
        v.mic.end(CaptureEnd.phoneCall);
        v.async.flushMicrotasks();
        press(v);
        expect(stateOf(v).phase, VoicePhase.listening);
        expect(v.mic.starts, 2);
      });
    });

    test('the silence timer does not fire after an interruption', () {
      withVoice((v) {
        press(v);
        v.mic.end(CaptureEnd.phoneCall);
        v.async.flushMicrotasks();
        v.async.elapse(const Duration(seconds: 10));
        expect(stateOf(v).interruption, Interruption.phoneCall);
      });
    });

    test('leaving the app while idle changes nothing', () {
      withVoice((v) {
        controllerOf(v).appPaused();
        expect(stateOf(v).phase, VoicePhase.ready);
      });
    });
  });

  group('platform speech errors', () {
    test('a lost connection means offline', () {
      expect(captureEndForSpeechError('network', appWasInterrupted: false), CaptureEnd.offline);
    });

    test('losing the audio right after the app was interrupted means a call', () {
      expect(
        captureEndForSpeechError('error_audio', appWasInterrupted: true),
        CaptureEnd.phoneCall,
      );
    });

    test('losing the audio without an interruption is a mic failure', () {
      expect(
        captureEndForSpeechError('audio-capture', appWasInterrupted: false),
        CaptureEnd.failed,
      );
    });

    test('no speech is not an interruption', () {
      expect(captureEndForSpeechError('no-speech', appWasInterrupted: false), isNull);
    });

    test('android and decibel levels both map onto zero to one', () {
      expect(levelFromPlatform(-2), 0);
      expect(levelFromPlatform(10), 1);
      expect(levelFromPlatform(-25), 0.5);
    });
  });

  test('microphone levels in decibels map onto zero to one', () {
    expect(levelFromDecibels(-160), 0);
    expect(levelFromDecibels(-25), 0.5);
    expect(levelFromDecibels(3), 1);
    expect(levelFromDecibels(double.nan), 0);
  });

  test('recordings are wrapped as 16 kHz mono WAV', () {
    final wav = wavFromPcm16(Uint8List.fromList([0, 0, 1, 0]), sampleRate: 16000);
    expect(String.fromCharCodes(wav.sublist(0, 4)), 'RIFF');
    expect(String.fromCharCodes(wav.sublist(8, 12)), 'WAVE');
    expect(wav.length, 48);
    expect(wav.buffer.asByteData().getUint32(24, Endian.little), 16000);
  });
}

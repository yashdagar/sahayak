import '../application/voice_controller.dart';

enum VoiceTone { calm, warning, problem }

enum VoiceAction { allowMicrophone, retryPermission, speakAgain }

class VoiceCopy {
  const VoiceCopy(this.title, this.hindi, {this.tone = VoiceTone.calm, this.action});

  final String title;
  final String hindi;
  final VoiceTone tone;
  final VoiceAction? action;
}

const callCutMessage = 'That looks like your voice got cut off due to the call.';

VoiceCopy voiceCopyFor(VoiceState state, {required bool web}) => switch (state.phase) {
  VoicePhase.checking => const VoiceCopy('Getting the microphone ready', 'माइक तैयार हो रहा है।'),
  VoicePhase.explainPermission => const VoiceCopy(
    'Sahayak needs your microphone to hear you',
    'आपकी बात सुनने के लिए सहायक को माइक चाहिए। अगले बॉक्स में "Allow" दबाइए।',
    action: VoiceAction.allowMicrophone,
  ),
  VoicePhase.requestingPermission => const VoiceCopy(
    'Tap "Allow" on the box that opened',
    'खुले हुए बॉक्स में "Allow" दबाइए।',
  ),
  VoicePhase.denied => const VoiceCopy(
    'The microphone was not allowed',
    'माइक के बिना हम आपकी बात नहीं सुन पाएँगे। फिर से कोशिश कीजिए।',
    tone: VoiceTone.problem,
    action: VoiceAction.retryPermission,
  ),
  VoicePhase.blocked =>
    web
        ? const VoiceCopy(
            'The microphone is blocked for this site',
            'ऊपर पते के पास ताले के निशान पर दबाइए और माइक चालू कीजिए।',
            tone: VoiceTone.problem,
            action: VoiceAction.retryPermission,
          )
        : const VoiceCopy(
            'The microphone is turned off for Sahayak',
            'फ़ोन की Settings में जाकर Sahayak के लिए माइक चालू कीजिए।',
            tone: VoiceTone.problem,
            action: VoiceAction.retryPermission,
          ),
  VoicePhase.ready => const VoiceCopy('Hold the button and speak', 'बटन दबाकर रखिए और बोलिए।'),
  VoicePhase.listening => const VoiceCopy('Listening', 'मैं सुन रहा हूँ, बोलते रहिए।'),
  VoicePhase.tooShort => const VoiceCopy(
    'Keep holding the button while you speak',
    'बोलते समय बटन दबाकर रखिए, बात पूरी होने पर छोड़िए।',
    tone: VoiceTone.warning,
  ),
  VoicePhase.noSpeech => const VoiceCopy(
    'I could not hear anything',
    'कुछ सुनाई नहीं दिया, फिर से बोलिए।',
    tone: VoiceTone.warning,
  ),
  VoicePhase.processing => const VoiceCopy(
    'Got your voice',
    'आपकी आवाज़ मिल गई। समझने वाला हिस्सा अगले अपडेट में आएगा।',
    action: VoiceAction.speakAgain,
  ),
  VoicePhase.interrupted => switch (state.interruption) {
    Interruption.phoneCall => const VoiceCopy(
      callCutMessage,
      'लगता है कॉल आने से आपकी आवाज़ कट गई। कॉल के बाद फिर से बोलिए।',
      tone: VoiceTone.warning,
    ),
    Interruption.background => const VoiceCopy(
      'Recording stopped when you left the app',
      'ऐप से बाहर जाने पर रिकॉर्डिंग रुक गई। फिर से बोलिए।',
      tone: VoiceTone.warning,
    ),
    Interruption.deviceChanged => const VoiceCopy(
      'Your earphones or microphone changed',
      'हेडफ़ोन या माइक बदल गया। फिर से बोलिए।',
      tone: VoiceTone.warning,
    ),
    Interruption.failed || null => const VoiceCopy(
      'The microphone stopped working',
      'माइक ने काम करना बंद कर दिया। फिर से कोशिश कीजिए।',
      tone: VoiceTone.problem,
    ),
  },
};

import 'dart:async';
import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/config/env.dart';
import '../../../core/connectivity/connectivity_controller.dart';
import '../../../core/language/language.dart';
import '../../../core/network/idempotency.dart';
import '../../auth/application/auth_controller.dart';
import '../../auth/data/auth_models.dart';
import '../../voice/application/voice_controller.dart';
import '../../voice/data/speaker.dart';
import '../data/conversation_api.dart';
import '../data/conversation_models.dart';
import '../data/document_picker.dart';
import '../data/document_voice.dart';

enum ChatStatus { starting, ready, sending, waiting, failed }

const sampleDocumentAction = 'sample_document';
const uploadDocumentAction = 'upload_document';

class PendingTurn {
  const PendingTurn(this.text, this.key, [this.action]);

  final String text;
  final String key;
  final Map<String, Object>? action;
}

class ConversationState {
  const ConversationState({
    this.status = ChatStatus.starting,
    this.id,
    this.dialogPhase = 'asking',
    this.lines = const [],
    this.profile = const {},
    this.pending = const {},
    this.unknown = const [],
    this.results = const [],
    this.lastSeq = 0,
    this.unsent,
    this.speakingSeq,
    this.speakingLevel = 0,
    this.problem,
    this.speechMissing = false,
    this.handsFree = false,
    this.nudges = 0,
    this.form,
    this.printable = false,
  });

  final ChatStatus status;
  final String? id;
  final String dialogPhase;
  final List<ChatLine> lines;
  final Map<String, dynamic> profile;
  final Map<String, dynamic> pending;
  final List<String> unknown;
  final List<SchemeOutcome> results;
  final int lastSeq;
  final PendingTurn? unsent;
  final int? speakingSeq;
  final double speakingLevel;
  final ApiException? problem;
  final bool speechMissing;
  final bool handsFree;
  final int nudges;
  final OpenedForm? form;
  final bool printable;

  bool get finished => dialogPhase == 'done' || dialogPhase == 'cancelled';
  bool get speaking => speakingSeq != null;

  ConversationState copyWith({
    ChatStatus? status,
    String? id,
    String? dialogPhase,
    List<ChatLine>? lines,
    Map<String, dynamic>? profile,
    Map<String, dynamic>? pending,
    List<String>? unknown,
    List<SchemeOutcome>? results,
    int? lastSeq,
    PendingTurn? Function()? unsent,
    int? Function()? speakingSeq,
    double? speakingLevel,
    ApiException? Function()? problem,
    bool? speechMissing,
    bool? handsFree,
    int? nudges,
    OpenedForm? Function()? form,
    bool? printable,
  }) => ConversationState(
    status: status ?? this.status,
    id: id ?? this.id,
    dialogPhase: dialogPhase ?? this.dialogPhase,
    lines: lines ?? this.lines,
    profile: profile ?? this.profile,
    pending: pending ?? this.pending,
    unknown: unknown ?? this.unknown,
    results: results ?? this.results,
    lastSeq: lastSeq ?? this.lastSeq,
    unsent: unsent != null ? unsent() : this.unsent,
    speakingSeq: speakingSeq != null ? speakingSeq() : this.speakingSeq,
    speakingLevel: speakingLevel ?? this.speakingLevel,
    problem: problem != null ? problem() : this.problem,
    speechMissing: speechMissing ?? this.speechMissing,
    handsFree: handsFree ?? this.handsFree,
    nudges: nudges ?? this.nudges,
    form: form != null ? form() : this.form,
    printable: printable ?? this.printable,
  );
}

const echoSettle = Duration(milliseconds: 600);

const didNotCatch = ChatLine(
  who: Who.agent,
  text: 'माफ़ कीजिए, मैं समझ नहीं पाया। कृपया फिर से बोलिए।',
  english: 'Sorry, I did not catch that. Please say it again.',
  kind: 'sorry',
);

const couldNotSend = ChatLine(
  who: Who.agent,
  text: 'माफ़ कीजिए, यह नहीं हो पाया। कृपया फिर से कोशिश कीजिए।',
  english: 'Sorry, that did not go through. Please try again.',
  kind: 'sorry',
);

const areYouThere = ChatLine(
  who: Who.agent,
  text: 'क्या आप वहाँ हैं? सवाल फिर से सुनना हो तो "फिर से" बोलिए।',
  english: 'Are you there? Say "repeat" to hear the question again.',
  kind: 'nudge',
);

final conversationApiProvider = Provider<ConversationApi>(
  (ref) => HttpConversationApi(apiBaseUrl()),
);

final formVoiceProvider = NotifierProvider<FormVoice, bool>(FormVoice.new);

class FormVoice extends Notifier<bool> {
  @override
  bool build() => false;

  void set({required bool on}) => state = on;
}

final speakerProvider = Provider<Speaker>((ref) {
  final speaker = SarvamSpeaker(ref.watch(speechApiProvider));
  ref.onDispose(speaker.stop);
  return speaker;
});

final conversationControllerProvider = NotifierProvider<ConversationController, ConversationState>(
  ConversationController.new,
);

class ConversationController extends Notifier<ConversationState> {
  ConversationApi get _api => ref.read(conversationApiProvider);
  Speaker get _speaker => ref.read(speakerProvider);
  StreamSubscription<double>? _speakerLevels;
  Timer? _listenTimer;
  String? _startKey;

  @override
  ConversationState build() {
    final userId = ref.watch(authControllerProvider.select((s) => s.value?.user.id));
    ref.listen(connectivityProvider, (previous, next) {
      final back = next.status == NetworkStatus.online || next.status == NetworkStatus.restored;
      if (back && state.status == ChatStatus.waiting) unawaited(_resumeAfterOutage());
    });
    ref.listen(voiceControllerProvider, _onVoice);
    _speakerLevels = _speaker.levels.listen((level) {
      if (state.speaking) state = state.copyWith(speakingLevel: level);
    });
    ref.onDispose(() {
      _listenTimer?.cancel();
      unawaited(_speakerLevels?.cancel());
    });
    if (userId != null) unawaited(Future.microtask(resume));
    return const ConversationState();
  }

  Future<void> resume() async {
    if (!ref.mounted) return;
    state = const ConversationState();
    try {
      final page = await _authed(_api.current);
      if (!ref.mounted) return;
      if (page == null || _isClosed(page)) {
        await begin();
        return;
      }
      state = state.copyWith(id: page.id, status: ChatStatus.ready);
      _apply(page, speak: false);
    } on ApiException catch (e) {
      _failed(e);
    }
  }

  Future<void> begin() async {
    if (!ref.mounted) return;
    state = const ConversationState();
    unawaited(_speaker.stop());
    final key = _startKey ??= newIdempotencyKey();
    try {
      final page = await _authed((token) => _api.start(token, key));
      if (!ref.mounted) return;
      _startKey = null;
      state = state.copyWith(id: page.id, status: ChatStatus.ready);
      _apply(page, speak: true);
    } on ApiException catch (e) {
      _failed(e);
    }
  }

  Future<void> send(String text, {bool masked = false}) async {
    final words = text.trim();
    if (words.isEmpty) return;
    await _send(words, shown: masked ? '•' * words.length : null);
  }

  Future<void> choose(ChoiceOption option) async {
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    await _send(option.inLanguage(language.name), action: {'type': 'choose', 'ordinal': option.n});
  }

  Future<void> shareSample(String doc) async {
    if (state.id == null) return;
    if (state.status == ChatStatus.sending || state.status == ChatStatus.waiting) return;
    final turn = PendingTurn('', newIdempotencyKey(), {'type': sampleDocumentAction, 'doc': doc});
    state = state.copyWith(status: ChatStatus.sending, unsent: () => turn, problem: () => null);
    await _stopSpeaking();
    await ref.read(voiceControllerProvider.notifier).cancelListening();
    await _deliver(turn);
  }

  Future<void> uploadDocument(String doc, PickedDocument file) async {
    if (state.id == null) return;
    if (state.status == ChatStatus.sending || state.status == ChatStatus.waiting) return;
    final turn = PendingTurn('', newIdempotencyKey(), {
      'type': uploadDocumentAction,
      'doc': doc,
      'bytes': file.bytes,
      'name': file.name,
    });
    state = state.copyWith(status: ChatStatus.sending, unsent: () => turn, problem: () => null);
    await _stopSpeaking();
    await ref.read(voiceControllerProvider.notifier).cancelListening();
    await _deliver(turn);
  }

  Future<void> change(String field) => _send('', action: {'type': 'change', 'field': field});

  Future<void> _send(String words, {Map<String, Object>? action, String? shown}) async {
    if (state.id == null) return;
    if (state.status == ChatStatus.sending || state.status == ChatStatus.waiting) return;
    await _stopSpeaking();
    await ref.read(voiceControllerProvider.notifier).cancelListening();
    final turn = PendingTurn(words, newIdempotencyKey(), action);
    state = state.copyWith(
      status: ChatStatus.sending,
      nudges: 0,
      lines: [
        ...state.lines,
        if (words.isNotEmpty) ChatLine(who: Who.user, text: shown ?? words),
      ],
      unsent: () => turn,
      problem: () => null,
    );
    await _deliver(turn);
  }

  Future<void> _deliver(PendingTurn turn) async {
    final id = state.id!;
    try {
      final action = turn.action;
      final page = await _authed(
        (token) => switch (action?['type']) {
          sampleDocumentAction => _api.sampleDocument(
            token,
            id,
            action!['doc']! as String,
            turn.key,
          ),
          uploadDocumentAction => _api.uploadDocument(
            token,
            id,
            action!['doc']! as String,
            action['bytes']! as Uint8List,
            action['name']! as String,
            turn.key,
          ),
          _ => _api.turn(token, id, turn.text, turn.key, action: action),
        },
      );
      if (!ref.mounted) return;
      state = state.copyWith(status: ChatStatus.ready, unsent: () => null);
      _apply(page, speak: true);
    } on ApiException catch (e) {
      if (!ref.mounted) return;
      if (e.isNetwork) {
        ref.read(connectivityProvider.notifier).reportFailure();
        state = state.copyWith(status: ChatStatus.waiting);
        return;
      }
      state = state.copyWith(status: ChatStatus.ready, unsent: () => null, problem: () => e);
      final isDocument = {
        sampleDocumentAction,
        uploadDocumentAction,
      }.contains(turn.action?['type']);
      await _speak([isDocument ? couldNotSend : didNotCatch]);
    }
  }

  Future<void> _resumeAfterOutage() async {
    final turn = state.unsent;
    if (state.id == null) {
      await resume();
    } else if (turn != null) {
      state = state.copyWith(status: ChatStatus.sending);
      await _deliver(turn);
    } else {
      state = state.copyWith(status: ChatStatus.ready);
    }
  }

  void _failed(ApiException e) {
    if (!ref.mounted) return;
    if (e.isNetwork) {
      ref.read(connectivityProvider.notifier).reportFailure();
      state = state.copyWith(status: ChatStatus.waiting, problem: () => e);
      return;
    }
    state = state.copyWith(status: ChatStatus.failed, problem: () => e);
  }

  bool _isClosed(ConversationPage page) =>
      (page.phase == 'done' || page.phase == 'cancelled') && !page.hasOpenApplication;

  Future<T> _authed<T>(Future<T> Function(String token) call) => withSession(ref, call);

  void absorb(List<ConversationEvent> events) {
    final id = state.id;
    if (id == null || events.isEmpty) return;
    _apply(ConversationPage(id: id, phase: state.dialogPhase, events: events), speak: false);
  }

  void _apply(ConversationPage page, {required bool speak}) {
    final fresh = page.events.where((e) => e.seq > state.lastSeq).toList()
      ..sort((a, b) => a.seq.compareTo(b.seq));
    if (fresh.isEmpty) return;
    var next = state.copyWith(dialogPhase: page.phase, lastSeq: fresh.last.seq);
    final spoken = <ChatLine>[];
    for (final event in fresh) {
      final p = event.payload;
      switch (event.type) {
        case 'agent.speaking':
          final line = ChatLine(
            who: Who.agent,
            text: p['hi'] as String? ?? '',
            english: p['en'] as String? ?? '',
            kind: p['kind'] as String? ?? '',
            field: p['field'] as String?,
            expects: p['expects'] as String?,
            phase: p['phase'] as String?,
            seq: event.seq,
            input: switch (p['input']) {
              final Map<String, dynamic> m when m.isNotEmpty => InputSpec.fromJson(m),
              _ => null,
            },
            options: [
              for (final o
                  in (p['options'] as List<dynamic>? ?? const []).cast<Map<String, dynamic>>())
                ChoiceOption.fromJson(o),
            ],
          );
          spoken.add(line);
          next = next.copyWith(lines: [...next.lines, line]);
        case 'profile.updated':
          next = next.copyWith(
            profile: (p['profile'] as Map<String, dynamic>?) ?? const {},
            pending: (p['pending'] as Map<String, dynamic>?) ?? const {},
            unknown: (p['unknown'] as List<dynamic>? ?? const []).cast<String>(),
          );
        case 'form.opened':
          next = next.copyWith(form: () => OpenedForm.fromJson(p), printable: false);
        case 'form.ready_for_consent':
          next = next.copyWith(form: () => OpenedForm.fromJson(p));
        case 'form.submitted':
          next = next.copyWith(form: () => OpenedForm.fromJson(p), printable: false);
        case 'form.cancelled':
          next = next.copyWith(form: () => null, printable: false);
        case 'form.fallback':
          next = next.copyWith(printable: true);
        case 'form.field_filled':
          final form = next.form;
          if (form != null) {
            next = next.copyWith(
              form: () => form.fill(p['field'] as String? ?? '', '${p['value'] ?? ''}'),
            );
          }
        case 'eligibility.result':
          next = next.copyWith(
            results: [
              for (final r in (p['results'] as List<dynamic>).cast<Map<String, dynamic>>())
                SchemeOutcome.fromJson(r),
            ],
          );
      }
    }
    state = next;
    if (speak && spoken.isNotEmpty) unawaited(_speak(spoken));
  }

  Future<void> _speak(List<ChatLine> lines) async {
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    for (final line in lines) {
      if (!ref.mounted) return;
      state = state.copyWith(speakingSeq: () => line.seq ?? -1, speakingLevel: 0.4);
      try {
        await _speaker.speak(line.inLanguage(language.name), language: language.speechLocale);
      } on Object {
        break;
      }
      if (!ref.mounted || state.speakingSeq != (line.seq ?? -1)) return;
    }
    if (!ref.mounted) return;
    state = state.copyWith(speakingSeq: () => null, speakingLevel: 0);
    _listenForAnswer();
  }

  void _listenForAnswer() {
    _listenTimer?.cancel();
    _listenTimer = Timer(echoSettle, () {
      if (!ref.mounted || state.speaking) return;
      if (!state.handsFree || state.finished || state.status != ChatStatus.ready) return;
      if (!ref.read(voiceControllerProvider).canListen) return;
      if (_awaitingDocument) return;
      unawaited(ref.read(voiceControllerProvider.notifier).startListening());
    });
  }

  bool get _awaitingDocument {
    for (final line in state.lines.reversed) {
      if (line.who == Who.agent) return line.expects == 'document';
    }
    return false;
  }

  Future<void> _nudge() async {
    final nudges = state.nudges + 1;
    if (nudges >= 3) {
      state = state.copyWith(nudges: nudges, handsFree: false);
      return;
    }
    state = state.copyWith(nudges: nudges);
    if (nudges == 1) {
      await _speak([areYouThere]);
    } else {
      await replay();
    }
  }

  Future<void> replay() async {
    final line = state.lines.lastWhere(
      (l) => l.who == Who.agent,
      orElse: () => const ChatLine(who: Who.user, text: ''),
    );
    if (line.who != Who.agent) return;
    await _stopSpeaking();
    await _speak([line]);
  }

  Future<void> _stopSpeaking() async {
    if (!state.speaking) return;
    state = state.copyWith(speakingSeq: () => null, speakingLevel: 0);
    await _speaker.stop();
  }

  void _onVoice(VoiceState? previous, VoiceState next) {
    if (ref.read(authControllerProvider).value == null) return;
    if (ref.read(formVoiceProvider)) return;
    if (next.phase == VoicePhase.listening && previous?.phase != VoicePhase.listening) {
      state = state.copyWith(handsFree: true);
      unawaited(_stopSpeaking());
      return;
    }
    if (next.interruption == Interruption.voiceDown &&
        previous?.interruption != Interruption.voiceDown) {
      state = state.copyWith(handsFree: false);
      return;
    }
    if (next.phase == VoicePhase.noAnswer && previous?.phase != VoicePhase.noAnswer) {
      ref.read(voiceControllerProvider.notifier).claim();
      unawaited(_nudge());
      return;
    }
    if (next.phase != VoicePhase.processing || previous?.phase == VoicePhase.processing) return;
    final voice = ref.read(voiceControllerProvider.notifier);
    final words = next.heard?.transcript?.trim() ?? '';
    voice.finishProcessing();
    if (words.isEmpty) {
      state = state.copyWith(speechMissing: true);
      unawaited(_speak([didNotCatch]));
      return;
    }
    state = state.copyWith(speechMissing: false);
    unawaited(_hear(words));
  }

  Future<void> _hear(String words) async {
    final ask = state.lines.where((l) => l.who == Who.agent).lastOrNull;
    final input = ask?.input;
    final command = ask?.expects == 'document' && input != null ? documentVoice(words) : null;
    if (command == null || input == null) return send(words);
    final source = pickSourceOf(command);
    if (source == null) return shareSample(input.doc);
    final file = await ref.read(documentPickerProvider).pick(source);
    if (file == null || !ref.mounted) return;
    await uploadDocument(input.doc, file);
  }
}

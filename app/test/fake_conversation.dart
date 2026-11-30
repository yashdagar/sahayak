import 'dart:typed_data';
import 'dart:async';

import 'package:sahayak/features/auth/data/auth_models.dart';
import 'package:sahayak/features/conversation/data/conversation_api.dart';
import 'package:sahayak/features/conversation/data/conversation_models.dart';
import 'package:sahayak/features/voice/data/speaker.dart';

typedef Reply = List<(String, Map<String, dynamic>)> Function(String text);

Map<String, dynamic> says(
  String hi,
  String en, {
  String kind = 'question',
  String? field,
  String phase = 'asking',
}) => {'kind': kind, 'hi': hi, 'en': en, 'phase': phase, 'field': ?field};

const greetingHi = 'नमस्ते! मैं सहायक हूँ। आपकी उम्र कितनी है?';
const greetingEn = 'Namaste! I am Sahayak. How old are you?';

List<(String, Map<String, dynamic>)> readbackOf(String text) => [
  (
    'agent.speaking',
    says(
      'मैंने समझा: $text। क्या यह सही है?',
      'I understood: $text. Is that right?',
      kind: 'readback',
      phase: 'readback',
    ),
  ),
  (
    'profile.updated',
    {
      'profile': <String, dynamic>{},
      'pending': {'age': 64},
      'unknown': <String>[],
    },
  ),
];

class FakeConversationApi implements ConversationApi {
  final log = <ConversationEvent>[];
  final turns = <String>[];
  final keys = <String>[];
  final _answered = <String, ConversationPage>{};
  int starts = 0;
  int currents = 0;
  bool offline = false;
  bool loseResponse = false;
  int expiredCalls = 0;
  ApiException? failNext;
  String phase = 'asking';
  Reply reply = readbackOf;
  ConversationPage? resumable;

  int get _seq => log.isEmpty ? 0 : log.last.seq;

  List<ConversationEvent> _emit(List<(String, Map<String, dynamic>)> events) {
    final out = <ConversationEvent>[];
    for (final (type, payload) in events) {
      final event = ConversationEvent(seq: _seq + 1, type: type, payload: payload);
      log.add(event);
      out.add(event);
    }
    return out;
  }

  Future<void> _guard() async {
    if (offline) throw const ApiException(ApiProblem.unreachable);
    if (expiredCalls > 0) {
      expiredCalls--;
      throw const ApiException(ApiProblem.unknown, status: 401);
    }
    final failure = failNext;
    if (failure != null) {
      failNext = null;
      throw failure;
    }
  }

  ConversationPage _page(List<ConversationEvent> events) =>
      ConversationPage(id: 'c1', phase: phase, events: events);

  @override
  Future<ConversationPage?> current(String token) async {
    await _guard();
    currents++;
    return resumable;
  }

  @override
  Future<ConversationPage> start(String token, String key) async {
    await _guard();
    keys.add(key);
    starts++;
    log.clear();
    return _page(
      _emit([('agent.speaking', says(greetingHi, greetingEn, kind: 'greeting', field: 'name'))]),
    );
  }

  final actions = <Map<String, Object>>[];
  final samples = <String>[];
  final sampleKeys = <String>[];
  Completer<void>? sampleHold;

  @override
  Future<ConversationPage> sampleDocument(String token, String id, String doc, String key) async {
    sampleKeys.add(key);
    await sampleHold?.future;
    await _guard();
    samples.add(doc);
    return _page(
      _emit([
        ('docs.received', {'doc': doc, 'source': 'demo'}),
        ('agent.speaking', says('दस्तावेज़ मिल गया।', 'Got the document.')),
      ]),
    );
  }

  final uploads = <(String, String, int)>[];

  @override
  Future<ConversationPage> uploadDocument(
    String token,
    String id,
    String doc,
    Uint8List bytes,
    String filename,
    String key,
  ) async {
    await _guard();
    uploads.add((doc, filename, bytes.length));
    return _page(
      _emit([
        ('docs.received', {'doc': doc, 'source': 'demo'}),
        ('agent.speaking', says('दस्तावेज़ मिल गया।', 'Got the document.')),
      ]),
    );
  }

  @override
  Future<ConversationPage> turn(
    String token,
    String id,
    String text,
    String key, {
    Map<String, Object>? action,
  }) async {
    keys.add(key);
    if (action != null) actions.add(action);
    final seen = _answered[key];
    if (seen != null) return seen;
    if (loseResponse) {
      loseResponse = false;
      turns.add(text);
      _answered[key] = _page(_emit(reply(text)));
      throw const ApiException(ApiProblem.unreachable);
    }
    await _guard();
    turns.add(text);
    return _answered[key] = _page(_emit(reply(text)));
  }
}

class FakeSpeaker implements Speaker {
  final spoken = <String>[];
  final languages = <String>[];
  int stops = 0;
  bool fail = false;
  Completer<void>? hold;
  final _levels = StreamController<double>.broadcast(sync: true);

  void level(double value) => _levels.add(value);

  @override
  Stream<double> get levels => _levels.stream;

  @override
  Future<void> speak(String text, {required String language}) async {
    if (fail) throw StateError('no voice');
    spoken.add(text);
    languages.add(language);
    final wait = hold;
    if (wait != null) await wait.future;
  }

  @override
  Future<void> stop() async {
    stops++;
    final wait = hold;
    if (wait != null && !wait.isCompleted) wait.complete();
  }
}

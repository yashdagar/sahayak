import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/app.dart';
import 'package:sahayak/core/config/features.dart';
import 'package:sahayak/core/connectivity/connectivity_controller.dart';
import 'package:sahayak/core/design/theme.dart';
import 'package:sahayak/core/language/language.dart';
import 'package:sahayak/core/network/session_store.dart';
import 'package:sahayak/features/auth/application/auth_controller.dart';
import 'package:sahayak/features/auth/data/auth_api.dart';
import 'package:sahayak/features/auth/data/auth_models.dart';
import 'package:sahayak/features/auth/data/password_keeper.dart';
import 'package:sahayak/features/conversation/application/conversation_controller.dart';
import 'package:sahayak/features/conversation/data/document_picker.dart';
import 'package:sahayak/features/voice/application/voice_controller.dart';

import 'fake_conversation.dart';
import 'fake_microphone.dart';

const kamla = AppUser(id: 'u1', name: 'Kamla Devi', email: 'kamla@example.com');

Session sessionFor(AppUser user, [String refresh = 'refresh-1']) =>
    Session(user: user, accessToken: 'access', refreshToken: refresh);

class FakeHealthProbe implements HealthProbe {
  FakeHealthProbe([this.result = const Duration(milliseconds: 50)]);

  Duration? result;
  int calls = 0;

  @override
  Future<Duration?> ping() async {
    calls++;
    return result;
  }
}

class FakeDocumentPicker implements DocumentPicker {
  FakeDocumentPicker([this.file]);

  PickedDocument? file;
  final asked = <PickSource>[];

  @override
  Future<PickedDocument?> pick(PickSource source) async {
    asked.add(source);
    return file;
  }
}

class FakePasswordKeeper implements PasswordKeeper {
  FakePasswordKeeper([this.login]);

  SavedLogin? login;
  final kept = <SavedLogin>[];

  @override
  Future<bool> keep({required String email, required String password, required String name}) async {
    kept.add((email: email, password: password));
    return true;
  }

  @override
  Future<SavedLogin?> saved() async => login;
}

class FakeAuthApi implements AuthApi {
  final said = <String>[];
  bool sayFails = false;

  final accounts = <String, (AppUser, String)>{};
  final validRefresh = <String, AppUser>{};
  final loggedOut = <String>[];
  int calls = 0;
  ApiException? nextError;
  bool unreachable = false;

  void addAccount(AppUser user, String password) => accounts[user.email] = (user, password);

  int _issued = 0;

  Session _issue(AppUser user) {
    final token = 'refresh-${++_issued}';
    validRefresh[token] = user;
    return sessionFor(user, token);
  }

  void _maybeFail() {
    final e = nextError;
    if (e != null) {
      nextError = null;
      throw e;
    }
  }

  @override
  Future<Session> login({required String email, required String password}) async {
    calls++;
    _maybeFail();
    final entry = accounts[email.toLowerCase()];
    if (entry == null || entry.$2 != password) {
      throw const ApiException(ApiProblem.wrongLogin, status: 401);
    }
    return _issue(entry.$1);
  }

  @override
  Future<Session> signup({
    required String name,
    required String email,
    required String password,
  }) async {
    calls++;
    _maybeFail();
    if (accounts.containsKey(email.toLowerCase())) {
      throw const ApiException(ApiProblem.emailTaken, status: 409);
    }
    final user = AppUser(id: 'u${accounts.length + 1}', name: name, email: email.toLowerCase());
    addAccount(user, password);
    return _issue(user);
  }

  @override
  Future<Session> refresh(String refreshToken) async {
    if (unreachable) throw const ApiException(ApiProblem.unreachable);
    final user = validRefresh.remove(refreshToken);
    if (user == null) throw const ApiException(ApiProblem.unknown, status: 401);
    return _issue(user);
  }

  @override
  Future<void> logout(String refreshToken) async => loggedOut.add(refreshToken);

  final resetRequests = <String>[];
  final resetTokens = <String, String>{};

  @override
  Future<void> forgotPassword(String email) async {
    calls++;
    _maybeFail();
    resetRequests.add(email);
  }

  @override
  Future<Session> resetPassword({required String token, required String password}) async {
    calls++;
    _maybeFail();
    final email = resetTokens.remove(token);
    final entry = email == null ? null : accounts[email];
    if (entry == null) throw const ApiException(ApiProblem.linkExpired, status: 400);
    addAccount(entry.$1, password);
    return _issue(entry.$1);
  }

  final readings = <Understood>[];
  final understood = <String>[];

  @override
  Future<String> sayEmail({required String email, required String language}) async {
    said.add(email);
    if (sayFails) throw const ApiException(ApiProblem.unreachable);
    return 'spoken ${email.replaceAll('@', ' at ').replaceAll('.', ' dot ')}';
  }

  @override
  Future<Understood> understand({
    required String ask,
    required String question,
    required String heard,
    required String language,
    List<String> options = const [],
  }) async {
    understood.add(heard);
    if (readings.isEmpty) {
      throw const ApiException(ApiProblem.understandingUnavailable, status: 503);
    }
    return readings.removeAt(0);
  }
}

Future<(FakeAuthApi, MemorySessionStore)> pumpApp(
  WidgetTester tester, {
  FakeAuthApi? api,
  MemorySessionStore? store,
  FakeHealthProbe? probe,
  FakeMicrophone? mic,
  AppLanguage? language = AppLanguage.en,
  MemoryLanguageStore? languageStore,
  bool reduceMotion = true,
  FakeConversationApi? conversations,
  FakeSpeaker? speaker,
  FakePasswordKeeper? keeper,
  DocumentPicker? picker,
  ServerFeatures features = const ServerFeatures(passwordReset: true),
  List<Override> overrides = const [],
}) async {
  AppText.useGoogleFonts = false;
  tester.view.physicalSize = const Size(1170, 2532);
  tester.view.devicePixelRatio = 3;
  addTearDown(tester.view.reset);
  if (reduceMotion) {
    tester.platformDispatcher.accessibilityFeaturesTestValue = const FakeAccessibilityFeatures(
      disableAnimations: true,
    );
    addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
  }
  final fakeApi = api ?? FakeAuthApi();
  final fakeStore = store ?? MemorySessionStore();
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        authApiProvider.overrideWithValue(fakeApi),
        sessionStoreProvider.overrideWithValue(fakeStore),
        healthProbeProvider.overrideWithValue(probe ?? FakeHealthProbe()),
        microphoneProvider.overrideWithValue(mic ?? FakeMicrophone()),
        initialLanguageProvider.overrideWithValue(language),
        languageStoreProvider.overrideWithValue(languageStore ?? MemoryLanguageStore(language)),
        conversationApiProvider.overrideWithValue(conversations ?? FakeConversationApi()),
        speakerProvider.overrideWithValue(speaker ?? FakeSpeaker()),
        passwordKeeperProvider.overrideWithValue(keeper ?? FakePasswordKeeper()),
        documentPickerProvider.overrideWithValue(picker ?? FakeDocumentPicker()),
        serverFeaturesProvider.overrideWith((ref) async => features),
        ...overrides,
      ],
      child: const SahayakApp(),
    ),
  );
  await tester.pumpAndSettle();
  return (fakeApi, fakeStore);
}

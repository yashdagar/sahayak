import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

enum AppLanguage {
  hi('हिन्दी', 'Hindi'),
  en('English', 'अंग्रेज़ी');

  const AppLanguage(this.nativeName, this.otherName);

  final String nativeName;
  final String otherName;

  Locale get locale => Locale(name);

  String get speechLocale => '$name-IN';

  String get recognitionLocale => '${name}_IN';

  static AppLanguage? fromCode(String? code) =>
      AppLanguage.values.where((l) => l.name == code).firstOrNull;
}

abstract interface class LanguageStore {
  Future<AppLanguage?> read();
  Future<void> write(AppLanguage language);
}

class PrefsLanguageStore implements LanguageStore {
  static const _key = 'sahayak.language';

  @override
  Future<AppLanguage?> read() async =>
      AppLanguage.fromCode((await SharedPreferences.getInstance()).getString(_key));

  @override
  Future<void> write(AppLanguage language) async =>
      (await SharedPreferences.getInstance()).setString(_key, language.name);
}

class MemoryLanguageStore implements LanguageStore {
  MemoryLanguageStore([this.saved]);

  AppLanguage? saved;

  @override
  Future<AppLanguage?> read() async => saved;

  @override
  Future<void> write(AppLanguage language) async => saved = language;
}

final languageStoreProvider = Provider<LanguageStore>((ref) => PrefsLanguageStore());

final initialLanguageProvider = Provider<AppLanguage?>((ref) => null);

class LanguageController extends Notifier<AppLanguage?> {
  @override
  AppLanguage? build() => ref.read(initialLanguageProvider);

  Future<void> choose(AppLanguage language) async {
    state = language;
    await ref.read(languageStoreProvider).write(language);
  }
}

final languageControllerProvider = NotifierProvider<LanguageController, AppLanguage?>(
  LanguageController.new,
);

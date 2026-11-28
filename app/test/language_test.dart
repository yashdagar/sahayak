import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/language/language.dart';
import 'package:sahayak/core/network/session_store.dart';

import 'helpers.dart';

Map<String, Object?> arb(String code) =>
    jsonDecode(File('lib/l10n/app_$code.arb').readAsStringSync()) as Map<String, Object?>;

Future<void> tapText(WidgetTester tester, String text) async {
  await tester.ensureVisible(find.text(text).last);
  await tester.tap(find.text(text).last);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('first launch asks for a language before anything else', (tester) async {
    await pumpApp(tester, language: null);

    expect(find.text('अपनी भाषा चुनिए'), findsOneWidget);
    expect(find.text('Choose your language'), findsOneWidget);
    expect(find.text('Speak. We fill the form.'), findsNothing);
  });

  testWidgets('choosing Hindi opens the welcome screen in Hindi and remembers it', (tester) async {
    final store = MemoryLanguageStore();
    await pumpApp(tester, language: null, languageStore: store);

    await tapText(tester, 'हिन्दी');

    expect(find.text('बोलिए, फ़ॉर्म हम भरेंगे।'), findsOneWidget);
    expect(find.text('खाता बनाइए'), findsOneWidget);
    expect(store.saved, AppLanguage.hi);
  });

  testWidgets('a saved Hindi choice skips the picker and opens in Hindi', (tester) async {
    await pumpApp(tester, language: AppLanguage.hi);

    expect(find.text('अपनी भाषा चुनिए'), findsNothing);
    expect(find.text('बोलिए, फ़ॉर्म हम भरेंगे।'), findsOneWidget);
  });

  testWidgets('validation errors appear in the chosen language', (tester) async {
    await pumpApp(tester, language: AppLanguage.hi);
    await tapText(tester, 'मेरा खाता पहले से है');

    await tapText(tester, 'लॉग इन');

    expect(find.text('अपना ईमेल लिखिए'), findsOneWidget);
    expect(find.text('अपना पासवर्ड लिखिए'), findsOneWidget);
  });

  testWidgets('switching to English from home changes the app language and saves it', (
    tester,
  ) async {
    final api = FakeAuthApi();
    api.validRefresh['saved'] = kamla;
    final store = MemorySessionStore();
    await store.writeRefreshToken('saved');
    final languages = MemoryLanguageStore(AppLanguage.hi);
    await pumpApp(
      tester,
      api: api,
      store: store,
      language: AppLanguage.hi,
      languageStore: languages,
    );
    expect(find.text('नमस्ते, Kamla'), findsOneWidget);

    await tester.tap(find.byTooltip('भाषा बदलें'));
    await tester.pumpAndSettle();
    await tapText(tester, 'English');

    expect(find.text('Namaste, Kamla'), findsOneWidget);
    expect(languages.saved, AppLanguage.en);
  });

  test('every English string has a Hindi translation', () {
    final en = arb('en')..removeWhere((k, _) => k.startsWith('@'));
    final hi = arb('hi')..removeWhere((k, _) => k.startsWith('@'));
    const sameInBoth = {'emailHint'};

    expect(hi.keys.toSet(), en.keys.toSet());
    final untranslated = en.keys.where((k) => !sameInBoth.contains(k) && en[k] == hi[k]);
    expect(untranslated, isEmpty);
  });
}

import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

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

  test('every English string has a Hindi translation', () {
    final en = arb('en')..removeWhere((k, _) => k.startsWith('@'));
    final hi = arb('hi')..removeWhere((k, _) => k.startsWith('@'));
    const sameInBoth = {'emailHint'};

    expect(hi.keys.toSet(), en.keys.toSet());
    final untranslated = en.keys.where((k) => !sameInBoth.contains(k) && en[k] == hi[k]);
    expect(untranslated, isEmpty);
  });
}

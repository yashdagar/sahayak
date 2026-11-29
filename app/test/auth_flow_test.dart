import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/network/session_store.dart';

import 'helpers.dart';

Finder field(String label) =>
    find.ancestor(of: find.text(label), matching: find.byType(Column)).first;

Future<void> enter(WidgetTester tester, String label, String value) async {
  await tester.enterText(
    find.descendant(of: field(label), matching: find.byType(EditableText)),
    value,
  );
}

Future<void> answerStep(WidgetTester tester, String label, String value) async {
  await enter(tester, label, value);
  await tapText(tester, 'Next');
}

Future<void> tapText(WidgetTester tester, String text) async {
  await tester.ensureVisible(find.text(text).last);
  await tester.tap(find.text(text).last);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('correct credentials open the home screen with the user name', (tester) async {
    final api = FakeAuthApi()..addAccount(kamla, 'Gaon2026pension');
    await pumpApp(tester, api: api);
    await tapText(tester, 'I already have an account');

    await enter(tester, 'Email', 'kamla@example.com');
    await enter(tester, 'Password', 'Gaon2026pension');
    await tapText(tester, 'Log in');

    expect(find.text('Namaste, Kamla'), findsOneWidget);
  });

  testWidgets('a wrong password shows the server message and stays on login', (tester) async {
    final api = FakeAuthApi()..addAccount(kamla, 'Gaon2026pension');
    await pumpApp(tester, api: api);
    await tapText(tester, 'I already have an account');

    await enter(tester, 'Email', 'kamla@example.com');
    await enter(tester, 'Password', 'Wrong2026pass');
    await tapText(tester, 'Log in');

    expect(find.text('Email or password is incorrect.'), findsOneWidget);
    expect(find.text('Welcome back'), findsOneWidget);
  });

  testWidgets('a new account lands on home and keeps the session', (tester) async {
    final (_, store) = await pumpApp(tester);
    await tapText(tester, 'Create account');

    await answerStep(tester, 'Full name', 'Ramesh Yadav');
    await answerStep(tester, 'Email', 'ramesh@example.com');
    await answerStep(tester, 'Password', 'Kheti2026farm');
    await tapText(tester, 'Create account');

    expect(find.text('Namaste, Ramesh'), findsOneWidget);
    expect(await store.readRefreshToken(), isNotNull);
  });

  testWidgets('a duplicate email shows the server message and asks for the email again', (
    tester,
  ) async {
    final api = FakeAuthApi()..addAccount(kamla, 'Gaon2026pension');
    await pumpApp(tester, api: api);
    await tapText(tester, 'Create account');

    await answerStep(tester, 'Full name', 'Kamla Devi');
    await answerStep(tester, 'Email', 'kamla@example.com');
    await answerStep(tester, 'Password', 'Another2026pass');
    await tapText(tester, 'Create account');

    expect(find.text('An account with this email already exists.'), findsOneWidget);
    expect(find.byType(EditableText), findsOneWidget);
    expect(find.text('Email'), findsOneWidget);
  });

  testWidgets('an expired saved session is cleared and shows welcome', (tester) async {
    final store = MemorySessionStore();
    await store.writeRefreshToken('expired');

    await pumpApp(tester, store: store);

    expect(find.text('Speak. We fill the form.'), findsOneWidget);
    expect(await store.readRefreshToken(), isNull);
  });

  testWidgets('logging out returns to welcome and revokes the session', (tester) async {
    final api = FakeAuthApi();
    api.validRefresh['saved'] = kamla;
    final store = MemorySessionStore();
    await store.writeRefreshToken('saved');
    await pumpApp(tester, api: api, store: store);

    await tester.tap(find.byTooltip('Log out'));
    await tester.pumpAndSettle();

    expect(find.text('Speak. We fill the form.'), findsOneWidget);
    expect(api.loggedOut, isNotEmpty);
    expect(await store.readRefreshToken(), isNull);
  });

  testWidgets('a saved session survives the server being down when the app opens', (tester) async {
    final api = FakeAuthApi()..unreachable = true;
    api.validRefresh['saved'] = kamla;
    final store = MemorySessionStore();
    await store.writeRefreshToken('saved');
    final probe = FakeHealthProbe(null);
    await pumpApp(tester, api: api, store: store, probe: probe);

    expect(find.text('Connecting to Sahayak'), findsOneWidget);
    expect(await store.readRefreshToken(), 'saved');

    api.unreachable = false;
    probe.result = const Duration(milliseconds: 40);
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();

    expect(find.text('Namaste, Kamla'), findsOneWidget);
  });
}

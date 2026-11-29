import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/core/network/session_store.dart';
import 'package:sahayak/features/auth/data/auth_models.dart';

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
  testWidgets('a signed-out visitor lands on the welcome screen', (tester) async {
    await pumpApp(tester);

    expect(find.text('Speak. We fill the form.'), findsOneWidget);
    expect(find.text('Create account'), findsOneWidget);
  });

  testWidgets('login with empty fields shows errors and does not call the server', (tester) async {
    final (api, _) = await pumpApp(tester);
    await tapText(tester, 'I already have an account');

    await tapText(tester, 'Log in');

    expect(find.text('Enter your email'), findsOneWidget);
    expect(find.text('Enter your password'), findsOneWidget);
    expect(api.calls, 0);
  });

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

  testWidgets('signup asks for one detail at a time, starting with the name', (tester) async {
    await pumpApp(tester);
    await tapText(tester, 'Create account');

    expect(find.text('What is your full name?'), findsOneWidget);
    expect(find.text('Full name'), findsOneWidget);
    expect(find.text('Email'), findsNothing);
    expect(find.text('Password'), findsNothing);
  });

  testWidgets('a typed name is kept and the email is asked next', (tester) async {
    await pumpApp(tester);
    await tapText(tester, 'Create account');

    await answerStep(tester, 'Full name', 'Kamla Devi');

    expect(find.text('Kamla Devi'), findsOneWidget);
    expect(find.text('Email'), findsOneWidget);
    expect(find.text('Full name'), findsOneWidget);
    expect(find.byType(EditableText), findsOneWidget);
  });

  testWidgets('signup ticks password rules as the user types', (tester) async {
    await pumpApp(tester);
    await tapText(tester, 'Create account');
    await answerStep(tester, 'Full name', 'Kamla Devi');
    await answerStep(tester, 'Email', 'kamla@example.com');

    await enter(tester, 'Password', 'short');
    await tester.pump();
    final before = tester.widgetList(find.text('At least 8 characters')).length;
    await enter(tester, 'Password', 'Gaon2026pension');
    await tester.pump();

    expect(before, 1);
    expect(find.text('A letter and a number'), findsOneWidget);
  });

  testWidgets('signup rejects a password that breaks the rules before calling the server', (
    tester,
  ) async {
    final (api, _) = await pumpApp(tester);
    await tapText(tester, 'Create account');
    await answerStep(tester, 'Full name', 'Kamla Devi');
    await answerStep(tester, 'Email', 'kamla@example.com');

    await answerStep(tester, 'Password', 'password');

    expect(api.calls, 0);
    expect(find.text('Create account'), findsNothing);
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

  testWidgets('a saved session reopens straight to home', (tester) async {
    final api = FakeAuthApi();
    api.validRefresh['saved'] = kamla;
    final store = MemorySessionStore();
    await store.writeRefreshToken('saved');

    await pumpApp(tester, api: api, store: store);

    expect(find.text('Namaste, Kamla'), findsOneWidget);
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

  testWidgets('a network failure on login shows a connection message', (tester) async {
    final api = FakeAuthApi()..nextError = const ApiException(ApiProblem.unreachable);
    await pumpApp(tester, api: api);
    await tapText(tester, 'I already have an account');

    await enter(tester, 'Email', 'kamla@example.com');
    await enter(tester, 'Password', 'Gaon2026pension');
    await tapText(tester, 'Log in');

    expect(
      find.text('Could not reach Sahayak. Check your internet and try again.'),
      findsOneWidget,
    );
    expect(find.text('Connecting to Sahayak'), findsOneWidget);
  });

  testWidgets('forgot password says plainly that no link was sent', (tester) async {
    await pumpApp(tester);
    await tapText(tester, 'I already have an account');
    await tapText(tester, 'Forgot password?');

    await enter(tester, 'Email', 'kamla@example.com');
    await tapText(tester, 'Send reset link');

    expect(find.textContaining('We could not send a reset link right now'), findsOneWidget);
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

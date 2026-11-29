import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:sahayak/core/design/components/inline_message.dart';
import 'package:sahayak/core/design/theme.dart';
import 'package:sahayak/features/applications/application/application_controller.dart';
import 'package:sahayak/features/applications/data/application_models.dart';
import 'package:sahayak/features/applications/presentation/complaint_screen.dart';
import 'package:sahayak/features/auth/data/auth_models.dart';
import 'package:sahayak/l10n/app_localizations.dart';

const letter = GrievanceLetter(
  reference: 'GRV-261130-000123',
  letterHi: 'सेवा में, पैसा नहीं मिला है।',
  letterEn: 'To, I have not received the money.',
);

class Drafts {
  final asked = <(String, GrievanceCategory, String)>[];
  final downloads = <String>[];
}

Future<Drafts> openComplaint(
  WidgetTester tester, {
  Locale locale = const Locale('en'),
  bool drafts = true,
  bool saves = true,
  bool canSave = true,
}) async {
  final seen = Drafts();
  tester.view.physicalSize = const Size(900, 3200);
  tester.view.devicePixelRatio = 2;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        canSaveFileProvider.overrideWithValue(canSave),
        grievanceDrafterProvider.overrideWithValue((id, category, note) async {
          seen.asked.add((id, category, note));
          if (!drafts) throw const ApiException(ApiProblem.unreachable);
          return letter;
        }),
        grievanceDownloaderProvider.overrideWithValue((id, category, note, name) async {
          seen.downloads.add(name);
          return saves;
        }),
      ],
      child: MaterialApp(
        theme: buildAppTheme(),
        locale: locale,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          ...GlobalMaterialLocalizations.delegates,
        ],
        supportedLocales: AppLocalizations.supportedLocales,
        home: const ComplaintScreen(id: 'a1'),
      ),
    ),
  );
  await tester.pump(const Duration(milliseconds: 300));
  return seen;
}

void main() {
  testWidgets('the person picks the problem from five plain choices', (tester) async {
    await openComplaint(tester);

    expect(find.text('What is the problem?'), findsOneWidget);
    expect(find.text('The money has not come'), findsOneWidget);
    expect(find.text('Someone asked for a bribe'), findsOneWidget);
    expect(find.text('Something else'), findsOneWidget);
  });

  testWidgets('a choice and the typed note are sent and the letter is shown', (tester) async {
    final seen = await openComplaint(tester);

    await tester.enterText(find.byType(TextField), 'Three months now');
    await tester.tap(find.text('The money has not come'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(seen.asked, [('a1', GrievanceCategory.paymentNotReceived, 'Three months now')]);
    expect(find.text('Your letter is ready'), findsOneWidget);
    expect(find.text('GRV-261130-000123'), findsOneWidget);
    expect(find.text('To, I have not received the money.'), findsOneWidget);
  });

  testWidgets('the letter is shown in Hindi when the app is in Hindi', (tester) async {
    await openComplaint(tester, locale: const Locale('hi'));

    await tester.tap(find.text('पैसा नहीं आया'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('सेवा में, पैसा नहीं मिला है।'), findsOneWidget);
    expect(find.text('पत्र डाउनलोड करें'), findsOneWidget);
  });

  testWidgets('the letter downloads under the complaint number', (tester) async {
    final seen = await openComplaint(tester);

    await tester.tap(find.text('It is stuck for many days'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    await tester.ensureVisible(find.text('Download the letter'));
    await tester.tap(find.text('Download the letter'));
    await tester.pump();

    expect(seen.downloads, ['complaint-GRV-261130-000123.pdf']);
  });

  testWidgets('a letter that cannot be written says so and keeps the choices', (tester) async {
    await openComplaint(tester, drafts: false);

    await tester.tap(find.text('My details are wrong'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Your letter is ready'), findsNothing);
    expect(find.text('What is the problem?'), findsOneWidget);
    expect(find.byType(InlineMessage), findsOneWidget);
  });

  testWidgets('the person can go back and change the problem', (tester) async {
    await openComplaint(tester);

    await tester.tap(find.text('Something else'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    await tester.ensureVisible(find.text('Change the problem'));
    await tester.tap(find.text('Change the problem'));
    await tester.pump();

    expect(find.text('What is the problem?'), findsOneWidget);
  });

  testWidgets('a letter that cannot be saved says so', (tester) async {
    await openComplaint(tester, saves: false);

    await tester.tap(find.text('Something else'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    await tester.ensureVisible(find.text('Download the letter'));
    await tester.tap(find.text('Download the letter'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Could not save the file'), findsOneWidget);
  });

  testWidgets('the download button is hidden where files cannot be saved', (tester) async {
    await openComplaint(tester, canSave: false);

    await tester.tap(find.text('Something else'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Copy the letter'), findsOneWidget);
    expect(find.text('Download the letter'), findsNothing);
  });

  testWidgets('the note is capped at two hundred characters', (tester) async {
    await openComplaint(tester);

    await tester.enterText(find.byType(TextField), 'a' * 250);

    expect(tester.widget<TextField>(find.byType(TextField)).controller!.text.length, 200);
  });
}

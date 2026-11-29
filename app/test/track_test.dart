import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:sahayak/core/design/theme.dart';
import 'package:sahayak/features/applications/application/application_controller.dart';
import 'package:sahayak/features/applications/data/application_models.dart';
import 'package:sahayak/features/applications/presentation/receipt_screen.dart';
import 'package:sahayak/l10n/app_localizations.dart';

const submitted = ApplicationForm(
  id: 'a1',
  schemeId: 'up_income_certificate',
  titleEn: 'Income certificate',
  titleHi: 'आय प्रमाण पत्र',
  status: ApplicationStatus.submitted,
  reference: 'SHY-261129-123456',
  fields: [],
);

TrackStatus track({required bool certificateReady}) => TrackStatus(
  reference: 'SHY-261129-123456',
  simulated: true,
  certificateReady: certificateReady,
  steps: [
    TrackStep(labelEn: 'Submitted', labelHi: 'जमा हुआ', done: true, at: DateTime(2026, 11, 29)),
    const TrackStep(labelEn: 'Block verification', labelHi: 'ब्लॉक जाँच', done: false),
  ],
);

Future<List<(DocumentKind, String)>> openReceipt(
  WidgetTester tester, {
  required bool certificateReady,
  bool saves = true,
}) async {
  final downloads = <(DocumentKind, String)>[];
  tester.view.physicalSize = const Size(900, 3200);
  tester.view.devicePixelRatio = 2;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        oneApplicationProvider('a1').overrideWith((ref) async => submitted),
        trackProvider('a1').overrideWith((ref) async => track(certificateReady: certificateReady)),
        documentDownloaderProvider.overrideWithValue((id, kind, name) async {
          downloads.add((kind, name));
          return saves;
        }),
      ],
      child: MaterialApp(
        theme: buildAppTheme(),
        locale: const Locale('en'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: const ReceiptScreen(id: 'a1'),
      ),
    ),
  );
  await tester.pump(const Duration(milliseconds: 300));
  await tester.pump(const Duration(milliseconds: 300));
  return downloads;
}

void main() {
  testWidgets('a submitted application shows where it stands with each step', (tester) async {
    await openReceipt(tester, certificateReady: false);

    expect(find.text('Where it stands'), findsOneWidget);
    expect(find.text('Submitted'), findsOneWidget);
    expect(find.text('Block verification'), findsOneWidget);
  });

  testWidgets('the acknowledgement downloads under the application number', (tester) async {
    final downloads = await openReceipt(tester, certificateReady: false);

    await tester.ensureVisible(find.text('Download your acknowledgement'));
    await tester.tap(find.text('Download your acknowledgement'));
    await tester.pump();

    expect(downloads, [(DocumentKind.acknowledgement, 'acknowledgement-SHY-261129-123456.pdf')]);
    expect(find.text('Download your certificate'), findsNothing);
  });

  testWidgets('the certificate button appears only once it is ready', (tester) async {
    final downloads = await openReceipt(tester, certificateReady: true);

    await tester.ensureVisible(find.text('Download your certificate'));
    await tester.tap(find.text('Download your certificate'));
    await tester.pump();

    expect(downloads, [(DocumentKind.certificate, 'certificate-SHY-261129-123456.pdf')]);
  });

  testWidgets('a download that cannot be saved says so', (tester) async {
    await openReceipt(tester, certificateReady: false, saves: false);

    await tester.ensureVisible(find.text('Download your acknowledgement'));
    await tester.tap(find.text('Download your acknowledgement'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Could not save the file'), findsOneWidget);
  });
}

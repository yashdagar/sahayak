import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/applications/presentation/application_parts.dart';
import 'package:sahayak/l10n/app_localizations.dart';

void main() {
  testWidgets('true and false values show as yes and no', (tester) async {
    late AppLocalizations l;
    await tester.pumpWidget(
      MaterialApp(
        locale: const Locale('en'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: Builder(
          builder: (context) {
            l = AppLocalizations.of(context);
            return const SizedBox();
          },
        ),
      ),
    );
    expect(choiceLabel('other_pension', 'false', l), l.valueNo);
    expect(choiceLabel('other_pension', 'true', l), l.valueYes);
  });
}

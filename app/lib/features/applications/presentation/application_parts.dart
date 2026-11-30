import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/compact.dart';
import '../../../core/design/components/page_scaffold.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../../conversation/presentation/conversation_view.dart';
import '../data/application_models.dart';
import '../../../core/design/components/app_icon.dart';
import '../../../core/design/components/tick_mark.dart';
import '../../../core/design/components/mascot.dart';

String choiceLabel(String field, String choice, AppLocalizations l) => switch ((field, choice)) {
  (_, 'female') => l.valueWoman,
  (_, 'male') => l.valueMan,
  ('farmer_type', 'small') => l.choiceSmallFarmer,
  ('farmer_type', 'other') => l.choiceOtherFarmer,
  (_, 'other') => l.choiceOther,
  (_, 'general') => l.choiceGeneral,
  (_, 'obc') => l.choiceObc,
  (_, 'sc') => l.choiceSc,
  (_, 'st') => l.choiceSt,
  (_, 'rural') => l.valueVillage,
  (_, 'urban') => l.valueTown,
  (_, 'true') => l.valueYes,
  (_, 'false') => l.valueNo,
  _ => choice,
};

String shownValue(FormFieldInfo field, AppLocalizations l, BuildContext context) =>
    formValue(field.id, field.value ?? '', l, context);

String formValue(String field, String value, AppLocalizations l, BuildContext context) {
  if (value.isEmpty) return value;
  if (field == 'annual_income') {
    final amount = int.tryParse(value);
    if (amount != null) return l.valueRupees(indianNumber(amount));
  }
  if (RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(value)) {
    final date = DateTime.tryParse(value);
    if (date != null) return DateFormat.yMMMd(l.localeName).format(date);
  }
  return choiceLabel(field, value, l);
}

String sectionLabel(String section, AppLocalizations l) => switch (section) {
  'applicant' => l.sectionApplicant,
  'family' => l.sectionFamily,
  'address' => l.sectionAddress,
  'bank' => l.sectionBank,
  'land' => l.sectionLand,
  'contact' => l.sectionContact,
  _ => section,
};

class StatusPill extends StatelessWidget {
  const StatusPill(this.status, {super.key});

  final ApplicationStatus status;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final (label, color, bg) = switch (status) {
      ApplicationStatus.collecting => (
        l.statusCollecting,
        AppColors.textPrimary,
        AppColors.accentSoft,
      ),
      ApplicationStatus.review => (l.statusReview, AppColors.textPrimary, AppColors.accentSoft),
      ApplicationStatus.submitted => (l.statusSubmitted, AppColors.success, AppColors.successSoft),
      ApplicationStatus.cancelled => (
        l.statusCancelled,
        AppColors.textSecondary,
        AppColors.surfaceMuted,
      ),
    };
    return Pill(label: label, color: color, background: bg);
  }
}

class FormProgress extends StatelessWidget {
  const FormProgress({super.key, required this.form});

  final ApplicationForm form;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final all = form.toFill;
    final done = all.where((f) => f.filled).length;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(AppRadius.pill),
          child: TweenAnimationBuilder<double>(
            tween: Tween(end: form.progress),
            duration: AppMotion.slow,
            curve: AppMotion.curve,
            builder: (context, v, _) => LinearProgressIndicator(
              value: v,
              minHeight: 6,
              color: AppColors.ink,
              backgroundColor: AppColors.surfaceMuted,
            ),
          ),
        ),
        const SizedBox(height: AppSpace.xs),
        Text(l.applicationProgress(done, all.length), style: AppText.caption),
      ],
    );
  }
}

class FilledFields extends StatelessWidget {
  const FilledFields({super.key, required this.form, this.open = false});

  final ApplicationForm form;
  final bool open;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final sections = <String>[];
    for (final f in form.fields) {
      if (!sections.contains(f.section)) sections.add(f.section);
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (final section in sections)
          if (form.fields.where((f) => f.section == section && (f.filled || f.atPortal))
              case final shown when shown.isNotEmpty)
            FoldSection(
              key: ValueKey('$section-$open'),
              title: sectionLabel(section, l),
              summary: l.filledCount(shown.where((f) => f.filled).length),
              open: open,
              child: FactGrid(
                changeLabel: l.signupChange,
                facts: [
                  for (final field in shown)
                    Fact(
                      label: field.label(hindi: hindi),
                      value: field.filled ? shownValue(field, l, context) : l.applicationAtPortal,
                      muted: !field.filled,
                    ),
                ],
              ),
            ),
      ],
    );
  }
}

class EmptyState extends StatelessWidget {
  const EmptyState({
    super.key,
    required this.icon,
    required this.title,
    required this.body,
    this.action,
    this.animation,
  });

  final Glyph icon;
  final String title;
  final String body;
  final Widget? action;
  final AppAnimation? animation;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.xxl),
    child: Column(
      children: [
        if (animation == AppAnimation.receiptStamp)
          const LetterMark(glyph: Glyph.receipt, done: true, size: 96)
        else
          const Mascot(size: 150),
        const SizedBox(height: AppSpace.md),
        Text(title, style: AppText.heading, textAlign: TextAlign.center),
        const SizedBox(height: AppSpace.xs),
        Text(
          body,
          style: AppText.body.copyWith(color: AppColors.textSecondary),
          textAlign: TextAlign.center,
        ),
        if (action != null) ...[const SizedBox(height: AppSpace.lg), action!],
      ],
    ),
  );
}

class LetterMark extends StatelessWidget {
  const LetterMark({super.key, required this.glyph, this.done = false, this.size = 96});

  final Glyph glyph;
  final bool done;
  final double size;

  @override
  Widget build(BuildContext context) => SizedBox(
    width: size,
    height: size,
    child: Stack(
      clipBehavior: Clip.none,
      alignment: Alignment.center,
      children: [
        AppIcon(glyph, size: size * 0.74, tint: const Color(0xFF2A2A30)),
        if (done)
          Positioned(
            right: -size * 0.04,
            bottom: size * 0.02,
            child: TickMark(size: size * 0.38),
          ),
      ],
    ),
  );
}

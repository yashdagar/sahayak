import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/components/page_scaffold.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../core/platform/browser.dart';
import '../../../l10n/app_localizations.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../conversation/data/conversation_models.dart';
import '../application/application_controller.dart';
import 'application_parts.dart';

class SchemesScreen extends ConsumerWidget {
  const SchemesScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final results = ref.watch(conversationControllerProvider.select((s) => s.results));
    final problem = ref.watch(applicationControllerProvider.select((s) => s.problem));
    final order = {
      SchemeStatus.eligible: 0,
      SchemeStatus.missingProof: 1,
      SchemeStatus.notEligible: 2,
    };
    final sorted = [...results]..sort((a, b) => order[a.status]!.compareTo(order[b.status]!));
    return PageScaffold(
      title: l.schemesTitle,
      children: [
        if (problem != null) ...[
          InlineMessage(message: problem.message(l)),
          const SizedBox(height: AppSpace.sm),
        ],
        if (sorted.isEmpty)
          EmptyState(
            icon: Icons.search_rounded,
            title: l.schemesTitle,
            body: l.schemesEmpty,
            action: AppButton(label: l.backToHome, onPressed: () => context.go('/home')),
          )
        else
          for (final result in sorted) _SchemeDetail(result),
      ],
    );
  }
}

class _SchemeDetail extends ConsumerWidget {
  const _SchemeDetail(this.result);

  final SchemeOutcome result;

  Future<void> _apply(BuildContext context, WidgetRef ref) async {
    final open = ref.read(conversationControllerProvider).form;
    if (open == null || open.schemeId != result.id) {
      final started = await ref.read(applicationControllerProvider.notifier).start(result.id);
      if (!started) return;
    }
    if (context.mounted) await context.push('/application');
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final saving = ref.watch(applicationControllerProvider.select((s) => s.saving));
    final openScheme = ref.watch(conversationControllerProvider.select((s) => s.form?.schemeId));
    final (label, color, bg) = switch (result.status) {
      SchemeStatus.eligible => (l.qualify, AppColors.success, AppColors.successSoft),
      SchemeStatus.missingProof => (l.documentNeeded, AppColors.textPrimary, AppColors.accentSoft),
      SchemeStatus.notEligible => (l.notEligible, AppColors.textSecondary, AppColors.surfaceMuted),
    };
    final reasons = hindi ? result.reasonsHi : result.reasonsEn;
    final documents = hindi ? result.documentsHi : result.documentsEn;
    final benefit = hindi ? result.benefitHi : result.benefitEn;
    return Container(
      margin: const EdgeInsets.only(bottom: AppSpace.md),
      padding: const EdgeInsets.all(AppSpace.md),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(AppRadius.lg),
        border: Border.all(
          color: result.status == SchemeStatus.eligible ? AppColors.success : AppColors.border,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(hindi ? result.nameHi : result.nameEn, style: AppText.heading),
          const SizedBox(height: AppSpace.xs),
          Pill(label: label, color: color, background: bg),
          if (result.status == SchemeStatus.eligible) ...[
            const SizedBox(height: AppSpace.sm),
            Text(l.schemeQualifyBody, style: AppText.body),
          ],
          if (benefit.isNotEmpty) ...[
            SectionTitle(l.schemeBenefit),
            Text(benefit, style: AppText.body),
          ],
          if (reasons.isNotEmpty) ...[
            SectionTitle(l.schemeWhyNot),
            for (final r in reasons) _Bullet(r),
          ],
          if (documents.isNotEmpty) ...[
            SectionTitle(l.schemeDocuments),
            for (final d in documents) _Bullet(d),
          ],
          if (result.chooseOneOf.isNotEmpty) ...[
            const SizedBox(height: AppSpace.sm),
            Text(l.onlyOnePension, style: AppText.caption),
          ],
          const SizedBox(height: AppSpace.md),
          if (result.status == SchemeStatus.eligible)
            AppButton(
              label: openScheme == result.id ? l.openForm : l.schemeApply,
              loading: saving,
              onPressed: () => _apply(context, ref),
            ),
          if (result.sourceUrl.isNotEmpty)
            AppButton.ghost(
              label: l.schemeSource,
              icon: Icons.open_in_new_rounded,
              onPressed: () => openLink(result.sourceUrl),
            ),
        ],
      ),
    );
  }
}

class _Bullet extends StatelessWidget {
  const _Bullet(this.text);

  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: AppSpace.xxs),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Padding(
          padding: EdgeInsets.only(top: 9, right: AppSpace.xs),
          child: CircleAvatar(radius: 3, backgroundColor: AppColors.textSecondary),
        ),
        Expanded(child: Text(text, style: AppText.body)),
      ],
    ),
  );
}

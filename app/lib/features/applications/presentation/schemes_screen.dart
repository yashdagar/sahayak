import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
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
import '../../../core/design/components/app_icon.dart';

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
      animation: AppAnimation.schemesFound,
      title: l.schemesTitle,
      children: [
        if (problem != null) ...[
          InlineMessage(message: problem.message(l)),
          const SizedBox(height: AppSpace.sm),
        ],
        if (sorted.isEmpty)
          EmptyState(
            icon: Glyph.search,
            animation: AppAnimation.schemesFound,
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
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(child: Text(hindi ? result.nameHi : result.nameEn, style: AppText.heading)),
              const SizedBox(width: AppSpace.xs),
              Pill(label: label, color: color, background: bg),
            ],
          ),
          if (benefit.isNotEmpty) _Line(icon: Glyph.payments, text: benefit),
          if (reasons.isNotEmpty)
            _Line(icon: Glyph.info, text: '${l.schemeWhyNot}: ${reasons.join(', ')}'),
          if (documents.isNotEmpty)
            _Line(icon: Glyph.description, text: '${l.schemeDocuments}: ${documents.join(', ')}'),
          if (result.chooseOneOf.isNotEmpty) ...[
            const SizedBox(height: AppSpace.xs),
            Text(l.onlyOnePension, style: AppText.caption),
          ],
          if (result.status == SchemeStatus.eligible || result.sourceUrl.isNotEmpty) ...[
            const SizedBox(height: AppSpace.sm),
            Row(
              children: [
                if (result.status == SchemeStatus.eligible)
                  Expanded(
                    child: AppButton(
                      label: openScheme == result.id ? l.openForm : l.schemeApply,
                      loading: saving,
                      onPressed: () => _apply(context, ref),
                    ),
                  )
                else
                  const Spacer(),
                if (result.sourceUrl.isNotEmpty) ...[
                  const SizedBox(width: AppSpace.xs),
                  IconButton.outlined(
                    tooltip: l.schemeSource,
                    onPressed: () => openLink(result.sourceUrl),
                    icon: const AppIcon(Glyph.openInNew),
                  ),
                ],
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class _Line extends StatelessWidget {
  const _Line({required this.icon, required this.text});

  final Glyph icon;
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.xs),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(padding: const EdgeInsets.only(top: 2), child: AppIcon(icon, size: 18)),
        const SizedBox(width: AppSpace.xs),
        Expanded(child: Text(text, style: AppText.body)),
      ],
    ),
  );
}

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/components/page_scaffold.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../../auth/data/auth_models.dart';
import '../application/application_controller.dart';
import '../data/application_models.dart';
import 'application_parts.dart';
import '../../../core/design/components/app_icon.dart';

class ApplicationsScreen extends ConsumerWidget {
  const ApplicationsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final mine = ref.watch(myApplicationsProvider);
    return PageScaffold(
      animation: AppAnimation.folderStack,
      title: l.applicationsTitle,
      children: switch (mine) {
        AsyncData(:final value) when value.isEmpty => [
          EmptyState(
            icon: Glyph.folderOpen,
            animation: AppAnimation.folderStack,
            title: l.applicationsEmpty,
            body: l.applicationsEmptyHint,
            action: AppButton(label: l.backToHome, onPressed: () => context.go('/home')),
          ),
        ],
        AsyncData(:final value) => [for (final a in value) _ApplicationTile(a)],
        AsyncError(:final error) => [
          InlineMessage(message: error is ApiException ? error.message(l) : l.errorGeneric),
          const SizedBox(height: AppSpace.sm),
          AppButton.secondary(
            label: l.tryAgain,
            onPressed: () => ref.invalidate(myApplicationsProvider),
          ),
        ],
        _ => [
          const Padding(
            padding: EdgeInsets.only(top: AppSpace.xxl),
            child: Center(child: CircularProgressIndicator(color: AppColors.ink)),
          ),
        ],
      },
    );
  }
}

class _ApplicationTile extends StatelessWidget {
  const _ApplicationTile(this.application);

  final ApplicationSummary application;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final date = DateFormat.yMMMd(l.localeName).format(application.createdAt);
    final open =
        application.status == ApplicationStatus.collecting ||
        application.status == ApplicationStatus.review;
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpace.sm),
      child: Material(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(AppRadius.lg),
        child: InkWell(
          borderRadius: BorderRadius.circular(AppRadius.lg),
          onTap: () => context.push(open ? '/application' : '/applications/${application.id}'),
          child: Container(
            padding: const EdgeInsets.all(AppSpace.md),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(AppRadius.lg),
              border: Border.all(color: AppColors.border),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(application.title(hindi: hindi), style: AppText.bodyStrong),
                      const SizedBox(height: AppSpace.xxs),
                      Text(l.applicationsStarted(date), style: AppText.caption),
                      if (application.reference case final reference?) ...[
                        const SizedBox(height: AppSpace.xxs),
                        Text(reference, style: AppText.label),
                      ],
                      const SizedBox(height: AppSpace.xs),
                      StatusPill(application.status),
                    ],
                  ),
                ),
                const AppIcon(Glyph.chevronRight),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

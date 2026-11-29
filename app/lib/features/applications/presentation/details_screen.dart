import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/compact.dart';
import '../../../core/design/components/page_scaffold.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../conversation/presentation/conversation_view.dart';

class DetailsScreen extends ConsumerWidget {
  const DetailsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final chat = ref.watch(conversationControllerProvider);
    final fields = factFields.where((f) => chat.profile.containsKey(f) || chat.unknown.contains(f));
    final canChange = !chat.finished;
    return PageScaffold(
      animation: AppAnimation.detailsGrid,
      title: l.profileDetails,
      children: [
        if (fields.isEmpty)
          Text(l.profileDetailsEmpty, style: AppText.body.copyWith(color: AppColors.textSecondary))
        else ...[
          if (canChange) ...[
            Text(l.detailsChangeHint, style: AppText.caption),
            const SizedBox(height: AppSpace.sm),
          ],
          FactGrid(
            changeLabel: l.signupChange,
            facts: [
              for (final field in fields)
                Fact(
                  label: factLabel(field, l),
                  value: chat.profile.containsKey(field)
                      ? factValue(field, chat.profile[field], l)
                      : l.notKnown,
                  muted: !chat.profile.containsKey(field),
                  onChange: canChange
                      ? () {
                          unawaited(
                            ref.read(conversationControllerProvider.notifier).change(field),
                          );
                          context.go('/home');
                        }
                      : null,
                ),
            ],
          ),
        ],
      ],
    );
  }
}

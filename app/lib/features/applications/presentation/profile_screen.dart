import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/page_scaffold.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../../auth/application/auth_controller.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../conversation/presentation/conversation_view.dart';
import '../../language/language_screen.dart';

class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final user = ref.watch(authControllerProvider).value?.user;
    final chat = ref.watch(conversationControllerProvider);
    final conversation = ref.read(conversationControllerProvider.notifier);
    return PageScaffold(
      title: l.profileTitle,
      children: [
        if (user != null)
          Row(
            children: [
              CircleAvatar(
                radius: 28,
                backgroundColor: AppColors.accentSoft,
                child: Text(
                  user.firstName.isEmpty ? '?' : user.firstName.characters.first.toUpperCase(),
                  style: AppText.heading,
                ),
              ),
              const SizedBox(width: AppSpace.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(user.name, style: AppText.heading),
                    Text(user.email, style: AppText.caption),
                  ],
                ),
              ),
            ],
          ),
        SectionTitle(l.profileLanguage),
        const LanguageOptions(),
        SectionTitle(l.profileDetails),
        if (chat.profile.isEmpty && chat.unknown.isEmpty)
          Text(l.profileDetailsEmpty, style: AppText.body.copyWith(color: AppColors.textSecondary))
        else
          DetailsList(
            profile: chat.profile,
            unknown: chat.unknown,
            onChange: chat.finished
                ? null
                : (field) {
                    unawaited(conversation.change(field));
                    context.go('/home');
                  },
          ),
        SectionTitle(l.applicationsTitle),
        AppButton.secondary(
          label: l.applicationsTitle,
          icon: Icons.folder_open_rounded,
          onPressed: () => context.push('/applications'),
        ),
        if (chat.results.isNotEmpty) ...[
          const SizedBox(height: AppSpace.xs),
          AppButton.secondary(
            label: l.seeSchemes,
            icon: Icons.list_alt_rounded,
            onPressed: () => context.push('/schemes'),
          ),
        ],
        const SizedBox(height: AppSpace.xs),
        AppButton.secondary(
          label: l.profileNewConversation,
          icon: Icons.refresh_rounded,
          onPressed: () {
            unawaited(conversation.begin());
            context.go('/home');
          },
        ),
        const SizedBox(height: AppSpace.xl),
        AppButton.ghost(
          label: l.logOut,
          icon: Icons.logout_rounded,
          onPressed: () => ref.read(authControllerProvider.notifier).logout(),
        ),
      ],
    );
  }
}

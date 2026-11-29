import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/compact.dart';
import '../../../core/design/components/page_scaffold.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../core/language/language.dart';
import '../../../l10n/app_localizations.dart';
import '../../auth/application/auth_controller.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../conversation/presentation/conversation_view.dart';
import '../../../core/design/components/app_icon.dart';

const _siteUrl = String.fromEnvironment(
  'SITE_URL',
  defaultValue: 'https://sahayak-voice.netlify.app',
);

class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final user = ref.watch(authControllerProvider).value?.user;
    final chat = ref.watch(conversationControllerProvider);
    final fields = factFields.where(chat.profile.containsKey).toList();
    final preview = fields.take(3).map((f) => factValue(f, chat.profile[f], l)).join(' · ');
    return PageScaffold(
      animation: AppAnimation.profileCard,
      title: l.profileTitle,
      children: [
        if (user != null)
          Row(
            children: [
              CircleAvatar(
                radius: 22,
                backgroundColor: AppColors.accentSoft,
                child: Text(
                  user.firstName.isEmpty ? '?' : user.firstName.characters.first.toUpperCase(),
                  style: AppText.bodyStrong,
                ),
              ),
              const SizedBox(width: AppSpace.sm),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(user.name, style: AppText.bodyStrong),
                    Text(user.email, style: AppText.caption, overflow: TextOverflow.ellipsis),
                  ],
                ),
              ),
            ],
          ),
        SectionTitle(l.profileLanguage),
        const _LanguageSwitch(),
        SectionTitle(l.profileDetails),
        if (fields.isEmpty)
          Text(l.profileDetailsEmpty, style: AppText.body.copyWith(color: AppColors.textSecondary))
        else
          SummaryCard(
            icon: Glyph.badge,
            title: l.detailsSummary(fields.length),
            subtitle: preview,
            onTap: () => context.push('/profile/details'),
          ),
        const SizedBox(height: AppSpace.lg),
        ActionList(
          items: [
            ActionItem(
              icon: Glyph.folderOpen,
              label: l.applicationsTitle,
              onTap: () => context.push('/applications'),
            ),
            ActionItem(
              icon: Glyph.send,
              label: l.profileInvite,
              onTap: () async {
                final from = Uri.encodeQueryComponent(user?.firstName ?? '');
                var copied = true;
                try {
                  await Clipboard.setData(ClipboardData(text: '$_siteUrl/invite/?from=$from'));
                } on PlatformException {
                  copied = false;
                }
                if (!context.mounted) return;
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text(copied ? l.profileInviteCopied : l.profileInviteFailed)),
                );
              },
            ),
            if (chat.results.isNotEmpty)
              ActionItem(
                icon: Glyph.listAlt,
                label: l.seeSchemes,
                onTap: () => context.push('/schemes'),
              ),
            ActionItem(
              icon: Glyph.refresh,
              label: l.profileNewConversation,
              onTap: () {
                unawaited(ref.read(conversationControllerProvider.notifier).begin());
                context.go('/home');
              },
            ),
            ActionItem(
              icon: Glyph.logout,
              label: l.logOut,
              danger: true,
              onTap: () => ref.read(authControllerProvider.notifier).logout(),
            ),
          ],
        ),
      ],
    );
  }
}

class _LanguageSwitch extends ConsumerWidget {
  const _LanguageSwitch();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final current = ref.watch(languageControllerProvider);
    return Container(
      padding: const EdgeInsets.all(AppSpace.xxs),
      decoration: BoxDecoration(
        color: AppColors.surfaceMuted,
        borderRadius: BorderRadius.circular(AppRadius.pill),
      ),
      child: Row(
        children: [
          for (final language in AppLanguage.values)
            Expanded(
              child: Semantics(
                button: true,
                selected: language == current,
                child: Material(
                  color: language == current ? AppColors.surface : Colors.transparent,
                  shape: const StadiumBorder(),
                  elevation: language == current ? 1 : 0,
                  child: InkWell(
                    customBorder: const StadiumBorder(),
                    onTap: () => ref.read(languageControllerProvider.notifier).choose(language),
                    child: SizedBox(
                      height: AppSize.touchTarget,
                      child: Center(
                        child: Text(
                          language.nativeName,
                          style: language == current ? AppText.bodyStrong : AppText.body,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

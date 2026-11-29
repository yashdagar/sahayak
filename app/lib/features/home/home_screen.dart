import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/design/components/app_logo.dart';
import '../../core/design/theme.dart';
import '../../core/design/tokens.dart';
import '../auth/application/auth_controller.dart';
import '../../l10n/app_localizations.dart';
import '../conversation/presentation/conversation_view.dart';
import '../language/language_screen.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final user = ref.watch(authControllerProvider).value?.user;
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: AppSize.maxContentWidth + 80),
            child: Column(
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(
                    AppSpace.page,
                    AppSpace.sm,
                    AppSpace.xs,
                    AppSpace.xs,
                  ),
                  child: Row(
                    children: [
                      const AppLogo(),
                      const SizedBox(width: AppSpace.sm),
                      Expanded(
                        child: Text(
                          l.homeGreeting(user?.firstName ?? ''),
                          style: AppText.bodyStrong,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      const LanguageButton(),
                      IconButton(
                        tooltip: l.profileTitle,
                        onPressed: () => context.push('/profile'),
                        icon: const Icon(
                          Icons.person_outline_rounded,
                          color: AppColors.textSecondary,
                        ),
                      ),
                      IconButton(
                        tooltip: l.logOut,
                        onPressed: () => ref.read(authControllerProvider.notifier).logout(),
                        icon: const Icon(Icons.logout_rounded, color: AppColors.textSecondary),
                      ),
                    ],
                  ),
                ),
                const Divider(height: 1, color: AppColors.border),
                const Expanded(child: ConversationView()),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

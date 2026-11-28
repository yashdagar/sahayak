import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/design/assets.dart';
import '../../core/design/components/app_logo.dart';
import '../../core/design/theme.dart';
import '../../core/design/tokens.dart';
import '../auth/application/auth_controller.dart';
import '../voice/presentation/voice_panel.dart';
import '../../l10n/app_localizations.dart';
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
            constraints: const BoxConstraints(maxWidth: AppSize.maxContentWidth),
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(AppSpace.page),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    children: [
                      const AppLogo(),
                      const Spacer(),
                      const LanguageButton(),
                      IconButton(
                        tooltip: l.logOut,
                        onPressed: () => ref.read(authControllerProvider.notifier).logout(),
                        icon: const Icon(Icons.logout_rounded, color: AppColors.textSecondary),
                      ),
                    ],
                  ),
                  const SizedBox(height: AppSpace.xl),
                  Text(l.homeGreeting(user?.firstName ?? ''), style: AppText.title),
                  const SizedBox(height: AppSpace.xxs),
                  Text(l.homePrompt, style: AppText.body.copyWith(color: AppColors.textSecondary)),
                  const SizedBox(height: AppSpace.lg),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(AppRadius.xl),
                    child: AspectRatio(
                      aspectRatio: 16 / 10,
                      child: ColoredBox(
                        color: AppColors.surfaceMuted,
                        child: Image.asset(
                          AppIllustrations.home,
                          fit: BoxFit.cover,
                          excludeFromSemantics: true,
                          errorBuilder: (_, _, _) => const SizedBox.shrink(),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: AppSpace.xl),
                  const VoicePanel(),
                  const SizedBox(height: AppSpace.sm),
                  Text(l.homeHint, textAlign: TextAlign.center, style: AppText.caption),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

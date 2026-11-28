import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/design/assets.dart';
import '../../core/design/components/app_button.dart';
import '../../core/design/components/app_logo.dart';
import '../../core/design/theme.dart';
import '../../core/design/tokens.dart';
import '../auth/application/auth_controller.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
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
                      IconButton(
                        tooltip: 'Log out',
                        onPressed: () => ref.read(authControllerProvider.notifier).logout(),
                        icon: const Icon(Icons.logout_rounded, color: AppColors.textSecondary),
                      ),
                    ],
                  ),
                  const SizedBox(height: AppSpace.xl),
                  Text('Namaste, ${user?.firstName ?? ''}', style: AppText.title),
                  const SizedBox(height: AppSpace.xxs),
                  Text('नमस्ते! बताइए, आपकी क्या मदद करूँ?', style: AppText.hindi),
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
                  AppButton(
                    label: 'Hold to speak',
                    icon: Icons.mic_rounded,
                    onPressed: () => ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('Voice assistant arrives in the next build.')),
                    ),
                  ),
                  const SizedBox(height: AppSpace.sm),
                  Text(
                    'Tell Sahayak about yourself in your own words. It will find the schemes '
                    'you qualify for.',
                    textAlign: TextAlign.center,
                    style: AppText.caption,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

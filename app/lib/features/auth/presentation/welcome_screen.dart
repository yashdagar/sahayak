import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_logo.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';

class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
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
                  const AppLogo(),
                  const SizedBox(height: AppSpace.lg),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(AppRadius.xl),
                    child: AspectRatio(
                      aspectRatio: 4 / 4.2,
                      child: ColoredBox(
                        color: AppColors.surfaceMuted,
                        child: Image.asset(
                          AppIllustrations.welcome,
                          fit: BoxFit.cover,
                          excludeFromSemantics: true,
                          errorBuilder: (_, _, _) => const SizedBox.shrink(),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: AppSpace.xl),
                  Text('Speak. We fill the form.', style: AppText.display),
                  const SizedBox(height: AppSpace.xs),
                  Text('बोलिए, फ़ॉर्म हम भरेंगे।', style: AppText.hindi.copyWith(fontSize: 17)),
                  const SizedBox(height: AppSpace.sm),
                  Text(
                    'Sahayak finds the welfare schemes you qualify for and applies with you, '
                    'by voice, in Hindi, Awadhi or Bhojpuri.',
                    style: AppText.body.copyWith(color: AppColors.textSecondary),
                  ),
                  const SizedBox(height: AppSpace.xl),
                  AppButton(label: 'Create account', onPressed: () => context.push('/signup')),
                  const SizedBox(height: AppSpace.sm),
                  AppButton.secondary(
                    label: 'I already have an account',
                    onPressed: () => context.push('/login'),
                  ),
                  const SizedBox(height: AppSpace.lg),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const Icon(
                        Icons.lock_outline_rounded,
                        size: 16,
                        color: AppColors.textTertiary,
                      ),
                      const SizedBox(width: AppSpace.xxs),
                      Flexible(
                        child: Text(
                          'Free to use. Your details stay private.',
                          style: AppText.caption,
                        ),
                      ),
                    ],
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

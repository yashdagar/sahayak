import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_logo.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../core/language/language.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../voice/data/speaker.dart';
import '../../../l10n/app_localizations.dart';
import '../../language/language_screen.dart';

class WelcomeScreen extends ConsumerStatefulWidget {
  const WelcomeScreen({super.key});

  @override
  ConsumerState<WelcomeScreen> createState() => _WelcomeScreenState();
}

class _WelcomeScreenState extends ConsumerState<WelcomeScreen> {
  late final Speaker _speaker = ref.read(speakerProvider);
  StreamSubscription<double>? _levels;
  bool _heard = false;
  bool _speaking = false;

  @override
  void initState() {
    super.initState();
    _levels = _speaker.levels.listen((level) {
      if (level > 0) _heard = true;
    });
    WidgetsBinding.instance.addPostFrameCallback((_) => unawaited(_greet()));
  }

  @override
  void dispose() {
    unawaited(_levels?.cancel());
    unawaited(_speaker.stop());
    super.dispose();
  }

  Future<void> _greet() async {
    if (!mounted || _speaking) return;
    final text = AppLocalizations.of(context).welcomeSpoken;
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    _speaking = true;
    await _speaker.stop();
    try {
      await _speaker.speak(text, language: language.speechLocale);
    } on Object {
      _heard = false;
    }
    _speaking = false;
  }

  void _leave(String route) {
    unawaited(_speaker.stop());
    unawaited(context.push(route));
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return Listener(
      onPointerDown: (_) {
        if (!_heard && !_speaking) unawaited(_greet());
      },
      child: Scaffold(
        body: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: AppSize.maxContentWidth),
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(AppSpace.page),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Row(children: [AppLogo(), Spacer(), LanguageButton()]),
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
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(child: Text(l.welcomeHeadline, style: AppText.display)),
                        IconButton(
                          tooltip: l.replay,
                          onPressed: () => unawaited(_greet()),
                          icon: const Icon(Icons.volume_up_rounded, color: AppColors.textPrimary),
                        ),
                      ],
                    ),
                    const SizedBox(height: AppSpace.sm),
                    Text(
                      l.welcomeBody,
                      style: AppText.body.copyWith(color: AppColors.textSecondary),
                    ),
                    const SizedBox(height: AppSpace.xl),
                    AppButton(label: l.createAccount, onPressed: () => _leave('/signup')),
                    const SizedBox(height: AppSpace.sm),
                    AppButton.secondary(
                      label: l.haveAccountButton,
                      onPressed: () => _leave('/login'),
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
                        Flexible(child: Text(l.welcomePrivacy, style: AppText.caption)),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

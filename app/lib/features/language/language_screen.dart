import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/design/components/app_logo.dart';
import '../../core/design/theme.dart';
import '../../core/design/tokens.dart';
import '../../core/language/language.dart';
import '../../l10n/app_localizations.dart';
import '../../core/design/assets.dart';
import '../../core/design/components/app_lottie.dart';
import '../auth/application/auth_controller.dart';
import '../auth/application/voice_signup.dart';
import '../conversation/application/conversation_controller.dart';
import '../voice/application/voice_controller.dart';
import '../voice/presentation/voice_panel.dart';
import '../../core/design/components/app_icon.dart';
import '../../core/design/components/tick_mark.dart';

class LanguageScreen extends ConsumerStatefulWidget {
  const LanguageScreen({super.key});

  @override
  ConsumerState<LanguageScreen> createState() => _LanguageScreenState();
}

class _LanguageScreenState extends ConsumerState<LanguageScreen> {
  final _hi = lookupAppLocalizations(AppLanguage.hi.locale);
  final _en = lookupAppLocalizations(AppLanguage.en.locale);

  void _onVoice(VoiceState? previous, VoiceState next) {
    if (!(ModalRoute.of(context)?.isCurrent ?? false)) return;
    if (next.phase != VoicePhase.processing || previous?.phase == VoicePhase.processing) return;
    ref.read(voiceControllerProvider.notifier).finishProcessing();
    unawaited(_pick(next.heard?.transcript?.trim() ?? ''));
  }

  Future<void> _pick(String said) async {
    String? picked;
    if (said.isNotEmpty) {
      try {
        final reading = await ref
            .read(authApiProvider)
            .understand(
              ask: 'language',
              question: '${_hi.languageTitle} ${_en.languageTitle}',
              heard: said,
              language: 'hi',
            )
            .timeout(const Duration(seconds: 6));
        picked = reading.result;
      } on Object {
        picked = spokenLanguage(said);
      }
    }
    if (!mounted) return;
    final language = AppLanguage.fromCode(picked);
    if (language != null) {
      await ref.read(languageControllerProvider.notifier).choose(language);
      return;
    }
    final speaker = ref.read(speakerProvider);
    try {
      await speaker.speak(
        '${_hi.languageVoiceAgain} ${_en.languageVoiceAgain}',
        language: AppLanguage.hi.speechLocale,
      );
    } on Object {
      if (!mounted) return;
    }
    await Future<void>.delayed(echoSettle);
    if (!mounted || !(ModalRoute.of(context)?.isCurrent ?? false)) return;
    if (ref.read(voiceControllerProvider).canListen) {
      await ref.read(voiceControllerProvider.notifier).startListening();
    }
  }

  @override
  Widget build(BuildContext context) {
    ref.listen(voiceControllerProvider, _onVoice);
    final hi = _hi;
    final en = _en;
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
                  const Center(child: AppLottie(AppAnimation.languageBubbles, size: 160)),
                  const SizedBox(height: AppSpace.md),
                  Text(hi.languageTitle, style: AppText.title),
                  const SizedBox(height: AppSpace.xxs),
                  Text(en.languageTitle, style: AppText.heading),
                  const SizedBox(height: AppSpace.xl),
                  const LanguageOptions(),
                  const SizedBox(height: AppSpace.lg),
                  Text(hi.languageVoiceHint, style: AppText.body, textAlign: TextAlign.center),
                  Text(en.languageVoiceHint, style: AppText.body, textAlign: TextAlign.center),
                  const SizedBox(height: AppSpace.sm),
                  const VoicePanel(compact: true),
                  const SizedBox(height: AppSpace.lg),
                  Text(hi.languageSubtitle, style: AppText.caption),
                  Text(en.languageSubtitle, style: AppText.caption),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class LanguageOptions extends ConsumerWidget {
  const LanguageOptions({super.key, this.onChosen});

  final VoidCallback? onChosen;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final current = ref.watch(languageControllerProvider);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (final language in AppLanguage.values) ...[
          _LanguageTile(
            language: language,
            selected: language == current,
            onTap: () async {
              await ref.read(languageControllerProvider.notifier).choose(language);
              onChosen?.call();
            },
          ),
          if (language != AppLanguage.values.last) const SizedBox(height: AppSpace.sm),
        ],
      ],
    );
  }
}

class _LanguageTile extends StatelessWidget {
  const _LanguageTile({required this.language, required this.selected, required this.onTap});

  final AppLanguage language;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      selected: selected,
      child: Material(
        color: AppColors.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.lg),
          side: BorderSide(
            color: selected ? AppColors.ink : AppColors.border,
            width: selected ? 1.6 : 1,
          ),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(AppRadius.lg),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.lg, vertical: AppSpace.md),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(language.nativeName, style: AppText.heading),
                      Text(language.otherName, style: AppText.caption),
                    ],
                  ),
                ),
                if (selected)
                  const TickMark()
                else
                  const AppIcon(Glyph.arrowForward, tint: AppColors.textTertiary),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class LanguageButton extends StatelessWidget {
  const LanguageButton({super.key});

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return IconButton(
      tooltip: l.changeLanguage,
      icon: const AppIcon(Glyph.translate),
      onPressed: () => showModalBottomSheet<void>(
        context: context,
        backgroundColor: AppColors.canvas,
        showDragHandle: true,
        builder: (sheet) => SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(AppSpace.page, 0, AppSpace.page, AppSpace.page),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(l.changeLanguage, style: AppText.heading),
                const SizedBox(height: AppSpace.md),
                LanguageOptions(onChosen: () => Navigator.of(sheet).pop()),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

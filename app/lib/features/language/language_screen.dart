import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/design/components/app_logo.dart';
import '../../core/design/theme.dart';
import '../../core/design/tokens.dart';
import '../../core/language/language.dart';
import '../../l10n/app_localizations.dart';
import '../../core/design/assets.dart';
import '../../core/design/components/app_lottie.dart';

class LanguageScreen extends StatelessWidget {
  const LanguageScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final hi = lookupAppLocalizations(AppLanguage.hi.locale);
    final en = lookupAppLocalizations(AppLanguage.en.locale);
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
                Icon(
                  selected ? Icons.check_circle_rounded : Icons.arrow_forward_rounded,
                  color: selected ? AppColors.ink : AppColors.textTertiary,
                ),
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
      icon: const Icon(Icons.translate_rounded, color: AppColors.textSecondary),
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

import 'package:material_ui/material_ui.dart';

import '../theme.dart';
import '../tokens.dart';
import 'app_logo.dart';
import '../../../features/language/language_screen.dart';
import '../../../l10n/app_localizations.dart';
import 'app_icon.dart';

class AuthScaffold extends StatelessWidget {
  const AuthScaffold({
    super.key,
    required this.title,
    required this.child,
    this.subtitle,
    this.illustration,
    this.showBack = false,
    this.footer,
  });

  final String title;
  final String? subtitle;
  final String? illustration;
  final Widget child;
  final bool showBack;
  final Widget? footer;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) => SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.page, vertical: AppSpace.md),
            child: ConstrainedBox(
              constraints: BoxConstraints(minHeight: constraints.maxHeight - AppSpace.xl),
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: AppSize.maxContentWidth),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Row(
                        children: [
                          if (showBack)
                            IconButton(
                              tooltip: AppLocalizations.of(context).back,
                              onPressed: () => Navigator.of(context).maybePop(),
                              icon: const AppIcon(Glyph.arrowBack),
                            )
                          else
                            const AppLogo(),
                          const Spacer(),
                          const LanguageButton(),
                        ],
                      ),
                      if (illustration != null) ...[
                        const SizedBox(height: AppSpace.md),
                        _Illustration(asset: illustration!),
                      ],
                      const SizedBox(height: AppSpace.lg),
                      Text(title, style: AppText.title),
                      if (subtitle != null) ...[
                        const SizedBox(height: AppSpace.xs),
                        Text(
                          subtitle!,
                          style: AppText.body.copyWith(color: AppColors.textSecondary),
                        ),
                      ],
                      const SizedBox(height: AppSpace.lg),
                      child,
                      if (footer != null) ...[const SizedBox(height: AppSpace.lg), footer!],
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _Illustration extends StatelessWidget {
  const _Illustration({required this.asset});

  final String asset;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(AppRadius.xl),
      child: AspectRatio(
        aspectRatio: 16 / 11,
        child: ColoredBox(
          color: AppColors.surfaceMuted,
          child: Image.asset(
            asset,
            fit: BoxFit.cover,
            excludeFromSemantics: true,
            errorBuilder: (_, _, _) => const SizedBox.shrink(),
          ),
        ),
      ),
    );
  }
}

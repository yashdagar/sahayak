import 'package:material_ui/material_ui.dart';

import '../../../core/config/env.dart';
import '../../../core/design/components/app_icon.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../data/conversation_models.dart';

class DocumentCard extends StatelessWidget {
  const DocumentCard({
    super.key,
    required this.spec,
    required this.language,
    required this.onSample,
    required this.onNone,
  });

  final InputSpec spec;
  final String language;
  final VoidCallback onSample;
  final VoidCallback onNone;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final page = spec.outline == 'page';
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Center(
            child: Semantics(
              label: spec.label(language),
              child: AspectRatio(
                aspectRatio: page ? 0.72 : 1.586,
                child: FractionallySizedBox(
                  widthFactor: page ? 0.4 : 0.7,
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      color: AppColors.surface,
                      borderRadius: BorderRadius.circular(AppRadius.lg),
                      border: Border.all(color: AppColors.borderStrong, width: 2),
                    ),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        const AppIcon(Glyph.description),
                        const SizedBox(height: AppSpace.xs),
                        Padding(
                          padding: const EdgeInsets.symmetric(horizontal: AppSpace.sm),
                          child: Text(
                            spec.label(language),
                            style: AppText.bodyStrong,
                            textAlign: TextAlign.center,
                          ),
                        ),
                        Text(
                          page ? l.documentFramePage : l.documentFrameCard,
                          style: AppText.caption,
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(height: AppSpace.md),
          SizedBox(
            height: 56,
            child: FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: AppColors.ink,
                foregroundColor: AppColors.onInk,
              ),
              onPressed: onSample,
              child: Text(
                l.documentSample,
                style: AppText.bodyStrong.copyWith(color: AppColors.onInk),
              ),
            ),
          ),
          const SizedBox(height: AppSpace.xs),
          SizedBox(
            height: 56,
            child: OutlinedButton(
              onPressed: onNone,
              child: Text(l.documentNone, style: AppText.bodyStrong),
            ),
          ),
        ],
      ),
    );
  }
}

class CaptchaCard extends StatelessWidget {
  const CaptchaCard({super.key, required this.imageUrl});

  final String imageUrl;

  String get _url => imageUrl.startsWith('http') ? imageUrl : '${apiBaseUrl()}$imageUrl';

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.md),
      child: Container(
        padding: const EdgeInsets.all(AppSpace.md),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(AppRadius.lg),
          border: Border.all(color: AppColors.border),
        ),
        child: Column(
          children: [
            Text(l.captchaHint, style: AppText.bodyStrong, textAlign: TextAlign.center),
            const SizedBox(height: AppSpace.sm),
            Semantics(
              label: l.captchaAlt,
              image: true,
              child: Image.network(
                _url,
                height: 88,
                fit: BoxFit.contain,
                errorBuilder: (_, _, _) => Text(l.captchaFailed, style: AppText.caption),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

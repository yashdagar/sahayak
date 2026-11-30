import 'package:material_ui/material_ui.dart';

import '../../../core/config/env.dart';
import '../../../core/design/components/app_icon.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../data/conversation_models.dart';
import '../data/document_picker.dart';

String? resolveCaptchaUrl(String raw, String base) {
  final parsed = Uri.tryParse(raw.trim());
  final origin = Uri.tryParse(base);
  if (parsed == null || origin == null || raw.trim().isEmpty) return null;
  final resolved = origin.resolveUri(parsed);
  final sameOrigin = resolved.scheme == origin.scheme && resolved.authority == origin.authority;
  if (resolved.scheme != 'https' && !sameOrigin) return null;
  return resolved.toString();
}

class DocumentCard extends StatelessWidget {
  const DocumentCard({
    super.key,
    required this.spec,
    required this.language,
    required this.onSample,
    required this.onNone,
    required this.onPick,
  });

  final InputSpec spec;
  final String language;
  final VoidCallback onSample;
  final VoidCallback onNone;
  final ValueChanged<PickSource> onPick;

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
            child: FractionallySizedBox(
              widthFactor: page ? 0.4 : 0.7,
              child: AspectRatio(
                aspectRatio: page ? 0.72 : 1.586,
                child: MergeSemantics(
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      color: AppColors.surface,
                      borderRadius: BorderRadius.circular(AppRadius.lg),
                      border: Border.all(color: AppColors.borderStrong, width: 2),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(AppSpace.xs),
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const AppIcon(Glyph.description),
                            const SizedBox(height: AppSpace.xs),
                            Text(
                              spec.label(language),
                              style: AppText.bodyStrong,
                              textAlign: TextAlign.center,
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
            ),
          ),
          const SizedBox(height: AppSpace.md),
          Row(
            children: [
              Expanded(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(minHeight: 56),
                  child: FilledButton.icon(
                    style: FilledButton.styleFrom(
                      backgroundColor: AppColors.ink,
                      foregroundColor: AppColors.onInk,
                    ),
                    onPressed: () => onPick(PickSource.camera),
                    icon: const CircleAvatar(
                      radius: 15,
                      backgroundColor: AppColors.surface,
                      child: AppIcon(Glyph.camera, size: 22),
                    ),
                    label: Text(
                      l.documentCamera,
                      style: AppText.bodyStrong.copyWith(color: AppColors.onInk),
                      textAlign: TextAlign.center,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: AppSpace.xs),
              Expanded(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(minHeight: 56),
                  child: OutlinedButton.icon(
                    onPressed: () => onPick(PickSource.files),
                    icon: const AppIcon(Glyph.folderOpen),
                    label: Text(
                      l.documentFiles,
                      style: AppText.bodyStrong,
                      textAlign: TextAlign.center,
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpace.xs),
          ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 56),
            child: OutlinedButton(
              onPressed: onSample,
              child: Text(
                l.documentSample,
                style: AppText.bodyStrong.copyWith(color: AppColors.onInk),
                textAlign: TextAlign.center,
              ),
            ),
          ),
          const SizedBox(height: AppSpace.xs),
          ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 56),
            child: OutlinedButton(
              onPressed: onNone,
              child: Text(l.documentNone, style: AppText.bodyStrong, textAlign: TextAlign.center),
            ),
          ),
        ],
      ),
    );
  }
}

class CaptchaCard extends StatefulWidget {
  const CaptchaCard({super.key, required this.imageUrl, required this.step});

  final String imageUrl;
  final int step;

  @override
  State<CaptchaCard> createState() => _CaptchaCardState();
}

class _CaptchaCardState extends State<CaptchaCard> {
  int _reloads = 0;

  String? get _url {
    final resolved = resolveCaptchaUrl(widget.imageUrl, apiBaseUrl());
    if (resolved == null) return null;
    final uri = Uri.parse(resolved);
    return uri
        .replace(queryParameters: {...uri.queryParameters, 'v': '${widget.step}-$_reloads'})
        .toString();
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final url = _url;
    final failed = Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(l.captchaFailed, style: AppText.caption),
        TextButton(
          onPressed: () => setState(() => _reloads++),
          child: Text(l.tryAgain, style: AppText.bodyStrong),
        ),
      ],
    );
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
            if (url == null)
              failed
            else
              Image.network(
                url,
                key: ValueKey(url),
                height: 88,
                fit: BoxFit.contain,
                semanticLabel: l.captchaAlt,
                loadingBuilder: (_, child, progress) => progress == null
                    ? child
                    : const SizedBox(
                        height: 88,
                        child: Center(child: CircularProgressIndicator(color: AppColors.ink)),
                      ),
                errorBuilder: (_, _, _) => failed,
              ),
          ],
        ),
      ),
    );
  }
}

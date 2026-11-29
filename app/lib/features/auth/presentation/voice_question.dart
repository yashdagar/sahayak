import 'package:material_ui/material_ui.dart';

import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../voice/presentation/voice_wave.dart';
import '../../../l10n/app_localizations.dart';

class VoiceQuestion extends StatelessWidget {
  const VoiceQuestion({
    super.key,
    required this.text,
    required this.speaking,
    required this.level,
    required this.onReplay,
  });

  final String text;
  final bool speaking;
  final double level;
  final VoidCallback onReplay;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(AppSpace.lg),
    decoration: BoxDecoration(
      color: AppColors.surface,
      borderRadius: BorderRadius.circular(AppRadius.xl),
      border: Border.all(color: speaking ? AppColors.ink : AppColors.border),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Semantics(liveRegion: true, child: Text(text, style: AppText.heading)),
            ),
            IconButton(
              tooltip: AppLocalizations.of(context).replay,
              onPressed: onReplay,
              icon: const Icon(Icons.volume_up_rounded, color: AppColors.textPrimary),
            ),
          ],
        ),
        AnimatedSize(
          duration: AppMotion.base,
          child: speaking
              ? Padding(
                  padding: const EdgeInsets.only(top: AppSpace.sm),
                  child: VoiceWave(level: level, height: 36),
                )
              : const SizedBox(width: double.infinity),
        ),
      ],
    ),
  );
}

class YesNoButtons extends StatelessWidget {
  const YesNoButtons({
    super.key,
    required this.yes,
    required this.no,
    required this.onYes,
    required this.onNo,
  });

  final String yes;
  final String no;
  final VoidCallback onYes;
  final VoidCallback onNo;

  @override
  Widget build(BuildContext context) => Row(
    children: [
      Expanded(
        child: SizedBox(
          height: 56,
          child: FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: AppColors.ink,
              foregroundColor: AppColors.onInk,
            ),
            onPressed: onYes,
            child: Text(yes, style: AppText.bodyStrong.copyWith(color: AppColors.onInk)),
          ),
        ),
      ),
      const SizedBox(width: AppSpace.sm),
      Expanded(
        child: SizedBox(
          height: 56,
          child: OutlinedButton(
            onPressed: onNo,
            child: Text(no, style: AppText.bodyStrong),
          ),
        ),
      ),
    ],
  );
}

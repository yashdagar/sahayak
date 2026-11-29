import 'package:material_ui/material_ui.dart';

import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../core/design/components/chat_bubble.dart';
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
  Widget build(BuildContext context) => AgentBubble(
    text: text,
    speaking: speaking,
    replayLabel: AppLocalizations.of(context).replay,
    onReplay: onReplay,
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

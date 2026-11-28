import 'package:material_ui/material_ui.dart';

import '../theme.dart';
import '../tokens.dart';

enum InlineTone { error, success, info }

class InlineMessage extends StatelessWidget {
  const InlineMessage({super.key, required this.message, this.tone = InlineTone.error});

  final String message;
  final InlineTone tone;

  @override
  Widget build(BuildContext context) {
    final (bg, fg, icon) = switch (tone) {
      InlineTone.error => (AppColors.dangerSoft, AppColors.danger, Icons.error_outline_rounded),
      InlineTone.success => (
        AppColors.successSoft,
        AppColors.success,
        Icons.check_circle_outline_rounded,
      ),
      InlineTone.info => (
        AppColors.surfaceMuted,
        AppColors.textSecondary,
        Icons.info_outline_rounded,
      ),
    };
    return Semantics(
      liveRegion: true,
      child: Container(
        padding: const EdgeInsets.all(AppSpace.sm),
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(AppRadius.md)),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: fg, size: 20),
            const SizedBox(width: AppSpace.xs),
            Expanded(
              child: Text(message, style: AppText.caption.copyWith(color: fg)),
            ),
          ],
        ),
      ),
    );
  }
}

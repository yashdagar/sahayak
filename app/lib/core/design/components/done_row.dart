import 'package:material_ui/material_ui.dart';

import '../theme.dart';
import '../tokens.dart';

class DoneRow extends StatelessWidget {
  const DoneRow({
    super.key,
    required this.label,
    required this.value,
    required this.changeLabel,
    this.onChange,
    this.icon = Icons.check_circle_rounded,
    this.iconColor = AppColors.success,
  });

  final String label;
  final String value;
  final String changeLabel;
  final VoidCallback? onChange;
  final IconData icon;
  final Color iconColor;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: AppSpace.sm),
    child: Container(
      padding: const EdgeInsets.fromLTRB(AppSpace.md, AppSpace.sm, AppSpace.xs, AppSpace.sm),
      decoration: BoxDecoration(
        color: AppColors.surfaceMuted,
        borderRadius: BorderRadius.circular(AppRadius.lg),
      ),
      child: Row(
        children: [
          Icon(icon, color: iconColor),
          const SizedBox(width: AppSpace.sm),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: AppText.caption),
                Text(value, style: AppText.bodyStrong),
              ],
            ),
          ),
          if (onChange != null)
            TextButton(
              onPressed: onChange,
              child: Text(changeLabel, style: AppText.bodyStrong),
            ),
        ],
      ),
    ),
  );
}

import 'package:material_ui/material_ui.dart';

import '../../../features/auth/data/validation.dart';
import '../../../l10n/app_localizations.dart';
import '../theme.dart';
import '../tokens.dart';
import 'app_icon.dart';

class PasswordStrength extends StatelessWidget {
  const PasswordStrength({super.key, required this.password, required this.email});

  final String password;
  final String email;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final checks = passwordChecks(password, email);
    final met = checks.where((c) => c.met).length;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            for (var i = 0; i < checks.length; i++) ...[
              Expanded(
                child: AnimatedContainer(
                  duration: AppMotion.base,
                  height: 4,
                  decoration: BoxDecoration(
                    color: i < met ? AppColors.textPrimary : AppColors.border,
                    borderRadius: BorderRadius.circular(AppRadius.pill),
                  ),
                ),
              ),
              if (i != checks.length - 1) const SizedBox(width: AppSpace.xxs),
            ],
          ],
        ),
        const SizedBox(height: AppSpace.xs),
        for (final check in checks)
          Padding(
            padding: const EdgeInsets.only(top: AppSpace.xxs),
            child: Row(
              children: [
                AppIcon(
                  check.met ? Glyph.check : Glyph.circle,
                  size: 16,
                  tint: check.met ? AppColors.success : AppColors.textTertiary,
                ),
                const SizedBox(width: AppSpace.xs),
                Expanded(
                  child: Text(
                    check.label(l),
                    style: AppText.caption.copyWith(
                      color: check.met ? AppColors.textPrimary : AppColors.textSecondary,
                    ),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }
}

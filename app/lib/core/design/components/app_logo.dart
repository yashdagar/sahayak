import 'package:material_ui/material_ui.dart';

import '../theme.dart';
import '../tokens.dart';
import '../../../l10n/app_localizations.dart';

class AppLogo extends StatelessWidget {
  const AppLogo({super.key, this.size = 28});

  final double size;

  @override
  Widget build(BuildContext context) {
    final name = AppLocalizations.of(context).appName;
    return Semantics(
      label: name,
      excludeSemantics: true,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: size,
            height: size,
            decoration: BoxDecoration(
              color: AppColors.surface,
              borderRadius: BorderRadius.circular(size * 0.32),
              border: Border.all(color: AppColors.border),
            ),
            alignment: Alignment.center,
            child: Container(
              width: size * 0.34,
              height: size * 0.34,
              decoration: const BoxDecoration(color: AppColors.accent, shape: BoxShape.circle),
            ),
          ),
          SizedBox(width: size * 0.32),
          Text(name, style: AppText.heading.copyWith(fontSize: size * 0.68, letterSpacing: -0.3)),
        ],
      ),
    );
  }
}

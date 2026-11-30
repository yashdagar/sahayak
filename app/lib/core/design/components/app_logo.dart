import 'package:material_ui/material_ui.dart';

import '../theme.dart';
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
          ClipRRect(
            borderRadius: BorderRadius.circular(size * 0.28),
            child: Image.asset(
              'assets/illustrations/logo.png',
              width: size,
              height: size,
              filterQuality: FilterQuality.medium,
              excludeFromSemantics: true,
            ),
          ),
          SizedBox(width: size * 0.32),
          Text(name, style: AppText.heading.copyWith(fontSize: size * 0.68, letterSpacing: -0.3)),
        ],
      ),
    );
  }
}

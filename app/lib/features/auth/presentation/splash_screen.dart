import 'package:material_ui/material_ui.dart';

import '../../../core/design/components/app_logo.dart';
import '../../../core/design/tokens.dart';

class SplashScreen extends StatelessWidget {
  const SplashScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            AppLogo(size: 40),
            SizedBox(height: AppSpace.lg),
            SizedBox(
              width: 24,
              height: 24,
              child: CircularProgressIndicator(strokeWidth: 2.4, color: AppColors.textPrimary),
            ),
          ],
        ),
      ),
    );
  }
}

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lottie/lottie.dart';
import 'package:material_ui/material_ui.dart';
import 'package:sahayak/core/design/assets.dart';
import 'package:sahayak/core/design/components/app_lottie.dart';

Future<void> pumpAnimation(WidgetTester tester, AppAnimation animation) async {
  await tester.runAsync(() async {
    await tester.pumpWidget(MaterialApp(home: Center(child: AppLottie(animation))));
    await Future<void>.delayed(const Duration(milliseconds: 200));
  });
  await tester.pump();
}

double progress(WidgetTester tester) =>
    tester.widget<Lottie>(find.byType(Lottie)).controller!.value;

void main() {
  for (final animation in AppAnimation.values) {
    testWidgets('${animation.file} loads from the bundled assets', (tester) async {
      final bytes = await rootBundle.load(animation.asset);
      final composition = await tester.runAsync(() => LottieComposition.fromByteData(bytes));

      expect(composition!.duration, greaterThan(Duration.zero));
      expect(bytes.lengthInBytes, lessThan(64 * 1024));
    });
  }

  testWidgets('a looping animation keeps moving', (tester) async {
    await pumpAnimation(tester, AppAnimation.thinkingDots);
    final before = progress(tester);

    await tester.pump(const Duration(milliseconds: 300));

    expect(progress(tester), isNot(before));
    expect(tester.binding.hasScheduledFrame, isTrue);
  });

  testWidgets('with reduced motion it shows one still frame and stops', (tester) async {
    tester.platformDispatcher.accessibilityFeaturesTestValue = const FakeAccessibilityFeatures(
      disableAnimations: true,
    );
    addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);

    await pumpAnimation(tester, AppAnimation.successTick);
    await tester.pumpAndSettle();

    expect(progress(tester), AppAnimation.successTick.still);
  });
}

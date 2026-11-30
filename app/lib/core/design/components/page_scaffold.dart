import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../l10n/app_localizations.dart';
import '../assets.dart';
import '../theme.dart';
import '../tokens.dart';
import 'app_icon.dart';

class PageScaffold extends StatelessWidget {
  const PageScaffold({
    super.key,
    required this.title,
    required this.children,
    this.actions = const [],
    this.bottom,
    this.animation,
  });

  final String title;
  final List<Widget> children;
  final List<Widget> actions;
  final Widget? bottom;
  final AppAnimation? animation;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: AppSize.maxContentWidth + 80),
          child: Column(
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(AppSpace.xs, AppSpace.xs, AppSpace.xs, 0),
                child: Row(
                  children: [
                    IconButton(
                      tooltip: AppLocalizations.of(context).back,
                      onPressed: () => context.canPop() ? context.pop() : context.go('/home'),
                      icon: const AppIcon(Glyph.arrowBack),
                    ),
                    const SizedBox(width: AppSpace.xxs),
                    if (animation case final a?) ...[
                      AppIcon(glyphFor(a), size: 28),
                      const SizedBox(width: AppSpace.xs),
                    ],
                    Expanded(
                      child: Semantics(
                        header: true,
                        child: Text(title, style: AppText.heading, overflow: TextOverflow.ellipsis),
                      ),
                    ),
                    ...actions,
                  ],
                ),
              ),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(
                    AppSpace.page,
                    AppSpace.sm,
                    AppSpace.page,
                    AppSpace.xl,
                  ),
                  children: children,
                ),
              ),
              if (bottom != null)
                DecoratedBox(
                  decoration: const BoxDecoration(
                    color: AppColors.canvas,
                    border: Border(top: BorderSide(color: AppColors.border)),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(
                      AppSpace.page,
                      AppSpace.sm,
                      AppSpace.page,
                      AppSpace.sm,
                    ),
                    child: bottom,
                  ),
                ),
            ],
          ),
        ),
      ),
    ),
  );
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.lg, bottom: AppSpace.sm),
    child: Semantics(header: true, child: Text(text, style: AppText.label)),
  );
}

class Pill extends StatelessWidget {
  const Pill({super.key, required this.label, required this.color, required this.background});

  final String label;
  final Color color;
  final Color background;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: AppSpace.xs, vertical: 2),
    decoration: BoxDecoration(
      color: background == AppColors.accentSoft ? AppColors.surfaceMuted : background,
      borderRadius: BorderRadius.circular(AppRadius.pill),
    ),
    child: Text(label, style: AppText.caption.copyWith(color: color)),
  );
}

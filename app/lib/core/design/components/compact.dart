import 'package:material_ui/material_ui.dart';

import '../assets.dart';
import '../theme.dart';
import '../tokens.dart';
import 'app_icon.dart';

class Fact {
  const Fact({required this.label, required this.value, this.onChange, this.muted = false});

  final String label;
  final String value;
  final VoidCallback? onChange;
  final bool muted;

  bool get long => value.length > 18 || label.length > 30;
}

BoxDecoration _card() => BoxDecoration(
  color: AppColors.surface,
  borderRadius: BorderRadius.circular(AppRadius.lg),
  border: Border.all(color: AppColors.border),
);

class FactGrid extends StatelessWidget {
  const FactGrid({super.key, required this.facts, required this.changeLabel});

  final List<Fact> facts;
  final String changeLabel;

  List<List<Fact>> _rows(int columns) {
    if (columns == 1) {
      return [
        for (final fact in facts) [fact],
      ];
    }
    final rows = <List<Fact>>[];
    final waiting = <Fact>[];
    List<Fact>? open;
    for (final fact in facts) {
      if (fact.long) {
        if (open == null) {
          rows.add([fact]);
        } else {
          waiting.add(fact);
        }
        continue;
      }
      if (open != null) {
        open.add(fact);
        open = null;
        rows.addAll([
          for (final w in waiting) [w],
        ]);
        waiting.clear();
      } else {
        open = [fact];
        rows.add(open);
      }
    }
    rows.addAll([
      for (final w in waiting) [w],
    ]);
    return rows;
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final rows = _rows(constraints.maxWidth >= 300 ? 2 : 1);
      return Container(
        decoration: _card(),
        clipBehavior: Clip.antiAlias,
        child: Column(
          children: [
            for (final (i, row) in rows.indexed) ...[
              if (i > 0) const Divider(height: 1, thickness: 1, color: AppColors.border),
              IntrinsicHeight(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (final (j, fact) in row.indexed) ...[
                      if (j > 0)
                        const VerticalDivider(width: 1, thickness: 1, color: AppColors.border),
                      Expanded(
                        child: _FactCell(fact: fact, changeLabel: changeLabel),
                      ),
                    ],
                    if (row.length == 1 && !row.first.long && rows.length > 1) ...[
                      const VerticalDivider(width: 1, thickness: 1, color: AppColors.border),
                      const Expanded(child: SizedBox()),
                    ],
                  ],
                ),
              ),
            ],
          ],
        ),
      );
    },
  );
}

class _FactCell extends StatelessWidget {
  const _FactCell({required this.fact, required this.changeLabel});

  final Fact fact;
  final String changeLabel;

  @override
  Widget build(BuildContext context) {
    final body = Padding(
      padding: const EdgeInsets.fromLTRB(AppSpace.md, AppSpace.sm, AppSpace.xs, AppSpace.sm),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  fact.label,
                  style: AppText.caption,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                ),
                Text(
                  fact.value,
                  style: AppText.bodyStrong.copyWith(
                    color: fact.muted ? AppColors.textSecondary : AppColors.textPrimary,
                  ),
                  maxLines: 3,
                  overflow: TextOverflow.ellipsis,
                ),
              ],
            ),
          ),
          if (fact.onChange != null)
            const Padding(padding: EdgeInsets.only(top: 2), child: AppIcon(Glyph.edit, size: 16)),
        ],
      ),
    );
    final onChange = fact.onChange;
    if (onChange == null) return body;
    return Semantics(
      button: true,
      label: '$changeLabel ${fact.label}',
      value: fact.value,
      excludeSemantics: true,
      child: InkWell(onTap: onChange, child: body),
    );
  }
}

class SummaryCard extends StatelessWidget {
  const SummaryCard({
    super.key,
    required this.icon,
    required this.title,
    this.subtitle,
    this.child,
    this.onTap,
    this.accent = false,
    this.animation,
  });

  final Glyph icon;
  final AppAnimation? animation;
  final String title;
  final String? subtitle;
  final Widget? child;
  final VoidCallback? onTap;
  final bool accent;

  @override
  Widget build(BuildContext context) => Semantics(
    button: onTap != null,
    child: DecoratedBox(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(AppRadius.lg),
        boxShadow: AppShadow.soft,
      ),
      child: Material(
        color: AppColors.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.lg),
          side: BorderSide(color: accent ? AppColors.success : AppColors.border),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(AppRadius.lg),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(AppSpace.md, AppSpace.sm, AppSpace.sm, AppSpace.sm),
            child: Row(
              children: [
                Container(
                  width: 44,
                  height: 44,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: accent ? AppColors.successSoft : AppColors.accentSoft,
                    borderRadius: BorderRadius.circular(AppRadius.md),
                  ),
                  child: AppIcon(
                    animation == null ? icon : glyphFor(animation!),
                    size: 28,
                    tint: accent ? const Color(0xFF14412A) : const Color(0xFF4A2F06),
                  ),
                ),
                const SizedBox(width: AppSpace.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(title, style: AppText.bodyStrong),
                      if (subtitle != null)
                        Text(
                          subtitle!,
                          style: AppText.caption,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                      if (child != null) ...[const SizedBox(height: AppSpace.xs), child!],
                    ],
                  ),
                ),
                if (onTap != null) const AppIcon(Glyph.chevronRight),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}

class FoldSection extends StatefulWidget {
  const FoldSection({
    super.key,
    required this.title,
    required this.summary,
    required this.child,
    this.open = false,
  });

  final String title;
  final String summary;
  final Widget child;
  final bool open;

  @override
  State<FoldSection> createState() => _FoldSectionState();
}

class _FoldSectionState extends State<FoldSection> {
  late bool _open = widget.open;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Semantics(
        button: true,
        expanded: _open,
        child: InkWell(
          borderRadius: BorderRadius.circular(AppRadius.md),
          onTap: () => setState(() => _open = !_open),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.sm, vertical: AppSpace.xs),
            child: Row(
              children: [
                Expanded(child: Text(widget.title, style: AppText.label)),
                Text(widget.summary, style: AppText.caption),
                const SizedBox(width: AppSpace.xxs),
                AnimatedRotation(
                  turns: _open ? 0.5 : 0,
                  duration: AppMotion.fast,
                  child: const AppIcon(Glyph.expandMore),
                ),
              ],
            ),
          ),
        ),
      ),
      AnimatedSize(
        duration: MediaQuery.disableAnimationsOf(context) ? Duration.zero : AppMotion.base,
        curve: AppMotion.curve,
        alignment: Alignment.topCenter,
        child: _open
            ? Padding(
                padding: const EdgeInsets.only(top: AppSpace.xxs, bottom: AppSpace.xs),
                child: widget.child,
              )
            : const SizedBox(width: double.infinity),
      ),
    ],
  );
}

class ActionItem {
  const ActionItem({
    required this.icon,
    required this.label,
    required this.onTap,
    this.danger = false,
  });

  final Glyph icon;
  final String label;
  final VoidCallback onTap;
  final bool danger;
}

class ActionList extends StatelessWidget {
  const ActionList({super.key, required this.items});

  final List<ActionItem> items;

  @override
  Widget build(BuildContext context) => Container(
    decoration: _card(),
    clipBehavior: Clip.antiAlias,
    child: Column(
      children: [
        for (final (i, item) in items.indexed) ...[
          if (i > 0) const Divider(height: 1, thickness: 1, indent: 72, color: AppColors.border),
          Semantics(
            button: true,
            label: item.label,
            excludeSemantics: true,
            child: InkWell(
              onTap: item.onTap,
              child: SizedBox(
                height: AppSize.touchTarget + 12,
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: AppSpace.md),
                  child: Row(
                    children: [
                      Container(
                        width: 40,
                        height: 40,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(
                          color: item.danger ? AppColors.dangerSoft : AppColors.accentSoft,
                          borderRadius: BorderRadius.circular(AppRadius.md),
                        ),
                        child: AppIcon(
                          item.icon,
                          size: 26,
                          tint: item.danger ? AppColors.danger : const Color(0xFF4A2F06),
                        ),
                      ),
                      const SizedBox(width: AppSpace.md),
                      Expanded(
                        child: Text(
                          item.label,
                          style: AppText.body.copyWith(
                            color: item.danger ? AppColors.danger : AppColors.textPrimary,
                          ),
                        ),
                      ),
                      if (!item.danger) const AppIcon(Glyph.chevronRight),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ],
    ),
  );
}

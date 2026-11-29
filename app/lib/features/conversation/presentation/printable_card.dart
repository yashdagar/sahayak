import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_icon.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../../applications/application/application_controller.dart';

class PrintableCard extends ConsumerStatefulWidget {
  const PrintableCard({super.key, required this.conversationId});

  final String conversationId;

  @override
  ConsumerState<PrintableCard> createState() => _PrintableCardState();
}

class _PrintableCardState extends ConsumerState<PrintableCard> {
  bool _saving = false;

  Future<void> _download() async {
    if (_saving) return;
    final l = AppLocalizations.of(context);
    setState(() => _saving = true);
    var saved = false;
    try {
      saved = await ref.read(printableDownloaderProvider)(widget.conversationId);
    } on Object {
      saved = false;
    }
    if (!mounted) return;
    setState(() => _saving = false);
    if (!saved) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(l.downloadFailed)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    if (!ref.watch(canSaveFileProvider)) return const SizedBox.shrink();
    return Semantics(
      liveRegion: true,
      child: Padding(
        padding: const EdgeInsets.only(bottom: AppSpace.sm),
        child: Container(
          padding: const EdgeInsets.all(AppSpace.md),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(AppRadius.lg),
            border: Border.all(color: AppColors.border),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(l.printableHint, style: AppText.body),
              const SizedBox(height: AppSpace.sm),
              AppButton.secondary(
                label: l.printableDownload,
                icon: Glyph.print,
                loading: _saving,
                onPressed: _saving ? null : () => unawaited(_download()),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

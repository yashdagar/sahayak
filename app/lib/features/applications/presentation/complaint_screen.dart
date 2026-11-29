import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_icon.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/components/page_scaffold.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../../auth/data/auth_models.dart';
import '../application/application_controller.dart';
import '../data/application_models.dart';

class ComplaintScreen extends ConsumerStatefulWidget {
  const ComplaintScreen({super.key, required this.id});

  final String id;

  @override
  ConsumerState<ComplaintScreen> createState() => _ComplaintScreenState();
}

class _ComplaintScreenState extends ConsumerState<ComplaintScreen> {
  final _note = TextEditingController();
  GrievanceCategory? _category;
  GrievanceLetter? _letter;
  bool _busy = false;
  String? _problem;

  @override
  void dispose() {
    _note.dispose();
    super.dispose();
  }

  String _label(AppLocalizations l, GrievanceCategory c) => switch (c) {
    GrievanceCategory.paymentNotReceived => l.complaintPaymentNotReceived,
    GrievanceCategory.statusStuck => l.complaintStatusStuck,
    GrievanceCategory.wrongDetails => l.complaintWrongDetails,
    GrievanceCategory.bribeDemanded => l.complaintBribeDemanded,
    GrievanceCategory.other => l.complaintOther,
  };

  Future<void> _write(GrievanceCategory category) async {
    if (_busy) return;
    final l = AppLocalizations.of(context);
    setState(() {
      _category = category;
      _busy = true;
      _problem = null;
    });
    try {
      final letter = await ref.read(grievanceDrafterProvider)(
        widget.id,
        category,
        _note.text.trim(),
      );
      if (!mounted) return;
      setState(() {
        _letter = letter;
        _busy = false;
      });
    } on Object catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _problem = e is ApiException ? e.message(l) : l.errorGeneric;
      });
    }
  }

  Future<void> _download() async {
    final category = _category;
    final letter = _letter;
    if (category == null || letter == null || _busy) return;
    final l = AppLocalizations.of(context);
    setState(() => _busy = true);
    var saved = false;
    try {
      saved = await ref.read(grievanceDownloaderProvider)(
        widget.id,
        category,
        _note.text.trim(),
        'complaint-${letter.reference}.pdf',
      );
    } on Object {
      saved = false;
    }
    if (!mounted) return;
    setState(() => _busy = false);
    if (!saved) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(l.downloadFailed)));
    }
  }

  Future<void> _copy(String text) async {
    final l = AppLocalizations.of(context);
    await Clipboard.setData(ClipboardData(text: text));
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(l.complaintCopied)));
  }

  List<Widget> _choose(AppLocalizations l) => [
    Text(l.complaintAsk, style: AppText.title),
    const SizedBox(height: AppSpace.md),
    AppTextField(label: l.complaintNoteLabel, controller: _note, enabled: !_busy, maxLength: 200),
    const SizedBox(height: AppSpace.md),
    for (final c in GrievanceCategory.values) ...[
      AppButton.secondary(
        label: _label(l, c),
        loading: _busy && _category == c,
        onPressed: _busy ? null : () => unawaited(_write(c)),
      ),
      const SizedBox(height: AppSpace.xs),
    ],
    if (_problem != null) ...[
      const SizedBox(height: AppSpace.sm),
      InlineMessage(message: _problem!),
    ],
  ];

  List<Widget> _ready(AppLocalizations l, GrievanceLetter letter, bool canSave, bool hindi) {
    final text = letter.text(hindi: hindi);
    return [
      Semantics(liveRegion: true, child: Text(l.complaintReady, style: AppText.title)),
      const SizedBox(height: AppSpace.md),
      Text(l.complaintNumber, style: AppText.caption),
      SelectableText(letter.reference, style: AppText.title.copyWith(letterSpacing: 1.5)),
      const SizedBox(height: AppSpace.md),
      Container(
        padding: const EdgeInsets.all(AppSpace.md),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(AppRadius.lg),
          border: Border.all(color: AppColors.border),
        ),
        child: SelectableText(text, style: AppText.body),
      ),
      const SizedBox(height: AppSpace.sm),
      Text(l.complaintTakeIt, style: AppText.caption),
      const SizedBox(height: AppSpace.md),
      AppButton(label: l.complaintCopy, icon: Glyph.copy, onPressed: () => unawaited(_copy(text))),
      if (canSave) ...[
        const SizedBox(height: AppSpace.xs),
        AppButton.secondary(
          label: l.complaintDownload,
          icon: Glyph.description,
          loading: _busy,
          onPressed: _busy ? null : () => unawaited(_download()),
        ),
      ],
      const SizedBox(height: AppSpace.xs),
      AppButton.ghost(label: l.complaintChange, onPressed: () => setState(() => _letter = null)),
      AppButton.ghost(label: l.backToHome, onPressed: () => context.go('/home')),
    ];
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final letter = _letter;
    return PageScaffold(
      title: l.complaintTitle,
      children: letter == null
          ? _choose(l)
          : _ready(l, letter, ref.watch(canSaveFileProvider), hindi),
    );
  }
}

import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/compact.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/components/page_scaffold.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../core/language/language.dart';
import '../../../core/platform/browser.dart';
import '../../../l10n/app_localizations.dart';
import '../../auth/data/auth_models.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../voice/data/speaker.dart';
import '../application/application_controller.dart';
import '../data/application_models.dart';
import 'application_parts.dart';
import '../../../core/design/components/app_icon.dart';
import '../../../core/design/components/tick_mark.dart';

class ReceiptScreen extends ConsumerStatefulWidget {
  const ReceiptScreen({super.key, this.id});

  final String? id;

  @override
  ConsumerState<ReceiptScreen> createState() => _ReceiptScreenState();
}

class _ReceiptScreenState extends ConsumerState<ReceiptScreen> {
  String? _spoken;
  late final Speaker _speaker;

  @override
  void initState() {
    super.initState();
    _speaker = ref.read(speakerProvider);
    if (widget.id == null && ref.read(applicationControllerProvider).form == null) {
      unawaited(Future.microtask(ref.read(applicationControllerProvider.notifier).load));
    }
  }

  @override
  void dispose() {
    unawaited(_speaker.stop());
    super.dispose();
  }

  String _spokenNumber(String reference) => reference.split('').join(' ');

  Future<void> _read(ApplicationForm form) async {
    final reference = form.reference;
    if (reference == null) return;
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    final l = AppLocalizations.of(context);
    final text = l.receiptSpoken(
      form.title(hindi: language == AppLanguage.hi),
      _spokenNumber(reference),
    );
    try {
      await ref.read(speakerProvider).speak(text, language: language.speechLocale);
    } on Object {
      return;
    }
  }

  void _readOnce(ApplicationForm form) {
    if (form.status != ApplicationStatus.submitted || _spoken == form.reference) return;
    _spoken = form.reference;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(_read(form));
    });
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final id = widget.id;
    final AsyncValue<ApplicationForm?> loaded = id == null
        ? switch (ref.watch(applicationControllerProvider)) {
            final v when v.problem != null => AsyncError(v.problem!, StackTrace.current),
            final v when v.loading && v.form == null => const AsyncLoading(),
            final v => AsyncData(v.form),
          }
        : ref.watch(oneApplicationProvider(id));
    return PageScaffold(
      title: l.receiptTitle,
      children: switch (loaded) {
        AsyncData(:final value?) => _body(value),
        AsyncData() => [
          EmptyState(
            icon: Glyph.assignment,
            animation: AppAnimation.folderStack,
            title: l.applicationNone,
            body: l.applicationNoneHint,
            action: AppButton(label: l.backToHome, onPressed: () => context.go('/home')),
          ),
        ],
        AsyncError(:final error) => [
          InlineMessage(message: error is ApiException ? error.message(l) : l.errorGeneric),
        ],
        _ => [
          const Padding(
            padding: EdgeInsets.only(top: AppSpace.xxl),
            child: Center(child: CircularProgressIndicator(color: AppColors.ink)),
          ),
        ],
      },
    );
  }

  List<Widget> _body(ApplicationForm form) {
    final l = AppLocalizations.of(context);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    if (form.status == ApplicationStatus.cancelled) {
      return [
        EmptyState(
          icon: Glyph.block,
          title: form.title(hindi: hindi),
          body: l.receiptCancelled,
          action: AppButton(label: l.backToHome, onPressed: () => context.go('/home')),
        ),
      ];
    }
    if (form.status != ApplicationStatus.submitted) {
      return [
        EmptyState(
          icon: Glyph.editNote,
          animation: AppAnimation.formFill,
          title: form.title(hindi: hindi),
          body: l.receiptPending,
          action: AppButton(label: l.receiptContinue, onPressed: () => context.go('/application')),
        ),
      ];
    }
    _readOnce(form);
    final reference = form.reference ?? '';
    return [
      _Ticket(
        title: form.title(hindi: hindi),
        status: l.receiptTitle,
        label: l.receiptNumberLabel,
        reference: reference,
        spoken: _spokenNumber(reference),
      ),
      const SizedBox(height: AppSpace.md),
      IntrinsicHeight(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _Tool(icon: Glyph.volumeUp, label: l.receiptReadAgain, onTap: () => _read(form)),
            const SizedBox(width: AppSpace.xs),
            _Tool(
              icon: Glyph.copy,
              label: l.receiptCopy,
              onTap: () async {
                await Clipboard.setData(ClipboardData(text: reference));
                if (!mounted) return;
                ScaffoldMessenger.of(context)
                    .showSnackBar(SnackBar(content: Text(l.receiptCopied)));
              },
            ),
            if (canPrint) ...[
              const SizedBox(width: AppSpace.xs),
              _Tool(icon: Glyph.print, label: l.receiptPrint, onTap: printPage),
            ],
          ],
        ),
      ),
      if (form.id != null) _Track(id: form.id!, reference: reference),
      SectionTitle(l.receiptNext),
      Text(l.receiptNextBody, style: AppText.body),
      if (form.portalUrl.isNotEmpty) ...[
        const SizedBox(height: AppSpace.sm),
        AppButton.ghost(
          label: l.receiptPortal,
          icon: Glyph.openInNew,
          onPressed: () => openLink(form.portalUrl),
        ),
      ],
      const SizedBox(height: AppSpace.md),
      FoldSection(
        title: l.seeWhatWasSent,
        summary: l.filledCount(form.fields.where((f) => f.filled).length),
        child: FilledFields(form: form, open: true),
      ),
      const SizedBox(height: AppSpace.lg),
      AppButton(label: l.backToHome, onPressed: () => context.go('/home')),
    ];
  }
}

class _Track extends ConsumerStatefulWidget {
  const _Track({required this.id, required this.reference});

  final String id;
  final String reference;

  @override
  ConsumerState<_Track> createState() => _TrackState();
}

class _TrackState extends ConsumerState<_Track> {
  bool _saving = false;

  Future<void> _download(DocumentKind kind) async {
    if (_saving) return;
    final l = AppLocalizations.of(context);
    setState(() => _saving = true);
    var saved = false;
    try {
      saved = await ref.read(documentDownloaderProvider)(
        widget.id,
        kind,
        '${kind.name}-${widget.reference}.pdf',
      );
    } on Object {
      saved = false;
    }
    if (!mounted) return;
    setState(() => _saving = false);
    if (!saved) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(l.downloadFailed)));
    }
  }

  Widget _step(AppLocalizations l, bool hindi, TrackStep step) {
    final label = step.label(hindi: hindi);
    final date = step.done && step.at != null
        ? DateFormat.MMMd(l.localeName).format(step.at!)
        : null;
    return Semantics(
      label: '$label, ${step.done ? l.stepDone : l.stepPending}${date == null ? '' : ', $date'}',
      excludeSemantics: true,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: AppSpace.xxs),
        child: Row(
          children: [
            if (step.done)
              const TickMark()
            else
              Container(
                width: 24,
                height: 24,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: AppColors.borderStrong, width: 2),
                ),
              ),
            const SizedBox(width: AppSpace.sm),
            Expanded(
              child: Text(
                label,
                style: step.done
                    ? AppText.bodyStrong
                    : AppText.body.copyWith(color: AppColors.textSecondary),
              ),
            ),
            if (date != null) Text(date, style: AppText.caption),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final hindi = l.localeName == 'hi';
    final track = ref.watch(trackProvider(widget.id));
    final canSave = ref.watch(canSaveFileProvider);
    final certificateReady = track.value?.certificateReady ?? false;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionTitle(l.trackTitle),
        if (track.hasValue)
          Column(children: [for (final step in track.requireValue.steps) _step(l, hindi, step)])
        else if (track.hasError)
          AppButton.ghost(
            label: l.tryAgain,
            icon: Glyph.refresh,
            onPressed: () => ref.invalidate(trackProvider(widget.id)),
          ),
        if (canSave) ...[
          const SizedBox(height: AppSpace.sm),
          AppButton.ghost(
            label: l.downloadAcknowledgement,
            icon: Glyph.description,
            onPressed: _saving ? null : () => unawaited(_download(DocumentKind.acknowledgement)),
          ),
          if (certificateReady)
            AppButton.ghost(
              label: l.downloadCertificate,
              icon: Glyph.verified,
              onPressed: _saving ? null : () => unawaited(_download(DocumentKind.certificate)),
            ),
        ],
        AppButton.ghost(
          label: l.complaintLink,
          icon: Glyph.editNote,
          onPressed: () => context.push('/applications/${widget.id}/complaint'),
        ),
      ],
    );
  }
}

class _Tool extends StatelessWidget {
  const _Tool({required this.icon, required this.label, required this.onTap});

  final Glyph icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Expanded(
    child: Semantics(
      button: true,
      label: label,
      excludeSemantics: true,
      child: Material(
        color: AppColors.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.lg),
          side: const BorderSide(color: AppColors.border),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(AppRadius.lg),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: AppSpace.sm, horizontal: AppSpace.xxs),
            child: Column(
              children: [
                AppIcon(icon),
                const SizedBox(height: AppSpace.xxs),
                Text(
                  label,
                  style: AppText.caption.copyWith(color: AppColors.textPrimary),
                  textAlign: TextAlign.center,
                  maxLines: 2,
                ),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}

class _Ticket extends StatelessWidget {
  const _Ticket({
    required this.title,
    required this.status,
    required this.label,
    required this.reference,
    required this.spoken,
  });

  final String title;
  final String status;
  final String label;
  final String reference;
  final String spoken;

  @override
  Widget build(BuildContext context) {
    const notch = 14.0;
    final faint = AppColors.onInk.withValues(alpha: 0.7);
    return ClipRRect(
      borderRadius: BorderRadius.circular(AppRadius.xl),
      child: ColoredBox(
        color: AppColors.ink,
        child: Stack(
          children: [
            Column(
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(
                    AppSpace.lg,
                    AppSpace.lg,
                    AppSpace.lg,
                    AppSpace.md,
                  ),
                  child: Column(
                    children: [
                      Container(
                        width: 88,
                        height: 88,
                        alignment: Alignment.center,
                        decoration: const BoxDecoration(
                          color: AppColors.surface,
                          shape: BoxShape.circle,
                        ),
                        child: const LetterMark(glyph: Glyph.receipt, done: true, size: 70),
                      ),
                      const SizedBox(height: AppSpace.sm),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: AppSpace.sm,
                          vertical: AppSpace.xxs,
                        ),
                        decoration: BoxDecoration(
                          color: AppColors.successSoft,
                          borderRadius: BorderRadius.circular(AppRadius.pill),
                        ),
                        child: Text(
                          status,
                          style: AppText.label.copyWith(color: AppColors.success),
                        ),
                      ),
                      const SizedBox(height: AppSpace.sm),
                      Text(
                        title,
                        style: AppText.heading.copyWith(color: AppColors.onInk),
                        textAlign: TextAlign.center,
                      ),
                    ],
                  ),
                ),
                SizedBox(
                  height: notch * 2,
                  child: CustomPaint(
                    size: const Size.fromHeight(notch * 2),
                    painter: _Perforation(color: faint.withValues(alpha: 0.45)),
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(
                    AppSpace.lg,
                    AppSpace.sm,
                    AppSpace.lg,
                    AppSpace.lg,
                  ),
                  child: Column(
                    children: [
                      Text(label, style: AppText.caption.copyWith(color: faint)),
                      const SizedBox(height: AppSpace.xs),
                      Semantics(
                        label: '$label: $spoken',
                        excludeSemantics: true,
                        child: SelectableText(
                          reference,
                          style: AppText.title.copyWith(
                            color: AppColors.onInk,
                            letterSpacing: 2.5,
                            fontFeatures: const [FontFeature.tabularFigures()],
                          ),
                          textAlign: TextAlign.center,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Perforation extends CustomPainter {
  const _Perforation({required this.color});

  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final y = size.height / 2;
    final paint = Paint()
      ..color = color
      ..strokeWidth = 1.5;
    for (var x = 28.0; x < size.width - 28; x += 12) {
      canvas.drawLine(Offset(x, y), Offset(x + 6, y), paint);
    }
    final cut = Paint()..color = AppColors.canvas;
    canvas.drawCircle(Offset(0, y), 14, cut);
    canvas.drawCircle(Offset(size.width, y), 14, cut);
  }

  @override
  bool shouldRepaint(_Perforation old) => old.color != color;
}

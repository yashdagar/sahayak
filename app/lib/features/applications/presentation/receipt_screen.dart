import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_lottie.dart';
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
import '../application/application_controller.dart';
import '../data/application_models.dart';
import 'application_parts.dart';
import '../../../core/design/components/app_icon.dart';

class ReceiptScreen extends ConsumerStatefulWidget {
  const ReceiptScreen({super.key, this.id});

  final String? id;

  @override
  ConsumerState<ReceiptScreen> createState() => _ReceiptScreenState();
}

class _ReceiptScreenState extends ConsumerState<ReceiptScreen> {
  String? _spoken;

  @override
  void initState() {
    super.initState();
    if (widget.id == null && ref.read(applicationControllerProvider).form == null) {
      unawaited(Future.microtask(ref.read(applicationControllerProvider.notifier).load));
    }
  }

  @override
  void dispose() {
    unawaited(ref.read(speakerProvider).stop());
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
      Container(
        padding: const EdgeInsets.all(AppSpace.lg),
        decoration: BoxDecoration(
          color: AppColors.successSoft,
          borderRadius: BorderRadius.circular(AppRadius.xl),
        ),
        child: Column(
          children: [
            const AppLottie(AppAnimation.receiptStamp, size: 104),
            const SizedBox(height: AppSpace.sm),
            Text(
              form.title(hindi: hindi),
              style: AppText.heading,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: AppSpace.md),
            Text(l.receiptNumberLabel, style: AppText.caption),
            const SizedBox(height: AppSpace.xxs),
            Semantics(
              label: '${l.receiptNumberLabel}: ${_spokenNumber(reference)}',
              excludeSemantics: true,
              child: SelectableText(
                reference,
                style: AppText.title.copyWith(letterSpacing: 1.5),
                textAlign: TextAlign.center,
              ),
            ),
          ],
        ),
      ),
      const SizedBox(height: AppSpace.md),
      Row(
        children: [
          _Tool(icon: Glyph.volumeUp, label: l.receiptReadAgain, onTap: () => _read(form)),
          const SizedBox(width: AppSpace.xs),
          _Tool(
            icon: Glyph.copy,
            label: l.receiptCopy,
            onTap: () async {
              await Clipboard.setData(ClipboardData(text: reference));
              if (!mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(l.receiptCopied)));
            },
          ),
          if (canPrint) ...[
            const SizedBox(width: AppSpace.xs),
            _Tool(icon: Glyph.print, label: l.receiptPrint, onTap: printPage),
          ],
        ],
      ),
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

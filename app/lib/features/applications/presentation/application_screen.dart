import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_lottie.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/components/page_scaffold.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../../core/language/language.dart';
import '../../../l10n/app_localizations.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../conversation/presentation/conversation_view.dart' show HeardLine;
import '../../voice/application/voice_controller.dart';
import '../../voice/presentation/voice_panel.dart';
import '../application/application_controller.dart';
import '../data/spoken_date.dart';
import '../data/application_models.dart';
import 'application_parts.dart';
import '../../../core/design/components/app_icon.dart';

String receiptPath(ApplicationForm? form) =>
    form?.id == null ? '/receipt' : '/applications/${form!.id}';

class ApplicationScreen extends ConsumerStatefulWidget {
  const ApplicationScreen({super.key});

  @override
  ConsumerState<ApplicationScreen> createState() => _ApplicationScreenState();
}

class _ApplicationScreenState extends ConsumerState<ApplicationScreen> {
  @override
  void initState() {
    super.initState();
    unawaited(Future.microtask(ref.read(applicationControllerProvider.notifier).load));
  }

  Future<void> _cancel() async {
    final l = AppLocalizations.of(context);
    final sure = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        content: Text(l.applicationCancelAsk, style: AppText.body),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialog, false), child: Text(l.applicationKeep)),
          TextButton(
            onPressed: () => Navigator.pop(dialog, true),
            child: Text(l.applicationCancelYes, style: const TextStyle(color: AppColors.danger)),
          ),
        ],
      ),
    );
    if (sure != true || !mounted) return;
    if (await ref.read(applicationControllerProvider.notifier).cancel() && mounted) {
      context.go('/home');
    }
  }

  Future<void> _submit() async {
    final controller = ref.read(applicationControllerProvider.notifier);
    if (!await controller.consent(agree: true) || !mounted) return;
    context.go(receiptPath(ref.read(applicationControllerProvider).form));
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final view = ref.watch(applicationControllerProvider);
    final form = view.form;
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final open =
        form != null &&
        (form.status == ApplicationStatus.collecting || form.status == ApplicationStatus.review);
    return PageScaffold(
      animation: AppAnimation.formFill,
      title: form == null ? l.applicationTitle : form.title(hindi: hindi),
      actions: [
        if (open)
          IconButton(
            tooltip: l.applicationCancel,
            onPressed: view.saving ? null : _cancel,
            icon: const AppIcon(Glyph.delete),
          ),
      ],
      bottom: open && form.status == ApplicationStatus.collecting
          ? const _VoiceBar()
          : open && form.status == ApplicationStatus.review
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                AppButton(label: l.applicationSubmit, loading: view.saving, onPressed: _submit),
                const SizedBox(height: AppSpace.xs),
                AppButton.secondary(
                  label: l.applicationNotNow,
                  onPressed: () => context.go('/home'),
                ),
              ],
            )
          : null,
      children: [
        if (view.problem != null) ...[
          InlineMessage(message: view.problem!.message(l)),
          const SizedBox(height: AppSpace.sm),
        ],
        if (view.loading && form == null)
          const Padding(
            padding: EdgeInsets.only(top: AppSpace.xxl),
            child: Center(child: CircularProgressIndicator(color: AppColors.ink)),
          )
        else if (!open)
          _Closed(form: form)
        else ...[
          const Center(child: AppLottie(AppAnimation.formFill, size: 112)),
          const SizedBox(height: AppSpace.sm),
          FormProgress(form: form),
          const SizedBox(height: AppSpace.md),
          if (form.status == ApplicationStatus.review)
            const _Review()
          else if (form.next case final next?)
            _Question(key: ValueKey(next.id), field: next, saving: view.saving),
          FilledFields(form: form, open: form.status == ApplicationStatus.review),
          if (form.atPortal.isNotEmpty) ...[
            const SizedBox(height: AppSpace.sm),
            Text(l.applicationAtPortalNote, style: AppText.caption),
          ],
        ],
      ],
    );
  }
}

class _Closed extends StatelessWidget {
  const _Closed({required this.form});

  final ApplicationForm? form;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final form = this.form;
    if (form != null && form.status == ApplicationStatus.submitted) {
      return EmptyState(
        icon: Glyph.verified,
        animation: AppAnimation.receiptStamp,
        title: l.receiptTitle,
        body: form.reference ?? '',
        action: AppButton(label: l.seeReceipt, onPressed: () => context.go(receiptPath(form))),
      );
    }
    return EmptyState(
      icon: Glyph.assignment,
      animation: AppAnimation.formFill,
      title: l.applicationNone,
      body: l.applicationNoneHint,
      action: AppButton(label: l.backToHome, onPressed: () => context.go('/home')),
    );
  }
}

class _Review extends StatelessWidget {
  const _Review();

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return Container(
      padding: const EdgeInsets.all(AppSpace.md),
      decoration: BoxDecoration(
        color: AppColors.successSoft,
        borderRadius: BorderRadius.circular(AppRadius.lg),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const AppLottie(AppAnimation.successTick, size: 48),
              const SizedBox(width: AppSpace.xs),
              Expanded(child: Text(l.applicationReviewTitle, style: AppText.heading)),
            ],
          ),
          const SizedBox(height: AppSpace.xs),
          Text(l.applicationReviewAsk, style: AppText.body),
          const SizedBox(height: AppSpace.sm),
          Text(l.applicationConsentNote, style: AppText.caption),
        ],
      ),
    );
  }
}

const _numberKinds = {'number', 'phone', 'account'};

final _yes = RegExp(
  r'\b(yes|yeah|ok|okay|sahi|theek|thik|haan|han|ha|correct)\b|हाँ|हां|सही|ठीक|जी',
);
final _no = RegExp(r'\b(no|nahi|nahin|galat|wrong)\b|नहीं|ना\b|गलत');

class _VoiceBar extends ConsumerWidget {
  const _VoiceBar();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final voice = ref.watch(voiceControllerProvider);
    final listening = voice.phase == VoicePhase.listening;
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (listening) HeardLine(text: voice.partial, live: true, level: voice.level),
        const VoicePanel(compact: true, paused: false),
      ],
    );
  }
}

class _Question extends ConsumerStatefulWidget {
  const _Question({super.key, required this.field, required this.saving});

  final FormFieldInfo field;
  final bool saving;

  @override
  ConsumerState<_Question> createState() => _QuestionState();
}

class _QuestionState extends ConsumerState<_Question> {
  final _text = TextEditingController();
  final _focus = FocusNode();
  String? _said;
  Object? _pending;
  String _pendingText = '';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      _focus.requestFocus();
      ref.read(formVoiceProvider.notifier).set(on: true);
      unawaited(_ask());
    });
  }

  Future<void> _ask() async {
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    final speaker = ref.read(speakerProvider);
    final said = AppLocalizations.of(context).applicationAsk(widget.field.label(hindi: hindi));
    await speaker.speak(said, language: language.speechLocale);
    if (!mounted || !ref.read(handsFreeProvider)) return;
    final voice = ref.read(voiceControllerProvider.notifier);
    if (ref.read(voiceControllerProvider).canListen) await voice.startListening();
  }

  Future<void> _tell(String text) async {
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    await ref.read(speakerProvider).speak(text, language: language.speechLocale);
  }

  void _heard(VoiceState? previous, VoiceState next) {
    if (next.phase != VoicePhase.processing || previous?.phase == VoicePhase.processing) return;
    final words = next.heard?.transcript?.trim() ?? '';
    ref.read(voiceControllerProvider.notifier).finishProcessing();
    if (words.isEmpty || widget.saving) return;
    final l = AppLocalizations.of(context);
    final said = words.toLowerCase();
    if (_pending != null) {
      if (_yes.hasMatch(said) && !_no.hasMatch(said)) {
        unawaited(_confirm());
      } else if (_no.hasMatch(said)) {
        unawaited(_again());
      }
      return;
    }
    final field = widget.field;
    Object? value;
    var shown = words;
    switch (field.kind) {
      case 'choice':
        final match = field.choices.where(
          (c) =>
              said.contains(c.toLowerCase()) ||
              said.contains(choiceLabel(field.id, c, l).toLowerCase()),
        );
        if (match.isEmpty) {
          unawaited(_tell(l.applicationAsk(field.label(hindi: _hindi))));
          return;
        }
        value = match.first;
        shown = choiceLabel(field.id, match.first, l);
      case 'date':
        final date = spokenDate(words, DateTime.now());
        if (date == null) {
          unawaited(_retryDate());
          return;
        }
        value = date;
        shown = date.split('-').reversed.join('-');
      default:
        value = _typed(words);
    }
    setState(() {
      _said = words;
      _pending = value;
      _pendingText = shown;
    });
    unawaited(_tell(l.applicationHeard(shown)));
  }

  Future<void> _retryDate() => _tell(AppLocalizations.of(context).applicationDateRetry);

  bool get _hindi => Localizations.localeOf(context).languageCode == 'hi';

  Future<void> _confirm() async {
    final value = _pending;
    if (value == null) return;
    setState(() {
      _pending = null;
      _said = null;
    });
    await _save(value);
  }

  Future<void> _again() async {
    setState(() {
      _pending = null;
      _said = null;
    });
    await _ask();
  }

  @override
  void dispose() {
    final voice = ref.read(formVoiceProvider.notifier);
    Future.microtask(() => voice.set(on: false));
    unawaited(ref.read(speakerProvider).stop());
    _text.dispose();
    _focus.dispose();
    super.dispose();
  }

  Future<void> _save(Object value) async {
    if (value is String && value.trim().isEmpty) return;
    final saved = await ref
        .read(applicationControllerProvider.notifier)
        .fill(widget.field.id, value is String ? value.trim() : value);
    if (!saved && mounted) _focus.requestFocus();
  }

  Object _typed(String text) {
    if (widget.field.kind != 'number') return text;
    return int.tryParse(text.replaceAll(RegExp('[^0-9]'), '')) ?? text;
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final picked = await showDatePicker(
      context: context,
      firstDate: DateTime(now.year - 100),
      lastDate: now,
      initialDate: DateTime(now.year - 5),
    );
    if (picked == null) return;
    String two(int n) => n.toString().padLeft(2, '0');
    await _save('${picked.year}-${two(picked.month)}-${two(picked.day)}');
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final field = widget.field;
    final label = field.label(hindi: hindi);
    ref.listen(voiceControllerProvider, _heard);
    return Container(
      margin: const EdgeInsets.only(bottom: AppSpace.sm),
      padding: const EdgeInsets.all(AppSpace.md),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(AppRadius.lg),
        border: Border.all(color: AppColors.borderStrong),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(liveRegion: true, child: Text(l.applicationAsk(label), style: AppText.heading)),
          const SizedBox(height: AppSpace.md),
          if (_pending != null && _said != null) ...[
            HeardLine(text: _said!),
            const SizedBox(height: AppSpace.sm),
            Semantics(
              liveRegion: true,
              child: Text(l.applicationHeard(_pendingText), style: AppText.bodyStrong),
            ),
            const SizedBox(height: AppSpace.sm),
            AppButton(label: l.applicationRight, loading: widget.saving, onPressed: _confirm),
            const SizedBox(height: AppSpace.xs),
            AppButton.secondary(label: l.applicationWrong, onPressed: _again),
          ] else
            const SizedBox(height: AppSpace.sm),
          if (_pending == null)
            ...switch (field.kind) {
              'choice' => [
                for (final choice in field.choices)
                  Padding(
                    padding: const EdgeInsets.only(bottom: AppSpace.xs),
                    child: AppButton.secondary(
                      label: choiceLabel(field.id, choice, l),
                      onPressed: widget.saving ? null : () => _save(choice),
                    ),
                  ),
              ],
              'date' => [
                AppButton(
                  label: l.applicationPickDate,
                  icon: Glyph.calendar,
                  loading: widget.saving,
                  onPressed: _pickDate,
                ),
              ],
              _ => [
                AppTextField(
                  label: label,
                  hint: l.applicationTypeHere,
                  controller: _text,
                  focusNode: _focus,
                  keyboardType: _numberKinds.contains(field.kind) ? TextInputType.number : null,
                  textInputAction: TextInputAction.done,
                  onSubmitted: (v) => _save(_typed(v)),
                ),
                const SizedBox(height: AppSpace.sm),
                AppButton(
                  label: l.applicationSave,
                  loading: widget.saving,
                  onPressed: () => _save(_typed(_text.text)),
                ),
              ],
            },
        ],
      ),
    );
  }
}

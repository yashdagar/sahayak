import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/voice_glyphs.dart';
import '../../../core/design/components/chat_bubble.dart';
import '../../../core/design/components/compact.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../voice/application/voice_controller.dart';
import '../../voice/presentation/voice_panel.dart';
import '../../voice/presentation/voice_wave.dart';
import '../application/conversation_controller.dart';
import '../data/conversation_models.dart';
import 'printable_card.dart';
import '../data/document_picker.dart';
import 'input_cards.dart';
import '../../../l10n/app_localizations.dart';
import '../../../core/design/components/app_icon.dart';

class ConversationView extends ConsumerStatefulWidget {
  const ConversationView({super.key});

  @override
  ConsumerState<ConversationView> createState() => _ConversationViewState();
}

class _ConversationViewState extends ConsumerState<ConversationView> {
  final _scroll = ScrollController();
  final _typed = TextEditingController();
  final _typing = FocusNode();

  @override
  void dispose() {
    _scroll.dispose();
    _typed.dispose();
    _typing.dispose();
    super.dispose();
  }

  void _toTop() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scroll.hasClients) return;
      unawaited(_scroll.animateTo(0, duration: AppMotion.slow, curve: AppMotion.curve));
    });
  }

  Future<void> _pick(String doc, PickSource source) async {
    final file = await ref.read(documentPickerProvider).pick(source);
    if (file == null || !mounted) return;
    await ref.read(conversationControllerProvider.notifier).uploadDocument(doc, file);
  }

  void _send(String text, {bool masked = false}) =>
      unawaited(ref.read(conversationControllerProvider.notifier).send(text, masked: masked));

  void _sendTyped() {
    final text = _typed.text;
    if (text.trim().isEmpty) return;
    _typed.clear();
    final lines = ref.read(conversationControllerProvider).lines;
    _send(text, masked: currentStep(lines)?.input?.masked ?? false);
  }

  @override
  Widget build(BuildContext context) {
    final chat = ref.watch(conversationControllerProvider);
    final voice = ref.watch(voiceControllerProvider);
    ref.listen(conversationControllerProvider, (previous, next) {
      if (previous?.lines.length == next.lines.length) return;
      if (currentStep(previous?.lines ?? const [])?.seq != currentStep(next.lines)?.seq) {
        _typed.clear();
      }
      _toTop();
      if (typeSuggested(next.lines) && !typeSuggested(previous?.lines ?? const [])) {
        _typing.requestFocus();
      }
    });

    ref.listen(voiceControllerProvider, (previous, next) {
      if (next.interruption == Interruption.voiceDown &&
          previous?.interruption != Interruption.voiceDown) {
        _typing.requestFocus();
      }
    });

    final l = AppLocalizations.of(context);
    final language = Localizations.localeOf(context).languageCode;
    final listening = voice.phase == VoicePhase.listening;
    final thinking = chat.status == ChatStatus.sending || voice.phase == VoicePhase.processing;
    final current = currentStep(chat.lines);
    final said = lastSaid(chat.lines);
    final suggestTyping = typeSuggested(chat.lines);
    final busy = thinking || chat.status == ChatStatus.waiting || chat.finished;

    return Column(
      children: [
        StepProgress(profile: chat.profile, finished: chat.finished),
        Expanded(
          child: ListView(
            controller: _scroll,
            padding: const EdgeInsets.fromLTRB(AppSpace.page, AppSpace.md, AppSpace.page, 0),
            children: [
              if (chat.status == ChatStatus.starting) const _Thinking(),
              if (chat.status == ChatStatus.failed && chat.lines.isEmpty)
                _Notice(
                  text: chat.problem?.message(l) ?? l.conversationStartFailed,
                  action: l.tryAgain,
                  onAction: () =>
                      unawaited(ref.read(conversationControllerProvider.notifier).begin()),
                ),
              if (chat.form != null) FormCard(form: chat.form!),
              if (chat.results.isNotEmpty) ...[SchemesCard(results: chat.results)],
              if (current != null)
                QuestionCard(
                  key: ValueKey('step-${current.seq}'),
                  line: current,
                  language: language,
                  speaking: chat.speaking,
                  level: chat.speakingLevel,
                  onReplay: () =>
                      unawaited(ref.read(conversationControllerProvider.notifier).replay()),
                ),
              if (chat.printable && !chat.finished && chat.id != null)
                PrintableCard(conversationId: chat.id!),
              if (listening)
                HeardLine(text: voice.partial, live: true, level: voice.level)
              else if (said != null && !thinking)
                HeardLine(text: said.text),
              if (thinking) const _Thinking(),
              if (current != null && !busy && !listening)
                _InputArea(
                  line: current,
                  language: language,
                  onAnswer: _send,
                  onSample: (doc) =>
                      unawaited(ref.read(conversationControllerProvider.notifier).shareSample(doc)),
                  onPick: (doc, source) => unawaited(_pick(doc, source)),
                ),
              if (current != null && current.options.isNotEmpty && !busy && !listening)
                ChoiceList(
                  options: current.options,
                  language: language,
                  onChoose: (o) =>
                      unawaited(ref.read(conversationControllerProvider.notifier).choose(o)),
                ),
              if (chat.finished && chat.profile.isNotEmpty)
                KnownSummary(profile: chat.profile)
              else if (chat.profile.isNotEmpty || chat.unknown.isNotEmpty)
                DetailsList(
                  profile: chat.profile,
                  unknown: chat.unknown,
                  onChange: busy
                      ? null
                      : (field) => unawaited(
                          ref.read(conversationControllerProvider.notifier).change(field),
                        ),
                ),
              if (chat.finished) ...[
                const SizedBox(height: AppSpace.md),
                Center(
                  child: TextButton.icon(
                    onPressed: () =>
                        unawaited(ref.read(conversationControllerProvider.notifier).begin()),
                    icon: const AppIcon(Glyph.refresh),
                    label: Text(l.startAgain, style: AppText.bodyStrong),
                  ),
                ),
              ],
              const SizedBox(height: AppSpace.md),
            ],
          ),
        ),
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
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                VoicePanel(compact: true, paused: !chat.handsFree),
                const SizedBox(height: AppSpace.xs),
                _TypeInstead(
                  spec: current?.input,
                  language: language,
                  controller: _typed,
                  focus: _typing,
                  onSend: _sendTyped,
                  enabled: !chat.finished,
                  suggested: suggestTyping,
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

ChatLine? currentStep(List<ChatLine> lines) {
  for (final line in lines.reversed) {
    if (line.who == Who.agent) return line;
  }
  return null;
}

ChatLine? lastSaid(List<ChatLine> lines) {
  for (final line in lines.reversed) {
    if (line.who == Who.user) return line;
  }
  return null;
}

bool typeSuggested(List<ChatLine> lines) {
  final current = currentStep(lines);
  final field = current?.field;
  if (current == null || field == null || current.confirming) return false;
  var asked = 0;
  for (final line in lines.reversed) {
    if (line.who != Who.agent || line.confirming) continue;
    if (line.field != field) break;
    asked++;
  }
  return asked >= (field == 'name' ? 2 : 3);
}

const yesNoFields = {
  'marital_status',
  'other_pension',
  'owns_cultivable_land',
  'income_tax_payer',
  'government_employee',
};

List<String> quickAnswersFor(ChatLine line, AppLocalizations l) {
  if (line.expects == 'tap') {
    final label = line.input?.label(l.localeName) ?? '';
    return label.isEmpty ? const [] : [label];
  }
  if (line.confirming || line.expects == 'yes_no' || yesNoFields.contains(line.field)) {
    return [l.valueYes, l.valueNo];
  }
  return switch (line.field) {
    'gender' => [l.valueWoman, l.valueMan],
    'area' || 'area_type' => [l.valueVillage, l.valueTown],
    _ => const [],
  };
}

class StepProgress extends StatelessWidget {
  const StepProgress({super.key, required this.profile, required this.finished});

  final Map<String, dynamic> profile;
  final bool finished;

  @override
  Widget build(BuildContext context) {
    final saved = factFields.where(profile.containsKey).length;
    final value = progressFor(saved, finished: finished);
    return Padding(
      padding: const EdgeInsets.fromLTRB(AppSpace.page, AppSpace.sm, AppSpace.page, 0),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(AppRadius.pill),
        child: TweenAnimationBuilder<double>(
          tween: Tween(end: value),
          duration: AppMotion.slow,
          curve: AppMotion.curve,
          builder: (context, v, _) => LinearProgressIndicator(
            value: v,
            minHeight: 6,
            color: AppColors.ink,
            backgroundColor: AppColors.surfaceMuted,
          ),
        ),
      ),
    );
  }
}

double progressFor(int saved, {required bool finished}) {
  if (finished) return 1;
  return (0.1 + 0.85 * saved / factFields.length).clamp(0.1, 0.95);
}

class QuestionCard extends StatelessWidget {
  const QuestionCard({
    super.key,
    required this.line,
    required this.language,
    required this.speaking,
    required this.level,
    required this.onReplay,
  });

  final ChatLine line;
  final String language;
  final bool speaking;
  final double level;
  final VoidCallback onReplay;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return _Appear(
      child: AgentBubble(
        text: line.inLanguage(language),
        speaking: speaking,
        replayLabel: l.replay,
        onReplay: onReplay,
      ),
    );
  }
}

class HeardLine extends StatelessWidget {
  const HeardLine({super.key, required this.text, this.live = false, this.level = 0});

  final String text;
  final bool live;
  final double level;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.sm),
      child: UserBubble(
        label: live ? l.listeningNow : l.youSaid,
        child: live && text.isEmpty
            ? SizedBox(
                width: 72,
                child: VoiceWave(key: const ValueKey('voice-wave'), level: level, height: 56),
              )
            : Text(
                text,
                textAlign: TextAlign.right,
                style: AppText.bodyStrong.copyWith(
                  color: live ? AppColors.textSecondary : AppColors.textPrimary,
                  fontStyle: live ? FontStyle.italic : FontStyle.normal,
                ),
              ),
      ),
    );
  }
}

class QuickAnswers extends StatelessWidget {
  const QuickAnswers({super.key, required this.line, required this.onAnswer});

  final ChatLine line;
  final ValueChanged<String> onAnswer;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final answers = quickAnswersFor(line, l);
    if (answers.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              for (final (i, answer) in answers.indexed) ...[
                if (i > 0) const SizedBox(width: AppSpace.sm),
                Expanded(
                  child: SizedBox(
                    height: 56,
                    child: i == 0
                        ? FilledButton(
                            style: FilledButton.styleFrom(
                              backgroundColor: AppColors.ink,
                              foregroundColor: AppColors.onInk,
                            ),
                            onPressed: () => onAnswer(answer),
                            child: Text(
                              answer,
                              style: AppText.bodyStrong.copyWith(color: AppColors.onInk),
                            ),
                          )
                        : OutlinedButton(
                            onPressed: () => onAnswer(answer),
                            child: Text(answer, style: AppText.bodyStrong),
                          ),
                  ),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}

class _Thinking extends StatelessWidget {
  const _Thinking();

  @override
  Widget build(BuildContext context) => Align(
    alignment: Alignment.centerLeft,
    child: Padding(
      padding: const EdgeInsets.only(bottom: AppSpace.sm),
      child: Semantics(
        label: AppLocalizations.of(context).thinking,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: AppSpace.md, vertical: AppSpace.sm),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(AppRadius.lg),
            border: Border.all(color: AppColors.border),
          ),
          child: const SoundBars(size: 22),
        ),
      ),
    ),
  );
}

class _Notice extends StatelessWidget {
  const _Notice({required this.text, required this.action, required this.onAction});

  final String text;
  final String action;
  final VoidCallback onAction;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(AppSpace.md),
    decoration: BoxDecoration(
      color: AppColors.dangerSoft,
      borderRadius: BorderRadius.circular(AppRadius.lg),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(text, style: AppText.body.copyWith(color: AppColors.danger)),
        const SizedBox(height: AppSpace.sm),
        OutlinedButton(
          onPressed: onAction,
          child: Text(action, style: AppText.bodyStrong),
        ),
      ],
    ),
  );
}

class _InputArea extends StatelessWidget {
  const _InputArea({
    required this.line,
    required this.language,
    required this.onAnswer,
    required this.onSample,
    required this.onPick,
  });

  final ChatLine line;
  final String language;
  final ValueChanged<String> onAnswer;
  final ValueChanged<String> onSample;
  final void Function(String doc, PickSource source) onPick;

  @override
  Widget build(BuildContext context) {
    final input = line.input;
    if (input != null && input.isDocument && line.expects == 'document') {
      return DocumentCard(
        spec: input,
        language: language,
        onSample: () => onSample(input.doc),
        onPick: (source) => onPick(input.doc, source),
        onNone: () => onAnswer(AppLocalizations.of(context).documentNone),
      );
    }
    if (input != null && input.isCaptcha) {
      return CaptchaCard(imageUrl: input.imageUrl, step: line.seq ?? 0);
    }
    return QuickAnswers(line: line, onAnswer: onAnswer);
  }
}

class _TypeInstead extends StatelessWidget {
  const _TypeInstead({
    required this.spec,
    required this.language,
    required this.controller,
    required this.focus,
    required this.onSend,
    required this.enabled,
    required this.suggested,
  });

  final InputSpec? spec;
  final String language;
  final TextEditingController controller;
  final FocusNode focus;
  final VoidCallback onSend;
  final bool enabled;
  final bool suggested;

  @override
  Widget build(BuildContext context) => TextField(
    controller: controller,
    focusNode: focus,
    enabled: enabled,
    minLines: 1,
    maxLines: spec?.masked == true ? 1 : 3,
    maxLength: spec?.maxLength ?? 1000,
    obscureText: spec?.masked == true,
    enableSuggestions: spec?.masked != true,
    autocorrect: spec?.masked != true,
    keyboardType: spec?.numeric == true ? TextInputType.number : TextInputType.text,
    inputFormatters: [if (spec?.numeric == true) FilteringTextInputFormatter.digitsOnly],
    textInputAction: TextInputAction.send,
    onSubmitted: (_) => onSend(),
    style: AppText.body,
    decoration: InputDecoration(
      counterText: '',
      labelText: spec?.label(language),
      hintText: suggested
          ? AppLocalizations.of(context).typeSuggested
          : AppLocalizations.of(context).typeHint,
      isDense: true,
      prefixIcon: const Padding(
        padding: EdgeInsets.only(left: AppSpace.sm, right: AppSpace.xxs),
        child: AppIcon(Glyph.keyboard, size: 20),
      ),
      prefixIconConstraints: const BoxConstraints(minWidth: 44, minHeight: 44),
      enabledBorder: suggested
          ? OutlineInputBorder(
              borderRadius: BorderRadius.circular(AppRadius.md),
              borderSide: const BorderSide(color: AppColors.ink, width: 2),
            )
          : null,
      suffixIcon: Padding(
        padding: const EdgeInsets.only(right: AppSpace.xs),
        child: IconButton(
          tooltip: AppLocalizations.of(context).send,
          onPressed: enabled ? onSend : null,
          icon: const AppIcon(Glyph.send, size: 22),
        ),
      ),
    ),
  );
}

class _Appear extends StatelessWidget {
  const _Appear({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
    tween: Tween(begin: 0, end: 1),
    duration: MediaQuery.disableAnimationsOf(context) ? Duration.zero : AppMotion.slow,
    curve: AppMotion.curve,
    builder: (context, t, child) => Opacity(
      opacity: t,
      child: Transform.translate(offset: Offset(0, (1 - t) * 12), child: child),
    ),
    child: child,
  );
}

String factLabel(String field, AppLocalizations l) => switch (field) {
  'name' => l.factName,
  'age' => l.factAge,
  'gender' => l.factGender,
  'marital_status' => l.factMaritalStatus,
  'area' || 'area_type' => l.factArea,
  'annual_income' => l.factIncome,
  'other_pension' => l.factOtherPension,
  'owns_cultivable_land' => l.factLand,
  'income_tax_payer' => l.factIncomeTax,
  'government_employee' => l.factGovernmentJob,
  _ => field,
};

const factFields = [
  'name',
  'age',
  'gender',
  'marital_status',
  'area',
  'area_type',
  'annual_income',
  'other_pension',
  'owns_cultivable_land',
  'income_tax_payer',
  'government_employee',
];

String factValue(String field, Object? value, AppLocalizations l) => switch ((field, value)) {
  ('name', {'hi': final String hi, 'en': final String en}) => l.localeName == 'hi' ? hi : en,
  ('gender', 'female') => l.valueWoman,
  ('gender', _) => l.valueMan,
  ('marital_status', 'widow') => l.valueWidow,
  ('marital_status', 'widower') => l.valueWidower,
  ('marital_status', 'married') => l.valueMarried,
  ('marital_status', _) => l.valueSingle,
  ('area' || 'area_type', 'rural') => l.valueVillage,
  ('area' || 'area_type', _) => l.valueTown,
  ('annual_income', final int amount) => l.valueRupees(indianNumber(amount)),
  (_, true) => l.valueYes,
  (_, false) => l.valueNo,
  (_, final Object? v) => '$v',
};

String indianNumber(int value) {
  final digits = value.toString();
  if (digits.length <= 3) return digits;
  var head = digits.substring(0, digits.length - 3);
  final tail = digits.substring(digits.length - 3);
  final groups = <String>[];
  while (head.length > 2) {
    groups.insert(0, head.substring(head.length - 2));
    head = head.substring(0, head.length - 2);
  }
  if (head.isNotEmpty) groups.insert(0, head);
  return [...groups, tail].join(',');
}

class DetailsList extends StatelessWidget {
  const DetailsList({
    super.key,
    required this.profile,
    required this.unknown,
    required this.onChange,
  });

  final Map<String, dynamic> profile;
  final List<String> unknown;
  final ValueChanged<String>? onChange;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final fields = factFields.where((f) => profile.containsKey(f) || unknown.contains(f));
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.md),
      child: FactGrid(
        changeLabel: l.signupChange,
        facts: [
          for (final field in fields)
            Fact(
              label: factLabel(field, l),
              value: profile.containsKey(field) ? factValue(field, profile[field], l) : l.notKnown,
              muted: !profile.containsKey(field),
              onChange: onChange == null ? null : () => onChange!(field),
            ),
        ],
      ),
    );
  }
}

class KnownSummary extends StatelessWidget {
  const KnownSummary({super.key, required this.profile});

  final Map<String, dynamic> profile;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final fields = factFields.where(profile.containsKey).toList();
    final preview = fields.take(3).map((f) => factValue(f, profile[f], l)).join(' · ');
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.md),
      child: SummaryCard(
        icon: Glyph.person,
        animation: AppAnimation.detailsGrid,
        title: l.knowsTitle,
        subtitle: '${l.detailsSummary(fields.length)} · $preview',
        onTap: () => context.push('/profile/details'),
      ),
    );
  }
}

class ChoiceList extends StatelessWidget {
  const ChoiceList({
    super.key,
    required this.options,
    required this.language,
    required this.onChoose,
  });

  final List<ChoiceOption> options;
  final String language;
  final ValueChanged<ChoiceOption> onChoose;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.md),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (final option in options)
          Padding(
            padding: const EdgeInsets.only(bottom: AppSpace.sm),
            child: Material(
              color: AppColors.surface,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(AppRadius.lg),
                side: const BorderSide(color: AppColors.border),
              ),
              child: InkWell(
                borderRadius: BorderRadius.circular(AppRadius.lg),
                onTap: () => onChoose(option),
                child: Padding(
                  padding: const EdgeInsets.all(AppSpace.md),
                  child: Row(
                    children: [
                      CircleAvatar(
                        radius: 16,
                        backgroundColor: option.isNew ? AppColors.surfaceMuted : AppColors.ink,
                        child: option.isNew
                            ? const AppIcon(Glyph.add, size: 18)
                            : Text(
                                '${option.n}',
                                style: AppText.label.copyWith(color: AppColors.onInk),
                              ),
                      ),
                      const SizedBox(width: AppSpace.sm),
                      Expanded(child: Text(option.inLanguage(language), style: AppText.bodyStrong)),
                      const AppIcon(Glyph.chevronRight),
                    ],
                  ),
                ),
              ),
            ),
          ),
      ],
    ),
  );
}

class FormCard extends StatelessWidget {
  const FormCard({super.key, required this.form});

  final OpenedForm form;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final total = form.fields.length;
    final done = total - form.left;
    return _Appear(
      child: Padding(
        padding: const EdgeInsets.only(bottom: AppSpace.sm),
        child: SummaryCard(
          accent: true,
          icon: form.submitted ? Glyph.receipt : Glyph.assignment,
          animation: form.submitted ? AppAnimation.receiptStamp : AppAnimation.formFill,
          title: hindi ? form.titleHi : form.titleEn,
          subtitle: form.submitted
              ? '${l.statusSubmitted} · ${form.reference ?? ''}'
              : '${l.applicationProgress(done, total)} · ${l.openForm}',
          onTap: () => context.push(form.submitted ? '/receipt' : '/application'),
          child: form.submitted
              ? null
              : ClipRRect(
                  borderRadius: BorderRadius.circular(AppRadius.pill),
                  child: LinearProgressIndicator(
                    value: total == 0 ? 1 : done / total,
                    minHeight: 4,
                    color: AppColors.success,
                    backgroundColor: AppColors.surfaceMuted,
                  ),
                ),
        ),
      ),
    );
  }
}

(String, Color, Color, Glyph) schemeLook(SchemeStatus status, AppLocalizations l) =>
    switch (status) {
      SchemeStatus.eligible => (
        l.qualify,
        AppColors.success,
        AppColors.successSoft,
        Glyph.verified,
      ),
      SchemeStatus.missingProof => (
        l.documentNeeded,
        AppColors.textPrimary,
        AppColors.accentSoft,
        Glyph.description,
      ),
      SchemeStatus.notEligible => (
        l.notEligible,
        AppColors.textSecondary,
        AppColors.surfaceMuted,
        Glyph.block,
      ),
    };

class SchemesCard extends StatelessWidget {
  const SchemesCard({super.key, required this.results});

  final List<SchemeOutcome> results;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    return _Appear(
      child: Container(
        margin: const EdgeInsets.only(bottom: AppSpace.sm),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(AppRadius.lg),
          border: Border.all(color: AppColors.border),
        ),
        clipBehavior: Clip.antiAlias,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            for (final (i, result) in results.indexed) ...[
              if (i > 0) const Divider(height: 1, thickness: 1, color: AppColors.border),
              _SchemeRow(result: result, hindi: hindi),
            ],
            if (results.any((r) => r.chooseOneOf.isNotEmpty))
              Padding(
                padding: const EdgeInsets.fromLTRB(AppSpace.md, 0, AppSpace.md, AppSpace.xs),
                child: Text(l.onlyOnePension, style: AppText.caption),
              ),
            const Divider(height: 1, thickness: 1, color: AppColors.border),
            InkWell(
              onTap: () => context.push('/schemes'),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: AppSpace.md, vertical: AppSpace.sm),
                child: Row(
                  children: [
                    Expanded(child: Text(l.seeSchemes, style: AppText.bodyStrong)),
                    const AppIcon(Glyph.chevronRight),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _SchemeRow extends StatelessWidget {
  const _SchemeRow({required this.result, required this.hindi});

  final SchemeOutcome result;
  final bool hindi;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final (label, color, bg, icon) = schemeLook(result.status, l);
    final note = switch (result.status) {
      SchemeStatus.eligible => hindi ? result.benefitHi : result.benefitEn,
      SchemeStatus.missingProof => (hindi ? result.documentsHi : result.documentsEn).join(', '),
      SchemeStatus.notEligible => (hindi ? result.reasonsHi : result.reasonsEn).firstOrNull ?? '',
    };
    return Padding(
      padding: const EdgeInsets.fromLTRB(AppSpace.md, AppSpace.sm, AppSpace.md, AppSpace.sm),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(padding: const EdgeInsets.only(top: 2), child: AppIcon(icon, size: 20)),
          const SizedBox(width: AppSpace.sm),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(hindi ? result.nameHi : result.nameEn, style: AppText.bodyStrong),
                if (note.isNotEmpty)
                  Text(note, style: AppText.caption, maxLines: 2, overflow: TextOverflow.ellipsis),
              ],
            ),
          ),
          const SizedBox(width: AppSpace.xs),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: AppSpace.xs, vertical: 2),
            decoration: BoxDecoration(
              color: bg,
              borderRadius: BorderRadius.circular(AppRadius.pill),
            ),
            child: Text(label, style: AppText.caption.copyWith(color: color)),
          ),
        ],
      ),
    );
  }
}

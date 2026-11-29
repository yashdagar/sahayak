import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_lottie.dart';
import '../../../core/design/components/done_row.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../applications/presentation/application_parts.dart';
import '../../voice/application/voice_controller.dart';
import '../../voice/presentation/voice_panel.dart';
import '../../voice/presentation/voice_wave.dart';
import '../application/conversation_controller.dart';
import '../data/conversation_models.dart';
import '../../../l10n/app_localizations.dart';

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

  void _send(String text) =>
      unawaited(ref.read(conversationControllerProvider.notifier).send(text));

  void _sendTyped() {
    final text = _typed.text;
    if (text.trim().isEmpty) return;
    _typed.clear();
    _send(text);
  }

  @override
  Widget build(BuildContext context) {
    final chat = ref.watch(conversationControllerProvider);
    final voice = ref.watch(voiceControllerProvider);
    ref.listen(conversationControllerProvider, (previous, next) {
      if (previous?.lines.length == next.lines.length) return;
      _toTop();
      if (typeSuggested(next.lines) && !typeSuggested(previous?.lines ?? const [])) {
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
              if (chat.results.isNotEmpty) ...[
                for (final result in chat.results) SchemeCard(result: result),
                AppButton.secondary(
                  label: l.seeSchemes,
                  icon: Icons.list_alt_rounded,
                  onPressed: () => context.push('/schemes'),
                ),
                const SizedBox(height: AppSpace.sm),
              ],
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
              if (listening)
                HeardLine(text: voice.partial, live: true, level: voice.level)
              else if (said != null && !thinking)
                HeardLine(text: said.text),
              if (thinking) const _Thinking(),
              if (current != null && !busy && !listening)
                QuickAnswers(line: current, onAnswer: _send),
              if (current != null && current.options.isNotEmpty && !busy && !listening)
                ChoiceList(
                  options: current.options,
                  language: language,
                  onChoose: (o) =>
                      unawaited(ref.read(conversationControllerProvider.notifier).choose(o)),
                ),
              if (chat.profile.isNotEmpty || chat.unknown.isNotEmpty)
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
                    icon: const Icon(Icons.refresh_rounded, color: AppColors.textPrimary),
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
  return asked >= 3;
}

const yesNoFields = {
  'marital_status',
  'other_pension',
  'owns_cultivable_land',
  'income_tax_payer',
  'government_employee',
};

List<String> quickAnswersFor(ChatLine line, AppLocalizations l) {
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
      child: Container(
        padding: const EdgeInsets.all(AppSpace.lg),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(AppRadius.xl),
          border: Border.all(color: speaking ? AppColors.ink : AppColors.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Semantics(
                    liveRegion: true,
                    child: Text(line.inLanguage(language), style: AppText.heading),
                  ),
                ),
                IconButton(
                  tooltip: l.replay,
                  onPressed: onReplay,
                  icon: const Icon(Icons.volume_up_rounded, color: AppColors.textPrimary),
                ),
              ],
            ),
            AnimatedSize(
              duration: AppMotion.base,
              child: speaking
                  ? Padding(
                      padding: const EdgeInsets.only(top: AppSpace.sm),
                      child: VoiceWave(
                        key: ValueKey('speaking-${line.seq}'),
                        level: level,
                        height: 36,
                      ),
                    )
                  : const SizedBox(width: double.infinity),
            ),
          ],
        ),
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
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: AppSpace.md, vertical: AppSpace.sm),
        decoration: BoxDecoration(
          color: AppColors.surfaceMuted,
          borderRadius: BorderRadius.circular(AppRadius.lg),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(live ? l.listeningNow : l.youSaid, style: AppText.caption),
            const SizedBox(height: AppSpace.xxs),
            if (live && text.isEmpty)
              VoiceWave(key: const ValueKey('voice-wave'), level: level, height: 36)
            else
              Text(
                text,
                style: AppText.bodyStrong.copyWith(
                  color: live ? AppColors.textSecondary : AppColors.textPrimary,
                  fontStyle: live ? FontStyle.italic : FontStyle.normal,
                ),
              ),
          ],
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
          padding: const EdgeInsets.symmetric(horizontal: AppSpace.sm, vertical: AppSpace.xxs),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(AppRadius.lg),
            border: Border.all(color: AppColors.border),
          ),
          child: const AppLottie(AppAnimation.thinkingDots, size: 56),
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

class _TypeInstead extends StatelessWidget {
  const _TypeInstead({
    required this.controller,
    required this.focus,
    required this.onSend,
    required this.enabled,
    required this.suggested,
  });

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
    maxLines: 3,
    maxLength: 1000,
    textInputAction: TextInputAction.send,
    onSubmitted: (_) => onSend(),
    style: AppText.body,
    decoration: InputDecoration(
      counterText: '',
      hintText: suggested
          ? AppLocalizations.of(context).typeSuggested
          : AppLocalizations.of(context).typeHint,
      isDense: true,
      prefixIcon: const Icon(Icons.keyboard_rounded, color: AppColors.textSecondary),
      enabledBorder: suggested
          ? OutlineInputBorder(
              borderRadius: BorderRadius.circular(AppRadius.md),
              borderSide: const BorderSide(color: AppColors.ink, width: 2),
            )
          : null,
      suffixIcon: IconButton(
        tooltip: AppLocalizations.of(context).send,
        onPressed: enabled ? onSend : null,
        icon: const Icon(Icons.send_rounded, color: AppColors.textPrimary),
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
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (final field in fields)
            DoneRow(
              label: factLabel(field, l),
              value: profile.containsKey(field) ? factValue(field, profile[field], l) : l.notKnown,
              changeLabel: l.signupChange,
              icon: profile.containsKey(field)
                  ? Icons.check_circle_rounded
                  : Icons.description_outlined,
              iconColor: profile.containsKey(field) ? AppColors.success : AppColors.textSecondary,
              onChange: onChange == null ? null : () => onChange!(field),
            ),
        ],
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
                            ? const Icon(Icons.add_rounded, size: 18, color: AppColors.textPrimary)
                            : Text(
                                '${option.n}',
                                style: AppText.label.copyWith(color: AppColors.onInk),
                              ),
                      ),
                      const SizedBox(width: AppSpace.sm),
                      Expanded(child: Text(option.inLanguage(language), style: AppText.bodyStrong)),
                      const Icon(Icons.chevron_right_rounded, color: AppColors.textSecondary),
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
    final filled = form.fields.where((f) => f.value != null).toList();
    return _Appear(
      child: Container(
        margin: const EdgeInsets.only(bottom: AppSpace.sm),
        padding: const EdgeInsets.all(AppSpace.md),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(AppRadius.lg),
          border: Border.all(color: AppColors.success),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Icon(Icons.assignment_turned_in_rounded, color: AppColors.success),
                const SizedBox(width: AppSpace.xs),
                Expanded(child: Text(hindi ? form.titleHi : form.titleEn, style: AppText.heading)),
              ],
            ),
            const SizedBox(height: AppSpace.sm),
            for (final field in filled)
              DoneRow(
                label: hindi ? field.labelHi : field.labelEn,
                value: formValue(field.id, field.value ?? '', l, context),
                changeLabel: l.signupChange,
              ),
            if (form.left > 0 && !form.submitted)
              Text(l.formDetailsLeft(form.left), style: AppText.caption),
            const SizedBox(height: AppSpace.sm),
            AppButton.secondary(
              label: form.submitted ? l.seeReceipt : l.openForm,
              icon: form.submitted ? Icons.receipt_long_rounded : Icons.edit_note_rounded,
              onPressed: () => context.push(form.submitted ? '/receipt' : '/application'),
            ),
          ],
        ),
      ),
    );
  }
}

class SchemeCard extends StatelessWidget {
  const SchemeCard({super.key, required this.result});

  final SchemeOutcome result;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final (label, color, bg, icon) = switch (result.status) {
      SchemeStatus.eligible => (
        l.qualify,
        AppColors.success,
        AppColors.successSoft,
        Icons.verified_rounded,
      ),
      SchemeStatus.missingProof => (
        l.documentNeeded,
        AppColors.textPrimary,
        AppColors.accentSoft,
        Icons.description_outlined,
      ),
      SchemeStatus.notEligible => (
        l.notEligible,
        AppColors.textSecondary,
        AppColors.surfaceMuted,
        Icons.block_rounded,
      ),
    };
    final notes = switch (result.status) {
      SchemeStatus.eligible => [hindi ? result.benefitHi : result.benefitEn],
      SchemeStatus.missingProof => hindi ? result.documentsHi : result.documentsEn,
      SchemeStatus.notEligible => [
        if (hindi && result.reasonsHi.isNotEmpty) result.reasonsHi.first,
        if (!hindi && result.reasonsEn.isNotEmpty) result.reasonsEn.first,
      ],
    };
    return _Appear(
      child: Container(
        margin: const EdgeInsets.only(bottom: AppSpace.sm),
        padding: const EdgeInsets.all(AppSpace.md),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(AppRadius.lg),
          border: Border.all(
            color: result.status == SchemeStatus.eligible ? AppColors.success : AppColors.border,
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: color, size: 22),
                const SizedBox(width: AppSpace.xs),
                Expanded(
                  child: Text(hindi ? result.nameHi : result.nameEn, style: AppText.heading),
                ),
              ],
            ),
            const SizedBox(height: AppSpace.sm),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: AppSpace.sm, vertical: AppSpace.xxs),
              decoration: BoxDecoration(
                color: bg,
                borderRadius: BorderRadius.circular(AppRadius.pill),
              ),
              child: Text(label, style: AppText.label.copyWith(color: color)),
            ),
            for (final note in notes.where((n) => n.isNotEmpty)) ...[
              const SizedBox(height: AppSpace.xs),
              Text(note, style: AppText.body),
            ],
            if (result.chooseOneOf.isNotEmpty) ...[
              const SizedBox(height: AppSpace.xs),
              Text(l.onlyOnePension, style: AppText.caption),
            ],
          ],
        ),
      ),
    );
  }
}

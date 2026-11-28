import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_lottie.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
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

  @override
  void dispose() {
    _scroll.dispose();
    _typed.dispose();
    super.dispose();
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scroll.hasClients) return;
      unawaited(
        _scroll.animateTo(
          _scroll.position.maxScrollExtent,
          duration: AppMotion.slow,
          curve: AppMotion.curve,
        ),
      );
    });
  }

  void _sendTyped() {
    final text = _typed.text;
    if (text.trim().isEmpty) return;
    _typed.clear();
    unawaited(ref.read(conversationControllerProvider.notifier).send(text));
  }

  @override
  Widget build(BuildContext context) {
    final chat = ref.watch(conversationControllerProvider);
    final voice = ref.watch(voiceControllerProvider);
    ref.listen(conversationControllerProvider, (previous, next) {
      if (previous?.lines.length != next.lines.length ||
          previous?.results.length != next.results.length) {
        _scrollToEnd();
      }
    });
    ref.listen(voiceControllerProvider, (previous, next) {
      if (previous?.partial != next.partial) _scrollToEnd();
    });

    final l = AppLocalizations.of(context);
    final language = Localizations.localeOf(context).languageCode;
    final listening = voice.phase == VoicePhase.listening;
    final thinking = chat.status == ChatStatus.sending || voice.phase == VoicePhase.processing;

    return Column(
      children: [
        Expanded(
          child: ListView(
            controller: _scroll,
            padding: const EdgeInsets.fromLTRB(AppSpace.page, AppSpace.md, AppSpace.page, 0),
            children: [
              if (chat.lines.length <= 1) const _Welcome(),
              if (chat.status == ChatStatus.starting) const _ThinkingBubble(),
              if (chat.status == ChatStatus.failed && chat.lines.isEmpty)
                _Notice(
                  text: chat.problem?.message(l) ?? l.conversationStartFailed,
                  action: l.tryAgain,
                  onAction: () =>
                      unawaited(ref.read(conversationControllerProvider.notifier).begin()),
                ),
              for (final line in chat.lines)
                line.who == Who.agent
                    ? _AgentBubble(
                        line: line,
                        language: language,
                        speaking: chat.speakingSeq != null && chat.speakingSeq == line.seq,
                        level: chat.speakingLevel,
                      )
                    : _UserBubble(line: line),
              if (listening && voice.partial.isNotEmpty)
                _UserBubble(
                  line: ChatLine(who: Who.user, text: voice.partial),
                  live: true,
                ),
              if (listening && voice.partial.isEmpty) _ListeningBubble(level: voice.level),
              if (thinking) const _ThinkingBubble(),
              if (chat.profile.isNotEmpty || chat.pending.isNotEmpty || chat.unknown.isNotEmpty)
                FactsCard(profile: chat.profile, pending: chat.pending, unknown: chat.unknown),
              if (chat.results.isNotEmpty) ...[
                const SizedBox(height: AppSpace.md),
                for (final result in chat.results) SchemeCard(result: result),
              ],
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
              if (chat.lines.isNotEmpty && (chat.problem != null || chat.speechMissing))
                Padding(
                  padding: const EdgeInsets.only(top: AppSpace.sm),
                  child: Text(
                    chat.problem?.message(l) ?? l.speechMissing,
                    style: AppText.caption,
                    textAlign: TextAlign.center,
                  ),
                ),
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
                const VoicePanel(compact: true),
                const SizedBox(height: AppSpace.xs),
                _TypeInstead(controller: _typed, onSend: _sendTyped, enabled: !chat.finished),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _Welcome extends StatelessWidget {
  const _Welcome();

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: AppSpace.md),
    child: ClipRRect(
      borderRadius: BorderRadius.circular(AppRadius.xl),
      child: AspectRatio(
        aspectRatio: 16 / 9,
        child: ColoredBox(
          color: AppColors.surfaceMuted,
          child: Image.asset(
            AppIllustrations.home,
            fit: BoxFit.cover,
            excludeFromSemantics: true,
            errorBuilder: (_, _, _) => const SizedBox.shrink(),
          ),
        ),
      ),
    ),
  );
}

class _AgentBubble extends StatelessWidget {
  const _AgentBubble({
    required this.line,
    required this.language,
    required this.speaking,
    required this.level,
  });

  final ChatLine line;
  final String language;
  final bool speaking;
  final double level;

  @override
  Widget build(BuildContext context) => _Appear(
    child: Align(
      alignment: Alignment.centerLeft,
      child: Padding(
        padding: const EdgeInsets.only(bottom: AppSpace.sm, right: AppSpace.xl),
        child: AnimatedContainer(
          duration: AppMotion.base,
          padding: const EdgeInsets.all(AppSpace.md),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: const BorderRadius.only(
              topLeft: Radius.circular(AppRadius.sm),
              topRight: Radius.circular(AppRadius.lg),
              bottomLeft: Radius.circular(AppRadius.lg),
              bottomRight: Radius.circular(AppRadius.lg),
            ),
            border: Border.all(color: speaking ? AppColors.ink : AppColors.border),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(line.inLanguage(language), style: AppText.body),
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
      ),
    ),
  );
}

class _UserBubble extends StatelessWidget {
  const _UserBubble({required this.line, this.live = false});

  final ChatLine line;
  final bool live;

  @override
  Widget build(BuildContext context) => _Appear(
    child: Align(
      alignment: Alignment.centerRight,
      child: Padding(
        padding: const EdgeInsets.only(bottom: AppSpace.sm, left: AppSpace.xl),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            Container(
              padding: const EdgeInsets.symmetric(horizontal: AppSpace.md, vertical: AppSpace.sm),
              decoration: const BoxDecoration(
                color: AppColors.surfaceMuted,
                borderRadius: BorderRadius.only(
                  topLeft: Radius.circular(AppRadius.lg),
                  topRight: Radius.circular(AppRadius.sm),
                  bottomLeft: Radius.circular(AppRadius.lg),
                  bottomRight: Radius.circular(AppRadius.lg),
                ),
              ),
              child: Text(
                line.text,
                style: AppText.body.copyWith(
                  color: live ? AppColors.textSecondary : AppColors.textPrimary,
                  fontStyle: live ? FontStyle.italic : FontStyle.normal,
                ),
              ),
            ),
          ],
        ),
      ),
    ),
  );
}

class _ListeningBubble extends StatelessWidget {
  const _ListeningBubble({required this.level});

  final double level;

  @override
  Widget build(BuildContext context) => Align(
    alignment: Alignment.centerRight,
    child: Padding(
      padding: const EdgeInsets.only(bottom: AppSpace.sm, left: AppSpace.xxl),
      child: Container(
        width: 200,
        padding: const EdgeInsets.symmetric(horizontal: AppSpace.md, vertical: AppSpace.sm),
        decoration: BoxDecoration(
          color: AppColors.surfaceMuted,
          borderRadius: BorderRadius.circular(AppRadius.lg),
        ),
        child: VoiceWave(key: const ValueKey('voice-wave'), level: level, height: 44),
      ),
    ),
  );
}

class _ThinkingBubble extends StatelessWidget {
  const _ThinkingBubble();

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
  const _TypeInstead({required this.controller, required this.onSend, required this.enabled});

  final TextEditingController controller;
  final VoidCallback onSend;
  final bool enabled;

  @override
  Widget build(BuildContext context) => TextField(
    controller: controller,
    enabled: enabled,
    minLines: 1,
    maxLines: 3,
    maxLength: 1000,
    textInputAction: TextInputAction.send,
    onSubmitted: (_) => onSend(),
    style: AppText.body,
    decoration: InputDecoration(
      counterText: '',
      hintText: AppLocalizations.of(context).typeHint,
      isDense: true,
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
  'area' => l.factArea,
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
  ('area', 'rural') => l.valueVillage,
  ('area', _) => l.valueTown,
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

class FactsCard extends StatelessWidget {
  const FactsCard({super.key, required this.profile, required this.pending, required this.unknown});

  final Map<String, dynamic> profile;
  final Map<String, dynamic> pending;
  final List<String> unknown;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final fields = factFields.where(
      (f) => profile.containsKey(f) || pending.containsKey(f) || unknown.contains(f),
    );
    return Container(
      margin: const EdgeInsets.only(top: AppSpace.xs),
      padding: const EdgeInsets.all(AppSpace.md),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(AppRadius.lg),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(l.understoodTitle, style: AppText.label),
          const SizedBox(height: AppSpace.sm),
          Wrap(
            spacing: AppSpace.xs,
            runSpacing: AppSpace.xs,
            children: [
              for (final field in fields)
                _FactChip(
                  label: factLabel(field, l),
                  value: unknown.contains(field) && !pending.containsKey(field)
                      ? l.notKnown
                      : factValue(field, pending[field] ?? profile[field], l),
                  state: pending.containsKey(field)
                      ? _FactState.checking
                      : unknown.contains(field)
                      ? _FactState.unknown
                      : _FactState.confirmed,
                ),
            ],
          ),
        ],
      ),
    );
  }
}

enum _FactState { confirmed, checking, unknown }

class _FactChip extends StatelessWidget {
  const _FactChip({required this.label, required this.value, required this.state});

  final String label;
  final String value;
  final _FactState state;

  @override
  Widget build(BuildContext context) {
    final (icon, color, bg) = switch (state) {
      _FactState.confirmed => (
        Icons.check_circle_rounded,
        AppColors.success,
        AppColors.successSoft,
      ),
      _FactState.checking => (
        Icons.help_outline_rounded,
        AppColors.textPrimary,
        AppColors.accentSoft,
      ),
      _FactState.unknown => (
        Icons.description_outlined,
        AppColors.textSecondary,
        AppColors.surfaceMuted,
      ),
    };
    return AnimatedContainer(
      duration: AppMotion.base,
      padding: const EdgeInsets.symmetric(horizontal: AppSpace.sm, vertical: AppSpace.xs),
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(AppRadius.md)),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 18, color: color),
          const SizedBox(width: AppSpace.xs),
          Flexible(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: AppText.caption),
                Text(value, style: AppText.label),
              ],
            ),
          ),
        ],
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
            if (result.sourceUrl.isNotEmpty) ...[
              const SizedBox(height: AppSpace.xs),
              Text(l.rulesSource(result.sourceUrl), style: AppText.caption),
            ],
          ],
        ),
      ),
    );
  }
}

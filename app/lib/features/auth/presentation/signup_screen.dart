import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/auth_scaffold.dart';
import '../../../core/design/components/done_row.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/components/password_strength.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../conversation/presentation/conversation_view.dart';
import '../../voice/application/voice_controller.dart';
import '../../voice/presentation/voice_panel.dart';
import '../application/signup_flow.dart';
import '../data/validation.dart';
import 'voice_question.dart';
import '../../../l10n/app_localizations.dart';
import '../../../core/design/components/app_icon.dart';

class SignupScreen extends ConsumerStatefulWidget {
  const SignupScreen({super.key});

  @override
  ConsumerState<SignupScreen> createState() => _SignupScreenState();
}

class _SignupScreenState extends ConsumerState<SignupScreen> {
  final _form = GlobalKey<FormState>();
  final _input = TextEditingController();

  @override
  void initState() {
    super.initState();
    _input.addListener(() => setState(() {}));
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) ref.read(signupFlowProvider.notifier).start();
    });
  }

  @override
  void dispose() {
    _input.dispose();
    super.dispose();
  }

  void _next() {
    if (!(_form.currentState?.validate() ?? false)) return;
    ref.read(signupFlowProvider.notifier).typed(_input.text);
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final flow = ref.watch(signupFlowProvider);
    final control = ref.read(signupFlowProvider.notifier)..attach(l);
    final voice = ref.watch(voiceControllerProvider);
    final listening = voice.phase == VoicePhase.listening;
    ref.listen(signupFlowProvider.select((s) => (s.step, s.confirming)), (_, next) {
      _input.clear();
      if (next.$1 == SignupStep.create) TextInput.finishAutofillContext();
    });
    final step = flow.step;
    final typing = !flow.confirming && step != SignupStep.create;

    return AuthScaffold(
      showBack: true,
      title: l.signupTitle,
      footer: Wrap(
        alignment: WrapAlignment.center,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          Text(l.haveAnAccount, style: AppText.body.copyWith(color: AppColors.textSecondary)),
          AppButton.ghost(label: l.logIn, onPressed: () => context.pushReplacement('/login')),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _Progress(step: step),
          const SizedBox(height: AppSpace.md),
          for (final done in SignupStep.values.take(step.index))
            if (flow.valueOf(done) != null)
              DoneRow(
                changeLabel: l.signupChange,
                label: _label(done, l),
                value: done == SignupStep.password
                    ? (flow.passwordMade ? l.signupPasswordSaved : l.signupPasswordTyped)
                    : flow.valueOf(done)!,
                onChange: flow.busy ? null : () => control.edit(done),
              ),
          VoiceQuestion(
            key: ValueKey(('signup-question', step, flow.confirming)),
            text: control.question(l),
            speaking: flow.speaking,
            level: flow.speakingLevel,
            onReplay: () => unawaited(control.replay()),
          ),
          if (listening)
            HeardLine(text: voice.partial, live: true, level: voice.level)
          else if (flow.heard != null)
            HeardLine(text: flow.heard!),
          if (!flow.handsFree && !listening) ...[
            const SizedBox(height: AppSpace.sm),
            Text(l.signupTapToTalk, style: AppText.caption, textAlign: TextAlign.center),
          ],
          if (flow.error != null) ...[
            const SizedBox(height: AppSpace.md),
            InlineMessage(message: flow.error!.message(l)),
          ],
          const SizedBox(height: AppSpace.md),
          if (flow.confirming)
            YesNoButtons(
              yes: l.valueYes,
              no: l.valueNo,
              onYes: () => unawaited(control.yes()),
              onNo: () => unawaited(control.no()),
            ),
          if (step == SignupStep.create)
            AppButton(
              label: l.createAccount,
              loading: flow.busy,
              onPressed: () => unawaited(control.create()),
            ),
          if (step == SignupStep.password && !flow.confirming)
            AppButton(
              label: l.signupMakePassword,
              icon: Glyph.sparkles,
              onPressed: () => unawaited(control.makePassword()),
            ),
          if (typing) ...[
            const SizedBox(height: AppSpace.md),
            AutofillGroup(
              child: Form(
                key: _form,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    AppTextField(
                      key: ValueKey(('signup-field', step)),
                      label: _label(step, l),
                      controller: _input,
                      hint: switch (step) {
                        SignupStep.name => l.nameHint,
                        SignupStep.email => l.emailHint,
                        _ => null,
                      },
                      obscure: step == SignupStep.password,
                      keyboardType: step == SignupStep.email ? TextInputType.emailAddress : null,
                      textInputAction: TextInputAction.next,
                      autofillHints: switch (step) {
                        SignupStep.name => const [AutofillHints.name],
                        SignupStep.email => const [AutofillHints.username],
                        _ => const [AutofillHints.newPassword],
                      },
                      validator: (v) => switch (step) {
                        SignupStep.name => validateName(v, l),
                        SignupStep.email => validateEmail(v, l),
                        _ => validateNewPassword(v, flow.email, l),
                      },
                      errorText: flow.error?.fieldMessage(_field(step), l),
                      onSubmitted: (_) => _next(),
                    ),
                    if (step == SignupStep.password) ...[
                      const SizedBox(height: AppSpace.sm),
                      PasswordStrength(password: _input.text, email: flow.email),
                    ],
                    const SizedBox(height: AppSpace.sm),
                    AppButton.secondary(
                      label: l.signupNext,
                      icon: Glyph.arrowForward,
                      onPressed: _next,
                    ),
                  ],
                ),
              ),
            ),
          ],
          const SizedBox(height: AppSpace.lg),
          VoicePanel(compact: true, paused: !flow.handsFree),
          const SizedBox(height: AppSpace.md),
          Text(l.signupConsent, textAlign: TextAlign.center, style: AppText.caption),
        ],
      ),
    );
  }
}

String _label(SignupStep step, AppLocalizations l) => switch (step) {
  SignupStep.name => l.nameLabel,
  SignupStep.email => l.emailLabel,
  _ => l.passwordLabel,
};

String _field(SignupStep step) => switch (step) {
  SignupStep.name => 'name',
  SignupStep.email => 'email',
  _ => 'password',
};

class _Progress extends StatelessWidget {
  const _Progress({required this.step});

  final SignupStep step;

  @override
  Widget build(BuildContext context) {
    final total = SignupStep.values.length;
    final n = step.index + 1;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(AppLocalizations.of(context).signupStep(n, total), style: AppText.caption),
        const SizedBox(height: AppSpace.xs),
        ClipRRect(
          borderRadius: BorderRadius.circular(AppRadius.pill),
          child: TweenAnimationBuilder<double>(
            tween: Tween(end: n / total),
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
      ],
    );
  }
}

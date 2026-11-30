import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/config/features.dart';
import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/auth_scaffold.dart';
import '../../../core/design/components/done_row.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../../conversation/presentation/conversation_view.dart';
import '../../voice/application/voice_controller.dart';
import '../../voice/presentation/voice_panel.dart';
import '../application/auth_controller.dart';
import '../application/login_flow.dart';
import '../data/auth_models.dart';
import '../data/validation.dart';
import 'voice_question.dart';
import '../../../l10n/app_localizations.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _form = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  ApiException? _error;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(ref.read(loginFlowProvider.notifier).start());
    });
  }

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    setState(() => _error = null);
    if (!(_form.currentState?.validate() ?? false)) return;
    setState(() => _busy = true);
    try {
      await ref
          .read(authControllerProvider.notifier)
          .login(email: _email.text, password: _password.text);
      TextInput.finishAutofillContext();
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final flow = ref.watch(loginFlowProvider);
    final control = ref.read(loginFlowProvider.notifier)..attach(l);
    final voice = ref.watch(voiceControllerProvider);
    final listening = voice.phase == VoicePhase.listening;
    final secret = flow.step == LoginStep.password;
    ref.listen(loginFlowProvider.select((s) => (s.step, s.email)), (_, next) {
      if (next.$1 == LoginStep.password) _email.text = next.$2;
    });
    return AuthScaffold(
      showBack: true,
      illustration: AppIllustrations.login,
      title: l.loginTitle,
      subtitle: l.loginSubtitle,
      footer: Wrap(
        alignment: WrapAlignment.center,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          Text(l.newToSahayak, style: AppText.body.copyWith(color: AppColors.textSecondary)),
          AppButton.ghost(
            label: l.createAnAccount,
            onPressed: () => context.pushReplacement('/signup'),
          ),
        ],
      ),
      child: AutofillGroup(
        child: Form(
          key: _form,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (secret)
                DoneRow(
                  changeLabel: l.signupChange,
                  label: l.emailLabel,
                  value: flow.email,
                  onChange: flow.busy ? null : control.changeEmail,
                ),
              VoiceQuestion(
                key: ValueKey(('login-question', flow.step, flow.confirming)),
                text: control.question(l),
                speaking: flow.speaking,
                level: flow.speakingLevel,
                onReplay: () => unawaited(control.replay()),
              ),
              if (listening)
                HeardLine(
                  text: secret ? '•' * voice.partial.length : voice.partial,
                  live: true,
                  level: voice.level,
                )
              else if (flow.heard != null)
                HeardLine(text: flow.heard!),
              if (flow.confirming) ...[
                const SizedBox(height: AppSpace.md),
                YesNoButtons(
                  yes: l.valueYes,
                  no: l.valueNo,
                  onYes: () => unawaited(control.yes()),
                  onNo: () => unawaited(control.no()),
                ),
              ],
              const SizedBox(height: AppSpace.md),
              VoicePanel(compact: true, paused: !flow.handsFree),
              const SizedBox(height: AppSpace.lg),
              if (_error != null) ...[
                InlineMessage(message: _error!.message(l)),
                const SizedBox(height: AppSpace.md),
              ],
              AppTextField(
                label: l.emailLabel,
                controller: _email,
                hint: l.emailHint,
                keyboardType: TextInputType.emailAddress,
                textInputAction: TextInputAction.next,
                autofillHints: const [AutofillHints.username],
                validator: (v) => validateEmail(v, l),
                errorText: _error?.fieldMessage('email', l),
              ),
              const SizedBox(height: AppSpace.md),
              AppTextField(
                label: l.passwordLabel,
                controller: _password,
                obscure: true,
                textInputAction: TextInputAction.done,
                autofillHints: const [AutofillHints.password],
                validator: (v) => validateLoginPassword(v, l),
                onSubmitted: (_) => _submit(),
              ),
              if (ref.watch(serverFeaturesProvider).value?.passwordReset ?? false)
                Align(
                  alignment: Alignment.centerRight,
                  child: AppButton.ghost(
                    label: l.forgotPassword,
                    onPressed: () => context.push('/forgot-password'),
                  ),
                ),
              const SizedBox(height: AppSpace.sm),
              AppButton(label: l.logIn, loading: _busy, onPressed: _submit),
            ],
          ),
        ),
      ),
    );
  }
}

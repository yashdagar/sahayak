import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/auth_scaffold.dart';
import '../../../core/design/tokens.dart';
import '../../voice/presentation/voice_panel.dart';
import '../application/forgot_flow.dart';
import '../data/validation.dart';
import 'voice_question.dart';
import '../../../l10n/app_localizations.dart';

class ForgotPasswordScreen extends ConsumerStatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  ConsumerState<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends ConsumerState<ForgotPasswordScreen> {
  final _form = GlobalKey<FormState>();
  final _email = TextEditingController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) ref.read(forgotFlowProvider.notifier).start();
    });
  }

  @override
  void dispose() {
    _email.dispose();
    super.dispose();
  }

  void _submit() {
    if (!(_form.currentState?.validate() ?? false)) return;
    unawaited(ref.read(forgotFlowProvider.notifier).typed(_email.text));
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final flow = ref.watch(forgotFlowProvider);
    final control = ref.read(forgotFlowProvider.notifier)..attach(l);
    return AuthScaffold(
      showBack: true,
      illustration: AppIllustrations.forgot,
      title: l.forgotTitle,
      subtitle: l.forgotSubtitle,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          VoiceQuestion(
            key: ValueKey(('forgot-question', flow.confirming, flow.sent)),
            text: control.question(l),
            speaking: flow.speaking,
            level: flow.speakingLevel,
            onReplay: () => unawaited(control.replay()),
          ),
          if (flow.confirming) ...[
            const SizedBox(height: AppSpace.md),
            YesNoButtons(
              yes: l.valueYes,
              no: l.valueNo,
              onYes: () => unawaited(control.yes()),
              onNo: () => unawaited(control.no()),
            ),
          ],
          if (!flow.sent) ...[
            const SizedBox(height: AppSpace.md),
            VoicePanel(compact: true, paused: !flow.handsFree),
            const SizedBox(height: AppSpace.lg),
            Form(
              key: _form,
              child: AppTextField(
                label: l.emailLabel,
                controller: _email,
                hint: l.emailHint,
                keyboardType: TextInputType.emailAddress,
                textInputAction: TextInputAction.done,
                autofillHints: const [AutofillHints.email],
                validator: (v) => validateEmail(v, l),
                onSubmitted: (_) => _submit(),
              ),
            ),
            const SizedBox(height: AppSpace.lg),
            AppButton(label: l.sendResetLink, loading: flow.busy, onPressed: _submit),
          ],
        ],
      ),
    );
  }
}

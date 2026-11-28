import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/auth_scaffold.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../application/auth_controller.dart';
import '../data/auth_models.dart';
import '../data/validation.dart';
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
                autofillHints: const [AutofillHints.email],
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

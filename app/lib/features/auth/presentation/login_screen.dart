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
    return AuthScaffold(
      showBack: true,
      illustration: AppIllustrations.login,
      title: 'Welcome back',
      hindi: 'फिर से स्वागत है',
      subtitle: 'Log in to continue your applications.',
      footer: Wrap(
        alignment: WrapAlignment.center,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          Text('New to Sahayak?', style: AppText.body.copyWith(color: AppColors.textSecondary)),
          AppButton.ghost(
            label: 'Create an account',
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
                InlineMessage(message: _error!.message),
                const SizedBox(height: AppSpace.md),
              ],
              AppTextField(
                label: 'Email',
                controller: _email,
                hint: 'name@example.com',
                keyboardType: TextInputType.emailAddress,
                textInputAction: TextInputAction.next,
                autofillHints: const [AutofillHints.email],
                validator: validateEmail,
                errorText: _error?.fieldErrors['email'],
              ),
              const SizedBox(height: AppSpace.md),
              AppTextField(
                label: 'Password',
                controller: _password,
                obscure: true,
                textInputAction: TextInputAction.done,
                autofillHints: const [AutofillHints.password],
                validator: validateLoginPassword,
                onSubmitted: (_) => _submit(),
              ),
              Align(
                alignment: Alignment.centerRight,
                child: AppButton.ghost(
                  label: 'Forgot password?',
                  onPressed: () => context.push('/forgot-password'),
                ),
              ),
              const SizedBox(height: AppSpace.sm),
              AppButton(label: 'Log in', loading: _busy, onPressed: _submit),
            ],
          ),
        ),
      ),
    );
  }
}

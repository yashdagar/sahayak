import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/auth_scaffold.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/components/password_strength.dart';
import '../../../core/design/theme.dart';
import '../../../core/design/tokens.dart';
import '../application/auth_controller.dart';
import '../data/auth_models.dart';
import '../data/validation.dart';

class SignupScreen extends ConsumerStatefulWidget {
  const SignupScreen({super.key});

  @override
  ConsumerState<SignupScreen> createState() => _SignupScreenState();
}

class _SignupScreenState extends ConsumerState<SignupScreen> {
  final _form = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  ApiException? _error;

  @override
  void initState() {
    super.initState();
    _password.addListener(() => setState(() {}));
    _email.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    _name.dispose();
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
          .signup(name: _name.text, email: _email.text, password: _password.text);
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
      illustration: AppIllustrations.signup,
      title: 'Create your account',
      hindi: 'अपना खाता बनाइए',
      subtitle: 'One account keeps your details ready for every scheme.',
      footer: Wrap(
        alignment: WrapAlignment.center,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          Text('Have an account?', style: AppText.body.copyWith(color: AppColors.textSecondary)),
          AppButton.ghost(label: 'Log in', onPressed: () => context.pushReplacement('/login')),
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
                label: 'Full name',
                controller: _name,
                hint: 'Kamla Devi',
                textInputAction: TextInputAction.next,
                autofillHints: const [AutofillHints.name],
                validator: validateName,
                errorText: _error?.fieldErrors['name'],
              ),
              const SizedBox(height: AppSpace.md),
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
                autofillHints: const [AutofillHints.newPassword],
                validator: (v) => validateNewPassword(v, _email.text),
                errorText: _error?.fieldErrors['password'],
                onSubmitted: (_) => _submit(),
              ),
              const SizedBox(height: AppSpace.sm),
              PasswordStrength(password: _password.text, email: _email.text),
              const SizedBox(height: AppSpace.lg),
              AppButton(label: 'Create account', loading: _busy, onPressed: _submit),
              const SizedBox(height: AppSpace.sm),
              Text(
                'By continuing you agree to let Sahayak store your details on this account '
                'to fill forms you approve.',
                textAlign: TextAlign.center,
                style: AppText.caption,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

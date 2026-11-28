import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/auth_scaffold.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/tokens.dart';
import '../data/validation.dart';

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _form = GlobalKey<FormState>();
  final _email = TextEditingController();
  bool _submitted = false;

  @override
  void dispose() {
    _email.dispose();
    super.dispose();
  }

  void _submit() {
    if (!(_form.currentState?.validate() ?? false)) return;
    setState(() => _submitted = true);
  }

  @override
  Widget build(BuildContext context) {
    return AuthScaffold(
      showBack: true,
      illustration: AppIllustrations.forgot,
      title: 'Reset your password',
      hindi: 'पासवर्ड भूल गए?',
      subtitle: 'Enter the email you signed up with.',
      child: Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (_submitted) ...[
              const InlineMessage(
                tone: InlineTone.info,
                message:
                    'Email delivery is not set up on this server yet, so no reset link '
                    'was sent. Ask the Sahayak team to reset your password.',
              ),
              const SizedBox(height: AppSpace.md),
            ],
            AppTextField(
              label: 'Email',
              controller: _email,
              hint: 'name@example.com',
              keyboardType: TextInputType.emailAddress,
              textInputAction: TextInputAction.done,
              autofillHints: const [AutofillHints.email],
              validator: validateEmail,
              onSubmitted: (_) => _submit(),
            ),
            const SizedBox(height: AppSpace.lg),
            AppButton(label: 'Send reset link', onPressed: _submit),
          ],
        ),
      ),
    );
  }
}

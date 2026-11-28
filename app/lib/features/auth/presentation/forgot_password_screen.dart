import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/auth_scaffold.dart';
import '../../../core/design/components/inline_message.dart';
import '../../../core/design/tokens.dart';
import '../data/validation.dart';
import '../../../l10n/app_localizations.dart';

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
    final l = AppLocalizations.of(context);
    return AuthScaffold(
      showBack: true,
      illustration: AppIllustrations.forgot,
      title: l.forgotTitle,
      subtitle: l.forgotSubtitle,
      child: Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (_submitted) ...[
              InlineMessage(tone: InlineTone.info, message: l.forgotNotSetUp),
              const SizedBox(height: AppSpace.md),
            ],
            AppTextField(
              label: l.emailLabel,
              controller: _email,
              hint: l.emailHint,
              keyboardType: TextInputType.emailAddress,
              textInputAction: TextInputAction.done,
              autofillHints: const [AutofillHints.email],
              validator: (v) => validateEmail(v, l),
              onSubmitted: (_) => _submit(),
            ),
            const SizedBox(height: AppSpace.lg),
            AppButton(label: l.sendResetLink, onPressed: _submit),
          ],
        ),
      ),
    );
  }
}

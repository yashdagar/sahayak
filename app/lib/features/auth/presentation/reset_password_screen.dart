import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/design/assets.dart';
import '../../../core/design/components/app_button.dart';
import '../../../core/design/components/app_text_field.dart';
import '../../../core/design/components/auth_scaffold.dart';
import '../../../core/design/tokens.dart';
import '../../../core/language/language.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../voice/application/voice_controller.dart';
import '../../voice/presentation/voice_panel.dart';
import '../application/auth_controller.dart';
import '../application/voice_signup.dart';
import '../data/auth_models.dart';
import '../data/password_keeper.dart';
import '../data/validation.dart';
import 'voice_question.dart';
import '../../../l10n/app_localizations.dart';
import '../../../core/design/components/app_icon.dart';

class ResetPasswordScreen extends ConsumerStatefulWidget {
  const ResetPasswordScreen({super.key, required this.token});

  final String token;

  @override
  ConsumerState<ResetPasswordScreen> createState() => _ResetPasswordScreenState();
}

class _ResetPasswordScreenState extends ConsumerState<ResetPasswordScreen> {
  final _form = GlobalKey<FormState>();
  final _password = TextEditingController();
  bool _busy = false;
  bool _speaking = false;
  String? _said;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && ref.read(handsFreeProvider)) unawaited(_speak(null));
    });
  }

  @override
  void dispose() {
    _password.dispose();
    super.dispose();
  }

  Future<void> _speak(String? before) async {
    final l = AppLocalizations.of(context);
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    final text = before == null ? l.resetAsk : '$before ${l.resetAsk}';
    setState(() {
      _said = before;
      _speaking = true;
    });
    try {
      await ref.read(speakerProvider).speak(text, language: language.speechLocale);
    } on Object {
      if (!mounted) return;
    }
    if (mounted) setState(() => _speaking = false);
  }

  Future<void> _reset(String password) async {
    if (_busy) return;
    final keeper = ref.read(passwordKeeperProvider);
    setState(() => _busy = true);
    try {
      await ref
          .read(authControllerProvider.notifier)
          .resetPassword(token: widget.token, password: password);
      final user = ref.read(authControllerProvider).value?.user;
      if (user != null) {
        unawaited(keeper.keep(email: user.email, password: password, name: user.name));
      }
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _busy = false);
      await _speak(e.message(AppLocalizations.of(context)));
    }
  }

  Future<void> _make() async {
    final l = AppLocalizations.of(context);
    final language = ref.read(languageControllerProvider) ?? AppLanguage.hi;
    final password = generatePassword();
    final spoken = passwordForSpeech(password, hindi: language == AppLanguage.hi);
    try {
      await ref
          .read(speakerProvider)
          .speak(l.signupPasswordMade(spoken), language: language.speechLocale);
    } on Object {
      if (!mounted) return;
    }
    if (mounted) await _reset(password);
  }

  void _typed() {
    if (!(_form.currentState?.validate() ?? false)) return;
    unawaited(_reset(_password.text));
  }

  void _onVoice(VoiceState? previous, VoiceState next) {
    if (next.phase != VoicePhase.processing || previous?.phase == VoicePhase.processing) return;
    if (yesOrNo(next.heard?.transcript ?? '') != true) return;
    ref.read(voiceControllerProvider.notifier).finishProcessing();
    unawaited(_make());
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    ref.listen(voiceControllerProvider, _onVoice);
    return AuthScaffold(
      showBack: true,
      illustration: AppIllustrations.forgot,
      title: l.resetTitle,
      subtitle: l.resetSubtitle,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          VoiceQuestion(
            text: _said == null ? l.resetAsk : '$_said ${l.resetAsk}',
            speaking: _speaking,
            level: 0,
            onReplay: () => unawaited(_speak(null)),
          ),
          const SizedBox(height: AppSpace.md),
          AppButton(
            label: l.signupMakePassword,
            icon: Glyph.sparkles,
            loading: _busy,
            onPressed: () => unawaited(_make()),
          ),
          const SizedBox(height: AppSpace.md),
          const VoicePanel(compact: true),
          const SizedBox(height: AppSpace.lg),
          AutofillGroup(
            child: Form(
              key: _form,
              child: AppTextField(
                label: l.passwordLabel,
                controller: _password,
                obscure: true,
                textInputAction: TextInputAction.done,
                autofillHints: const [AutofillHints.newPassword],
                validator: (v) => validateNewPassword(v, '', l),
                onSubmitted: (_) => _typed(),
              ),
            ),
          ),
          const SizedBox(height: AppSpace.md),
          AppButton.secondary(label: l.resetSave, loading: _busy, onPressed: _typed),
        ],
      ),
    );
  }
}

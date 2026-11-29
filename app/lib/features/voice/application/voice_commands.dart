import 'dart:async';
import 'dart:ui' show Tristate;

import 'package:flutter/rendering.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/language/language.dart';
import '../../../l10n/app_localizations.dart';
import '../../conversation/application/conversation_controller.dart';
import '../../auth/application/auth_controller.dart';
import '../../auth/data/auth_models.dart';

typedef ChooseAction = FutureOr<String?> Function(List<String> labels);

abstract interface class ScreenActions {
  Future<bool> tapWhere(ChooseAction choose);
}

class _Target {
  const _Target(this.owner, this.id, this.label);

  final SemanticsOwner owner;
  final int id;
  final String label;
}

class SemanticsScreenActions implements ScreenActions {
  @override
  Future<bool> tapWhere(ChooseAction choose) async {
    final handle = SemanticsBinding.instance.ensureSemantics();
    try {
      await SchedulerBinding.instance.endOfFrame;
      final labels = _unique(_targets());
      final label = await choose(labels);
      if (label == null) return false;
      final matches = _targets().where((t) => t.label == label).toList();
      if (matches.length != 1) return false;
      final target = matches.single;
      target.owner.performAction(target.id, SemanticsAction.tap);
      return true;
    } finally {
      handle.dispose();
    }
  }

  List<String> _unique(List<_Target> targets) {
    final counts = <String, int>{};
    for (final t in targets) {
      counts[t.label] = (counts[t.label] ?? 0) + 1;
    }
    return [
      for (final entry in counts.entries)
        if (entry.value == 1) entry.key,
    ];
  }

  List<_Target> _targets() {
    final found = <_Target>[];
    for (final view in RendererBinding.instance.renderViews) {
      final owner = view.owner?.semanticsOwner;
      final root = owner?.rootSemanticsNode;
      if (owner == null || root == null) continue;
      void visit(SemanticsNode node) {
        final data = node.getSemanticsData();
        final label = (data.label.isNotEmpty ? data.label : data.tooltip).split('\n').first.trim();
        final flags = data.flagsCollection;
        final usable =
            label.isNotEmpty &&
            data.hasAction(SemanticsAction.tap) &&
            !node.isInvisible &&
            !flags.isHidden &&
            !flags.isTextField &&
            flags.isEnabled != Tristate.isFalse;
        if (usable) found.add(_Target(owner, node.id, label));
        node.visitChildren((child) {
          visit(child);
          return true;
        });
      }

      visit(root);
    }
    return found;
  }
}

const _fillers = {
  'please',
  'kripya',
  'karo',
  'kariye',
  'kijiye',
  'karna',
  'karen',
  'karein',
  'dabao',
  'dabaiye',
  'press',
  'tap',
  'click',
  'open',
  'kholo',
  'kholiye',
  'jao',
  'jaiye',
  'par',
  'pe',
  'on',
  'the',
  'button',
  'wala',
  'wale',
  'mujhe',
  'hai',
  'chahiye',
  'ko',
  'go',
  'to',
  'कृपया',
  'करो',
  'करें',
  'करिए',
  'कीजिए',
  'करना',
  'दबाओ',
  'दबाइए',
  'खोलो',
  'खोलिए',
  'जाओ',
  'जाइए',
  'पर',
  'पे',
  'बटन',
  'वाला',
  'वाले',
  'मुझे',
  'है',
  'चाहिए',
  'को',
};

String _key(String text) => text
    .toLowerCase()
    .split(RegExp(r'[\s,.!?।]+'))
    .where((w) => w.isNotEmpty && !_fillers.contains(w))
    .join();

String? namedAction(String said, List<String> labels) {
  final heard = _key(said);
  if (heard.isEmpty) return null;
  String? best;
  for (final label in labels) {
    final name = _key(label);
    if (name.isEmpty) continue;
    final exact = heard == name;
    final within = name.length >= 6 && heard.contains(name) && heard.length - name.length <= 6;
    if ((exact || within) && name.length > (best == null ? 0 : _key(best).length)) best = label;
  }
  return best;
}

final screenActionsProvider = Provider<ScreenActions>((_) => SemanticsScreenActions());

final voiceCommandsProvider = Provider<VoiceCommands>(VoiceCommands.new);

class VoiceCommands {
  VoiceCommands(this._ref);

  final Ref _ref;

  Future<bool> tapNamed(String said) =>
      _ref.read(screenActionsProvider).tapWhere((labels) => namedAction(said, labels));

  Future<void> sayNotFound() => _say((l) => l.voiceNoAction);

  Future<void> sayNotHeard() => _say((l) => l.voiceNotHeard);

  Future<void> sayMicClosed() => _say((l) => l.voiceMicClosed);

  Future<void> _say(String Function(AppLocalizations l) pick) async {
    final language = _ref.read(languageControllerProvider) ?? AppLanguage.hi;
    final l = lookupAppLocalizations(language.locale);
    try {
      await _ref.read(speakerProvider).speak(pick(l), language: language.speechLocale);
    } on Object {
      return;
    }
  }

  Future<bool> tapMeant(String said, {String question = ''}) =>
      _ref.read(screenActionsProvider).tapWhere((labels) async {
        if (labels.isEmpty) return null;
        final language = _ref.read(languageControllerProvider) ?? AppLanguage.hi;
        try {
          final reading = await _ref
              .read(authApiProvider)
              .understand(
                ask: 'action',
                question: question.isEmpty ? 'What would you like to do?' : question,
                heard: said,
                language: language.name,
                options: labels.take(40).toList(),
              )
              .timeout(const Duration(seconds: 6));
          return reading.reading == Reading.result ? reading.result : null;
        } on Object {
          return null;
        }
      });
}

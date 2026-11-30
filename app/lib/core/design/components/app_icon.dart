import 'package:material_ui/material_ui.dart';

import '../assets.dart';

enum Glyph {
  add('add'),
  arrowBack('arrow_back_line'),
  arrowForward('arrow_forward_line'),
  assignment('assignment'),
  badge('badge'),
  block('block'),
  calendar('calendar'),
  camera('camera'),
  check('check'),
  checkCircle('check_circle'),
  checkCircleOutline('check_circle_outline'),
  chevronRight('chevron_right_line'),
  circle('circle'),
  copy('copy'),
  delete('delete_line'),
  description('description'),
  edit('edit_line'),
  editNote('edit_note'),
  error('error'),
  expandMore('expand_more_line'),
  folderOpen('folder_open'),
  graphicEq('graphic_eq'),
  info('info'),
  keyboard('keyboard_line'),
  listAlt('list_alt'),
  lock('lock'),
  logout('logout_line'),
  mic('mic'),
  micOff('mic_off'),
  networkCheck('network_check'),
  openInNew('open_in_new_line'),
  payments('payments'),
  person('person_line'),
  print('print'),
  receipt('receipt'),
  refresh('refresh'),
  search('search'),
  send('send'),
  sparkles('sparkles'),
  taskAlt('task_alt'),
  translate('translate_line'),
  verified('verified'),
  visibility('visibility'),
  visibilityOff('visibility_off'),
  volumeUp('volume_up'),
  wifi('wifi');

  const Glyph(this.file);

  final String file;

  String get asset => 'assets/icons/$file.png';
}

class AppIcon extends StatelessWidget {
  const AppIcon(this.glyph, {super.key, this.size = 24, this.tint});

  final Glyph glyph;
  final double size;
  final Color? tint;

  @override
  Widget build(BuildContext context) => SizedBox.square(
    dimension: size,
    child: Transform.scale(
      scale: 1.3,
      child: Image.asset(
        glyph.asset,
        width: size,
        height: size,
        color: tint,
        colorBlendMode: BlendMode.srcIn,
        filterQuality: FilterQuality.medium,
        excludeFromSemantics: true,
      ),
    ),
  );
}

Glyph glyphFor(AppAnimation animation) => switch (animation) {
  AppAnimation.formFill => Glyph.assignment,
  AppAnimation.homeVoice => Glyph.mic,
  AppAnimation.schemesFound => Glyph.verified,
  AppAnimation.receiptStamp => Glyph.receipt,
  AppAnimation.folderStack => Glyph.folderOpen,
  AppAnimation.profileCard => Glyph.badge,
  AppAnimation.detailsGrid => Glyph.listAlt,
  AppAnimation.languageBubbles => Glyph.translate,
  AppAnimation.soundWaves => Glyph.graphicEq,
  _ => Glyph.description,
};

import 'package:material_ui/material_ui.dart';

enum Glyph {
  add('add'),
  arrowBack('arrow_back'),
  arrowForward('arrow_forward'),
  assignment('assignment'),
  badge('badge'),
  block('block'),
  calendar('calendar'),
  camera('camera'),
  check('check'),
  checkCircle('check_circle'),
  checkCircleOutline('check_circle_outline'),
  chevronRight('chevron_right'),
  circle('circle'),
  copy('copy'),
  delete('delete'),
  description('description'),
  edit('edit'),
  editNote('edit_note'),
  error('error'),
  expandMore('expand_more'),
  folderOpen('folder_open'),
  graphicEq('graphic_eq'),
  info('info'),
  keyboard('keyboard'),
  listAlt('list_alt'),
  lock('lock'),
  logout('logout'),
  mic('mic'),
  micOff('mic_off'),
  networkCheck('network_check'),
  openInNew('open_in_new'),
  payments('payments'),
  person('person'),
  print('print'),
  receipt('receipt'),
  refresh('refresh'),
  search('search'),
  send('send'),
  sparkles('sparkles'),
  taskAlt('task_alt'),
  translate('translate'),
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

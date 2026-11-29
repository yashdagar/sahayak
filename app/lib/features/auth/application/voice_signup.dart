import 'dart:math';

import '../data/validation.dart';

const _atWords = [' at the rate of ', ' at the rate ', ' at rate ', ' एट द रेट ', ' at ', ' एट '];
const _dotWords = [' dot ', ' डॉट ', ' point '];
const _noWords = {'nahi', 'nahin', 'nai', 'no', 'nope', 'galat', 'नहीं', 'नही', 'गलत'};
const _yesWords = {
  'haan',
  'han',
  'ha',
  'haa',
  'yes',
  'yeah',
  'yep',
  'sahi',
  'ji',
  'theek',
  'thik',
  'ok',
  'okay',
  'हाँ',
  'हां',
  'हा',
  'सही',
  'जी',
  'ठीक',
};

String? spokenEmail(String heard) {
  var s = ' ${heard.toLowerCase().trim()} ';
  for (final word in _atWords) {
    s = s.replaceAll(word, '@');
  }
  for (final word in _dotWords) {
    s = s.replaceAll(word, '.');
  }
  s = s
      .replaceAll(' underscore ', '_')
      .replaceAll(RegExp(r' (dash|hyphen) '), '-')
      .replaceAll(RegExp(r'\s+'), '');
  while (s.endsWith('.')) {
    s = s.substring(0, s.length - 1);
  }
  return isEmail(s) ? s : null;
}

String spelledEmail(String email) {
  final at = email.indexOf('@');
  final local = email.substring(0, at).split('').map((c) => c == '.' ? 'dot' : c).join(' ');
  final domain = email.substring(at + 1).replaceAll('.', ' dot ');
  return '$local at $domain';
}

bool? yesOrNo(String heard) {
  final words = heard.toLowerCase().split(RegExp(r'[\s,.!?।]+')).where((w) => w.isNotEmpty);
  if (words.any(_noWords.contains)) return false;
  if (words.any(_yesWords.contains)) return true;
  return null;
}

final _namePrefix = RegExp(
  r'^(hello|hi|namaste|नमस्ते|ji|जी)?\s*'
  r"(my\s+(full\s+)?name\s+is|my\s+name'?s|(full\s+)?name\s+is|i\s+am|i'?m|this\s+is|it\s+is|it'?s|myself|"
  r'mera\s+(pura\s+|poora\s+)?(naam|name)(\s+hai)?|meraa\s+naam|naam|main|mai|mein|'
  r'मेरा\s+(पूरा\s+)?नाम(\s+है)?|नाम|मैं|मै)\s+',
  caseSensitive: false,
);
final _nameSuffix = RegExp(
  r'\s+(hai|hain|he|hoon|hun|hu|hoo|here|है|हैं|हूँ|हूं|हु)$',
  caseSensitive: false,
);

String spokenName(String heard) {
  var s = heard.trim().replaceAll(RegExp(r'[.,!?।]+'), ' ').replaceAll(RegExp(r'\s+'), ' ').trim();
  final stripped = s.replaceFirst(_namePrefix, '').replaceFirst(_nameSuffix, '').trim();
  if (stripped.isNotEmpty) s = stripped;
  return s
      .split(' ')
      .where((w) => w.isNotEmpty)
      .map((w) => RegExp('^[a-z]').hasMatch(w) ? w[0].toUpperCase() + w.substring(1) : w)
      .join(' ');
}

const passwordWords = <(String, String)>[
  ('Aam', 'आम'),
  ('Kela', 'केला'),
  ('Seb', 'सेब'),
  ('Doodh', 'दूध'),
  ('Chai', 'चाय'),
  ('Ghar', 'घर'),
  ('Gaay', 'गाय'),
  ('Phool', 'फूल'),
  ('Neela', 'नीला'),
  ('Laal', 'लाल'),
  ('Hara', 'हरा'),
  ('Peela', 'पीला'),
  ('Suraj', 'सूरज'),
  ('Chaand', 'चाँद'),
  ('Taara', 'तारा'),
  ('Nadi', 'नदी'),
  ('Pahad', 'पहाड़'),
  ('Ped', 'पेड़'),
  ('Kitaab', 'किताब'),
  ('Kalam', 'कलम'),
  ('Roti', 'रोटी'),
  ('Chawal', 'चावल'),
  ('Daal', 'दाल'),
  ('Paani', 'पानी'),
  ('Mor', 'मोर'),
  ('Tota', 'तोता'),
  ('Sher', 'शेर'),
  ('Haathi', 'हाथी'),
  ('Ghoda', 'घोड़ा'),
  ('Machhli', 'मछली'),
  ('Kursi', 'कुर्सी'),
  ('Mez', 'मेज़'),
  ('Gaadi', 'गाड़ी'),
  ('Naav', 'नाव'),
  ('Diya', 'दीया'),
  ('Mela', 'मेला'),
  ('Gaon', 'गाँव'),
  ('Khet', 'खेत'),
  ('Sona', 'सोना'),
  ('Moti', 'मोती'),
  ('Gulab', 'गुलाब'),
  ('Kamal', 'कमल'),
  ('Ganna', 'गन्ना'),
  ('Gehun', 'गेहूँ'),
];

String generatePassword([Random? random]) {
  final r = random ?? Random.secure();
  final words = [for (var i = 0; i < 3; i++) passwordWords[r.nextInt(passwordWords.length)].$1];
  return '${words.join()}${r.nextInt(9) + 1}${r.nextInt(10)}';
}

String passwordForSpeech(String password, {required bool hindi}) {
  final parts = RegExp(r'[A-Z][a-z]+|\d').allMatches(password).map((m) => m.group(0)!);
  return parts
      .map((part) {
        if (!hindi) return part;
        final word = passwordWords.where((w) => w.$1 == part).firstOrNull;
        return word?.$2 ?? part;
      })
      .join(' ');
}

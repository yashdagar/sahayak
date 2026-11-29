import 'dart:math';

import '../data/validation.dart';

const _atWords = [' at the rate of ', ' at the rate ', ' at rate ', ' एट द रेट ', ' at ', ' एट '];
const _dotWords = [' dot ', ' डॉट ', ' point '];
const _noWords = {'nahi', 'nahin', 'nai', 'no', 'nope', 'wrong', 'galat', 'नहीं', 'नही', 'गलत'};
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
  'right',
  'correct',
  'sure',
  'exactly',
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

const _noAccount = [
  "don't have",
  'do not have',
  'no account',
  'not have',
  'khata nahi',
  'khata nahin',
  'account nahi',
  'account nahin',
  'खाता नहीं',
  'अकाउंट नहीं',
];
const _newAccount = [
  'naya',
  'nayi',
  'new',
  'create',
  'banana',
  'banao',
  'banaiye',
  'नया',
  'नई',
  'बनाना',
  'बनाओ',
  'बनाइए',
];
const _haveAccount = [
  'khata hai',
  'account hai',
  'pehle se',
  'already',
  'have an account',
  'have account',
  'my account',
  'login',
  'log in',
  'खाता है',
  'पहले से',
  'लॉगिन',
];

String? spokenStart(String heard) {
  final said =
      ' ${heard.toLowerCase().replaceAll(RegExp(r'[,.!?।]+'), ' ').replaceAll(RegExp(r'\s+'), ' ').trim()} ';
  bool says(List<String> phrases) => phrases.any((p) => said.contains(' $p '));
  if (says(_noAccount) || says(_newAccount)) return 'signup';
  if (says(_haveAccount)) return 'login';
  return null;
}

String? spokenLanguage(String heard) {
  final said = heard.toLowerCase();
  final english = RegExp(r'english|inglish|angrezi|angreji|इंग्लिश|अंग्रेज़ी|अंग्रेजी')
      .hasMatch(said);
  final hindi = RegExp(r'hindi|हिंदी|हिन्दी').hasMatch(said);
  if (english == hindi) return null;
  return english ? 'en' : 'hi';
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
  ('Angoor', 'अंगूर'),
  ('Santra', 'संतरा'),
  ('Nimbu', 'नींबू'),
  ('Papita', 'पपीता'),
  ('Anaar', 'अनार'),
  ('Tarbooz', 'तरबूज़'),
  ('Kharbooja', 'खरबूजा'),
  ('Nariyal', 'नारियल'),
  ('Amrood', 'अमरूद'),
  ('Cheeku', 'चीकू'),
  ('Jamun', 'जामुन'),
  ('Leechi', 'लीची'),
  ('Ganna', 'गन्ना'),
  ('Doodh', 'दूध'),
  ('Dahi', 'दही'),
  ('Ghee', 'घी'),
  ('Makhan', 'मक्खन'),
  ('Paneer', 'पनीर'),
  ('Roti', 'रोटी'),
  ('Chawal', 'चावल'),
  ('Daal', 'दाल'),
  ('Sabzi', 'सब्ज़ी'),
  ('Aloo', 'आलू'),
  ('Pyaaz', 'प्याज़'),
  ('Tamatar', 'टमाटर'),
  ('Gajar', 'गाजर'),
  ('Mooli', 'मूली'),
  ('Matar', 'मटर'),
  ('Bhindi', 'भिंडी'),
  ('Lauki', 'लौकी'),
  ('Kaddu', 'कद्दू'),
  ('Baingan', 'बैंगन'),
  ('Gobhi', 'गोभी'),
  ('Palak', 'पालक'),
  ('Methi', 'मेथी'),
  ('Dhaniya', 'धनिया'),
  ('Pudina', 'पुदीना'),
  ('Haldi', 'हल्दी'),
  ('Mirch', 'मिर्च'),
  ('Namak', 'नमक'),
  ('Cheeni', 'चीनी'),
  ('Gud', 'गुड़'),
  ('Shahad', 'शहद'),
  ('Chai', 'चाय'),
  ('Paani', 'पानी'),
  ('Laddoo', 'लड्डू'),
  ('Jalebi', 'जलेबी'),
  ('Kheer', 'खीर'),
  ('Halwa', 'हलवा'),
  ('Samosa', 'समोसा'),
  ('Pakoda', 'पकोड़ा'),
  ('Poori', 'पूरी'),
  ('Paratha', 'पराठा'),
  ('Khichdi', 'खिचड़ी'),
  ('Achaar', 'अचार'),
  ('Gehun', 'गेहूँ'),
  ('Bajra', 'बाजरा'),
  ('Makka', 'मक्का'),
  ('Sarson', 'सरसों'),
  ('Moongfali', 'मूँगफली'),
  ('Kaju', 'काजू'),
  ('Badam', 'बादाम'),
  ('Kishmish', 'किशमिश'),
  ('Ilaichi', 'इलायची'),
  ('Saunf', 'सौंफ'),
  ('Gaay', 'गाय'),
  ('Bhains', 'भैंस'),
  ('Bakri', 'बकरी'),
  ('Bhed', 'भेड़'),
  ('Ghoda', 'घोड़ा'),
  ('Gadha', 'गधा'),
  ('Oont', 'ऊँट'),
  ('Haathi', 'हाथी'),
  ('Sher', 'शेर'),
  ('Cheeta', 'चीता'),
  ('Bhalu', 'भालू'),
  ('Bandar', 'बंदर'),
  ('Hiran', 'हिरन'),
  ('Khargosh', 'खरगोश'),
  ('Kutta', 'कुत्ता'),
  ('Billi', 'बिल्ली'),
  ('Chooha', 'चूहा'),
  ('Gilahri', 'गिलहरी'),
  ('Mor', 'मोर'),
  ('Tota', 'तोता'),
  ('Kabootar', 'कबूतर'),
  ('Chidiya', 'चिड़िया'),
  ('Kauwa', 'कौआ'),
  ('Bagula', 'बगुला'),
  ('Hans', 'हंस'),
  ('Batakh', 'बत्तख'),
  ('Murgi', 'मुर्गी'),
  ('Machhli', 'मछली'),
  ('Kachhua', 'कछुआ'),
  ('Mendhak', 'मेंढक'),
  ('Titli', 'तितली'),
  ('Madhumakkhi', 'मधुमक्खी'),
  ('Cheenti', 'चींटी'),
  ('Saanp', 'साँप'),
  ('Ullu', 'उल्लू'),
  ('Koyal', 'कोयल'),
  ('Maina', 'मैना'),
  ('Gainda', 'गैंडा'),
  ('Zebra', 'ज़ेबरा'),
  ('Lomdi', 'लोमड़ी'),
  ('Laal', 'लाल'),
  ('Neela', 'नीला'),
  ('Hara', 'हरा'),
  ('Peela', 'पीला'),
  ('Safed', 'सफ़ेद'),
  ('Kaala', 'काला'),
  ('Gulabi', 'गुलाबी'),
  ('Bhoora', 'भूरा'),
  ('Naarangi', 'नारंगी'),
  ('Baingani', 'बैंगनी'),
  ('Sunehra', 'सुनहरा'),
  ('Aasmani', 'आसमानी'),
  ('Suraj', 'सूरज'),
  ('Chaand', 'चाँद'),
  ('Taara', 'तारा'),
  ('Aasmaan', 'आसमान'),
  ('Baadal', 'बादल'),
  ('Baarish', 'बारिश'),
  ('Hawa', 'हवा'),
  ('Nadi', 'नदी'),
  ('Pahad', 'पहाड़'),
  ('Ped', 'पेड़'),
  ('Patta', 'पत्ता'),
  ('Phool', 'फूल'),
  ('Kamal', 'कमल'),
  ('Gulab', 'गुलाब'),
  ('Genda', 'गेंदा'),
  ('Jungle', 'जंगल'),
  ('Khet', 'खेत'),
  ('Mitti', 'मिट्टी'),
  ('Pathar', 'पत्थर'),
  ('Samundar', 'समुंदर'),
  ('Talaab', 'तालाब'),
  ('Jharna', 'झरना'),
  ('Barf', 'बर्फ़'),
  ('Dhoop', 'धूप'),
  ('Indradhanush', 'इंद्रधनुष'),
  ('Bijli', 'बिजली'),
  ('Ret', 'रेत'),
  ('Ghaas', 'घास'),
  ('Beej', 'बीज'),
  ('Jad', 'जड़'),
  ('Ghar', 'घर'),
  ('Kursi', 'कुर्सी'),
  ('Mez', 'मेज़'),
  ('Palang', 'पलंग'),
  ('Khidki', 'खिड़की'),
  ('Darwaza', 'दरवाज़ा'),
  ('Chhat', 'छत'),
  ('Deewar', 'दीवार'),
  ('Taala', 'ताला'),
  ('Chaabi', 'चाबी'),
  ('Ghadi', 'घड़ी'),
  ('Sheesha', 'शीशा'),
  ('Kangha', 'कंघा'),
  ('Chhaata', 'छाता'),
  ('Thaali', 'थाली'),
  ('Katori', 'कटोरी'),
  ('Gilaas', 'गिलास'),
  ('Lota', 'लोटा'),
  ('Matka', 'मटका'),
  ('Chammach', 'चम्मच'),
  ('Chaaku', 'चाकू'),
  ('Tokri', 'टोकरी'),
  ('Rassi', 'रस्सी'),
  ('Diya', 'दीया'),
  ('Mombatti', 'मोमबत्ती'),
  ('Laltain', 'लालटेन'),
  ('Pankha', 'पंखा'),
  ('Kitaab', 'किताब'),
  ('Kalam', 'कलम'),
  ('Kaagaz', 'काग़ज़'),
  ('Basta', 'बस्ता'),
  ('Topi', 'टोपी'),
  ('Joota', 'जूता'),
  ('Chappal', 'चप्पल'),
  ('Kurta', 'कुर्ता'),
  ('Saadi', 'साड़ी'),
  ('Dupatta', 'दुपट्टा'),
  ('Chunri', 'चुनरी'),
  ('Kangan', 'कंगन'),
  ('Payal', 'पायल'),
  ('Bindi', 'बिंदी'),
  ('Sona', 'सोना'),
  ('Chaandi', 'चाँदी'),
  ('Moti', 'मोती'),
  ('Heera', 'हीरा'),
  ('Gaon', 'गाँव'),
  ('Shahar', 'शहर'),
  ('Mela', 'मेला'),
  ('Mandir', 'मंदिर'),
  ('Bazaar', 'बाज़ार'),
  ('School', 'स्कूल'),
  ('Station', 'स्टेशन'),
  ('Gaadi', 'गाड़ी'),
  ('Naav', 'नाव'),
  ('Rail', 'रेल'),
  ('Cycle', 'साइकिल'),
  ('Bus', 'बस'),
  ('Patang', 'पतंग'),
  ('Dhol', 'ढोल'),
  ('Bansuri', 'बाँसुरी'),
  ('Gend', 'गेंद'),
];

const _digitWords = {
  'zero': '0',
  'shunya': '0',
  'शून्य': '0',
  'one': '1',
  'ek': '1',
  'एक': '1',
  'two': '2',
  'do': '2',
  'दो': '2',
  'three': '3',
  'teen': '3',
  'तीन': '3',
  'four': '4',
  'char': '4',
  'chaar': '4',
  'चार': '4',
  'five': '5',
  'paanch': '5',
  'panch': '5',
  'पाँच': '5',
  'पांच': '5',
  'six': '6',
  'chhah': '6',
  'chhe': '6',
  'chah': '6',
  'छह': '6',
  'छः': '6',
  'seven': '7',
  'saat': '7',
  'sat': '7',
  'सात': '7',
  'eight': '8',
  'aath': '8',
  'aat': '8',
  'आठ': '8',
  'nine': '9',
  'nau': '9',
  'no': '9',
  'नौ': '9',
};

String generatePassword([Random? random]) {
  final r = random ?? Random.secure();
  final words = [for (var i = 0; i < 4; i++) passwordWords[r.nextInt(passwordWords.length)].$1];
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

String _passwordKey(String word) => word
    .toLowerCase()
    .replaceAll('\u093C', '')
    .replaceAll('\u0901', '\u0902')
    .replaceAll(RegExp(r'[^\p{L}\p{M}\p{N}]', unicode: true), '');

String? spokenPassword(String heard) {
  final byWord = <String, String>{
    for (final (latin, hindi) in passwordWords) ...{
      _passwordKey(latin): latin,
      _passwordKey(hindi): latin,
    },
  };
  final out = StringBuffer();
  var words = 0;
  for (final raw in heard.split(RegExp(r'[\s,.।-]+'))) {
    final w = _passwordKey(raw);
    if (w.isEmpty) continue;
    if (RegExp(r'^\d+$').hasMatch(w)) {
      out.write(w);
    } else if (_digitWords.containsKey(w)) {
      out.write(_digitWords[w]);
    } else if (byWord.containsKey(w)) {
      out.write(byWord[w]);
      words++;
    } else {
      return null;
    }
  }
  final password = out.toString();
  return words >= 1 && RegExp(r'\d').hasMatch(password) ? password : null;
}

const _months = <String, int>{
  'january': 1,
  'jan': 1,
  'जनवरी': 1,
  'february': 2,
  'feb': 2,
  'फरवरी': 2,
  'फ़रवरी': 2,
  'march': 3,
  'mar': 3,
  'मार्च': 3,
  'april': 4,
  'apr': 4,
  'अप्रैल': 4,
  'अप्रेल': 4,
  'may': 5,
  'मई': 5,
  'june': 6,
  'jun': 6,
  'जून': 6,
  'july': 7,
  'jul': 7,
  'जुलाई': 7,
  'august': 8,
  'aug': 8,
  'अगस्त': 8,
  'september': 9,
  'sep': 9,
  'sept': 9,
  'सितंबर': 9,
  'सितम्बर': 9,
  'october': 10,
  'oct': 10,
  'अक्टूबर': 10,
  'अक्तूबर': 10,
  'november': 11,
  'nov': 11,
  'नवंबर': 11,
  'नवम्बर': 11,
  'december': 12,
  'dec': 12,
  'दिसंबर': 12,
  'दिसम्बर': 12,
};

String? spokenDate(String words, DateTime today) {
  final said = words.toLowerCase();
  final digits = RegExp(r'\d+').allMatches(said).map((m) => int.parse(m[0]!)).toList();
  int? month;
  for (final entry in _months.entries) {
    if (RegExp('(^|[^a-z])${entry.key}(\$|[^a-z])|${entry.key}').hasMatch(said) &&
        (entry.key.length > 3 || RegExp('\\b${entry.key}\\b').hasMatch(said))) {
      month = entry.value;
      break;
    }
  }
  int? day;
  int? year;
  if (month != null) {
    final rest = digits.toList();
    final yearAt = rest.indexWhere((n) => n >= 1000);
    if (yearAt >= 0) year = rest.removeAt(yearAt);
    if (rest.isNotEmpty) day = rest.first;
  } else if (digits.length >= 3) {
    day = digits[0];
    month = digits[1];
    year = digits[2];
  }
  if (day == null || month == null || year == null) return null;
  if (year < 100) year += year > today.year % 100 ? 1900 : 2000;
  final date = DateTime(year, month, day);
  if (date.day != day || date.month != month || date.isAfter(today)) return null;
  String two(int n) => n.toString().padLeft(2, '0');
  return '$year-${two(month)}-${two(day)}';
}

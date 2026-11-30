import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/applications/data/spoken_date.dart';

void main() {
  final today = DateTime(2026, 11, 30);

  test('a month name in English with a day and year is read', () {
    expect(spokenDate('15 March 1962', today), '1962-03-15');
    expect(spokenDate('March 15, 1962', today), '1962-03-15');
  });

  test('a month name in Hindi is read', () {
    expect(spokenDate('15 मार्च 1962', today), '1962-03-15');
  });

  test('three numbers are read as day month year', () {
    expect(spokenDate('15/03/1962', today), '1962-03-15');
    expect(spokenDate('15 3 1962', today), '1962-03-15');
  });

  test('an impossible or future date is refused', () {
    expect(spokenDate('31 February 1962', today), isNull);
    expect(spokenDate('1 January 2030', today), isNull);
  });

  test('words without a date are refused', () {
    expect(spokenDate('pata nahi', today), isNull);
  });
}

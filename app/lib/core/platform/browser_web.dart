import 'package:web/web.dart' as web;

const canPrint = true;

void printPage() => web.window.print();

void openLink(String url) => web.window.open(url, '_blank', 'noopener');

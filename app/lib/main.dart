import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'app.dart';
import 'core/language/language.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final store = PrefsLanguageStore();
  final saved = await store.read();
  runApp(
    ProviderScope(
      overrides: [
        languageStoreProvider.overrideWithValue(store),
        initialLanguageProvider.overrideWithValue(saved),
      ],
      child: const SahayakApp(),
    ),
  );
}

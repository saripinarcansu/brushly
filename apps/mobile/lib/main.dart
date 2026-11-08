import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'app.dart';
import 'core/storage/local_store.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance(); // cihazdaki kalıcı kayıtlar (geçmiş, tercihler, misafir anahtarı)
  runApp(ProviderScope(
    overrides: [localStoreProvider.overrideWithValue(PrefsLocalStore(prefs))],
    child: const BrushlyApp(),
  ));
}

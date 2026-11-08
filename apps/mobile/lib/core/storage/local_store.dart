import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Cihazda kalıcı küçük veriler (misafir anahtarı, geçmiş, tercihler, uyarı onayı).
/// Uygulamada `PrefsLocalStore` (shared_preferences: uygulama kapanınca da kalır);
/// testlerde ve varsayılan olarak `MemoryLocalStore` (yalnız bellekte).
abstract class LocalStore {
  String? getString(String key);
  Future<void> setString(String key, String value);
  Future<void> remove(String key);

  Object? getJson(String key) {
    final raw = getString(key);
    if (raw == null) return null;
    try {
      return jsonDecode(raw);
    } catch (_) {
      return null; // bozuk kayıt: yok say
    }
  }

  Future<void> setJson(String key, Object value) => setString(key, jsonEncode(value));
}

class MemoryLocalStore extends LocalStore {
  final _m = <String, String>{};

  @override
  String? getString(String key) => _m[key];

  @override
  Future<void> setString(String key, String value) async => _m[key] = value;

  @override
  Future<void> remove(String key) async => _m.remove(key);
}

class PrefsLocalStore extends LocalStore {
  PrefsLocalStore(this._p);

  final SharedPreferences _p;

  @override
  String? getString(String key) => _p.getString(key);

  @override
  Future<void> setString(String key, String value) => _p.setString(key, value);

  @override
  Future<void> remove(String key) => _p.remove(key);
}

/// main.dart bunu `PrefsLocalStore` ile değiştirir (override).
final localStoreProvider = Provider<LocalStore>((ref) => MemoryLocalStore());

/// Anahtar adları (sürüm eki: biçim değişirse eski kayıt okunmaz, sorun çıkmaz).
abstract final class StoreKeys {
  static const guestToken = 'guest_token_v1';
  static const history = 'history_v1';
  static const profile = 'profile_v1';
  static const uploadAck = 'upload_ack_v1';
}

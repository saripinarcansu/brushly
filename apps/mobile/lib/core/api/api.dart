import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../storage/local_store.dart';

/// Sunucu adresi. Şimdilik bilgisayardaki lab sunucusu (`uvicorn app.main:app --port 8000`, STATE 10).
/// Başka adres için: flutter run --dart-define=BRUSHLY_API=http://...
/// Android telefonda USB üzerinden: `adb reverse tcp:8000 tcp:8000` (telefonun 127.0.0.1'i bilgisayara gider).
const kApiBase = String.fromEnvironment('BRUSHLY_API', defaultValue: 'http://127.0.0.1:8000');

BaseOptions _options() => BaseOptions(
      baseUrl: kApiBase,
      connectTimeout: const Duration(seconds: 5),
      receiveTimeout: const Duration(seconds: 60),
    );

/// Misafir hesabının gizli anahtarı (STATE 10). Cihazda saklanır; yoksa sunucudan bir kez alınır.
/// Kimseye bir şey sorulmaz; ad, e-posta, yaş gönderilmez.
final authTokenProvider = FutureProvider<String>((ref) async {
  final store = ref.watch(localStoreProvider);
  final saved = store.getString(StoreKeys.guestToken);
  if (saved != null && saved.isNotEmpty) return saved;
  final r = await Dio(_options()).post<Map<String, dynamic>>('/auth/guest');
  final token = r.data!['token'] as String;
  await store.setString(StoreKeys.guestToken, token);
  return token;
});

/// Sunucu istemcisi: her isteğe misafir anahtarını ekler. Sunucu anahtarı tanımazsa (401: ör. sunucu verisi
/// silinmiş) eski anahtar atılır, yenisi alınır ve istek bir kez tekrar denenir (görsel yükleme hariç).
final dioProvider = Provider<Dio>((ref) {
  final dio = Dio(_options());
  dio.interceptors.add(InterceptorsWrapper(
    onRequest: (options, handler) async {
      try {
        final token = await ref.read(authTokenProvider.future);
        options.headers['Authorization'] = 'Bearer $token';
      } catch (_) {
        // sunucuya ulaşılamıyor: istek kendi hatasını verecek (apiErrorMessage)
      }
      handler.next(options);
    },
    onError: (e, handler) async {
      final retried = e.requestOptions.extra['retried'] == true;
      if (e.response?.statusCode == 401 && !retried) {
        await ref.read(localStoreProvider).remove(StoreKeys.guestToken);
        ref.invalidate(authTokenProvider);
        if (e.requestOptions.data is! FormData) {
          try {
            final opts = e.requestOptions..extra['retried'] = true;
            return handler.resolve(await dio.fetch(opts));
          } catch (_) {}
        }
      }
      handler.next(e);
    },
  ));
  return dio;
});

/// Sunucu hatasını kullanıcıya gösterilecek sade Türkçe cümleye çevirir.
String apiErrorMessage(Object error) {
  if (error is DioException) {
    final data = error.response?.data;
    if (data is Map && data['detail'] is Map) {
      final d = data['detail'] as Map;
      if (d['code'] == 'ack_required') return 'Önce yükleme uyarısını onaylamalısın.';
      if (d['code'] == 'auth_required') return 'Oturum yenilendi. Lütfen tekrar dene.';
      if (d['message'] is String) return d['message'] as String;
    }
    if (error.response == null) {
      return 'Sunucuya ulaşılamadı. Sunucu penceresi açık mı? (backend klasöründe: uvicorn app.main:app --port 8000)';
    }
    return 'Sunucu hatası (${error.response?.statusCode}).';
  }
  return 'Beklenmeyen bir hata oldu.';
}

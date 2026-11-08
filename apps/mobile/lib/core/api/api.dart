import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Sunucu adresi. Şimdilik bilgisayardaki lab sunucusu (`uvicorn app.main:app --port 8000`, STATE 10).
/// Başka adres için: flutter run -d chrome --dart-define=BRUSHLY_API=http://...
/// (Android telefonda 127.0.0.1 telefonun kendisidir; gerçek telefon testi gelince bilgisayarın ağ adresi verilecek.)
const kApiBase = String.fromEnvironment('BRUSHLY_API', defaultValue: 'http://127.0.0.1:8000');

final dioProvider = Provider<Dio>((ref) {
  return Dio(BaseOptions(
    baseUrl: kApiBase,
    connectTimeout: const Duration(seconds: 5),
    receiveTimeout: const Duration(seconds: 60),
  ));
});

/// Sunucu hatasını kullanıcıya gösterilecek sade Türkçe cümleye çevirir.
String apiErrorMessage(Object error) {
  if (error is DioException) {
    final data = error.response?.data;
    if (data is Map && data['detail'] is Map) {
      final d = data['detail'] as Map;
      if (d['code'] == 'ack_required') return 'Önce yükleme uyarısını onaylamalısın.';
      if (d['message'] is String) return d['message'] as String;
    }
    if (error.response == null) {
      return 'Sunucuya ulaşılamadı. Sunucu penceresi açık mı? (backend klasöründe: uvicorn app.main:app --port 8000)';
    }
    return 'Sunucu hatası (${error.response?.statusCode}).';
  }
  return 'Beklenmeyen bir hata oldu.';
}

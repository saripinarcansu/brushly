import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../features/home/presentation/home_page.dart';
import '../../features/lesson/presentation/lesson_page.dart';
import '../../features/upload/presentation/upload_page.dart';

/// Uygulamanın sayfa haritası. Yeni ekranlar buraya eklenir.
final routerProvider = Provider<GoRouter>((ref) {
  return GoRouter(
    initialLocation: '/',
    routes: [
      GoRoute(path: '/', builder: (context, state) => const HomePage()),
      GoRoute(path: '/upload', builder: (context, state) => const UploadPage()),
      GoRoute(
        path: '/lesson/:id',
        builder: (context, state) => LessonPage(lessonId: state.pathParameters['id'] ?? 'demo'),
      ),
    ],
  );
});

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../features/check/presentation/check_page.dart';
import '../../features/history/presentation/history_page.dart';
import '../../features/home/presentation/home_page.dart';
import '../../features/lesson/presentation/lesson_page.dart';
import '../../features/library/presentation/library_page.dart';
import '../../features/profile/presentation/profile_page.dart';
import '../../features/upload/presentation/create_page.dart';
import '../../features/upload/presentation/upload_page.dart';

/// Uygulamanın sayfa haritası. Yeni ekranlar buraya eklenir.
final routerProvider = Provider<GoRouter>((ref) {
  return GoRouter(
    initialLocation: '/',
    routes: [
      GoRoute(path: '/', builder: (context, state) => const HomePage()),
      GoRoute(path: '/library', builder: (context, state) => const LibraryPage()),
      GoRoute(path: '/history', builder: (context, state) => const HistoryPage()),
      GoRoute(path: '/profile', builder: (context, state) => const ProfilePage()),
      GoRoute(path: '/upload', builder: (context, state) => const UploadPage()),
      GoRoute(path: '/create/:jobId', builder: (context, state) => CreatePage(jobId: state.pathParameters['jobId'] ?? '')),
      GoRoute(path: '/lesson/:id/check', builder: (context, state) => CheckPage(lessonId: state.pathParameters['id'] ?? '')),
      GoRoute(
        path: '/lesson/:id',
        builder: (context, state) => LessonPage(
          lessonId: state.pathParameters['id'] ?? 'demo',
          // ?adim=3 -> 3. adımdan başla (insan dostu: 1'den sayılır)
          initialStep: (int.tryParse(state.uri.queryParameters['adim'] ?? '') ?? 1) - 1,
        ),
      ),
    ],
  );
});

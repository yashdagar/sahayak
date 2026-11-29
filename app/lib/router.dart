import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'core/language/language.dart';
import 'features/applications/presentation/application_screen.dart';
import 'features/applications/presentation/applications_screen.dart';
import 'features/applications/presentation/details_screen.dart';
import 'features/applications/presentation/profile_screen.dart';
import 'features/applications/presentation/complaint_screen.dart';
import 'features/applications/presentation/receipt_screen.dart';
import 'features/applications/presentation/schemes_screen.dart';
import 'features/auth/application/auth_controller.dart';
import 'features/auth/presentation/forgot_password_screen.dart';
import 'features/auth/presentation/login_screen.dart';
import 'features/auth/presentation/reset_password_screen.dart';
import 'features/auth/presentation/signup_screen.dart';
import 'features/auth/presentation/splash_screen.dart';
import 'features/auth/presentation/welcome_screen.dart';
import 'features/home/home_screen.dart';
import 'features/language/language_screen.dart';

const _publicRoutes = {'/welcome', '/login', '/signup', '/forgot-password', '/reset-password'};

final routerProvider = Provider<GoRouter>((ref) {
  final refresh = ValueNotifier<int>(0);
  ref.listen(authControllerProvider, (_, _) => refresh.value++);
  ref.listen(languageControllerProvider, (_, _) => refresh.value++);
  ref.onDispose(refresh.dispose);

  final router = GoRouter(
    initialLocation: '/splash',
    refreshListenable: refresh,
    redirect: (context, state) {
      final location = state.matchedLocation;
      if (ref.read(languageControllerProvider) == null) {
        return location == '/language' ? null : '/language';
      }
      if (location == '/language') return '/splash';
      final auth = ref.read(authControllerProvider);
      if (auth.isLoading && !auth.hasValue) {
        if (location == '/splash') return null;
        return Uri(path: '/splash', queryParameters: {'from': state.uri.toString()}).toString();
      }
      final signedIn = auth.value != null;
      final from = state.uri.queryParameters['from'];
      if (!signedIn) {
        if (_publicRoutes.contains(location)) return null;
        return from != null && _publicRoutes.contains(Uri.parse(from).path) ? from : '/welcome';
      }
      if (location == '/splash') {
        final path = from == null ? null : Uri.parse(from).path;
        final usable = path != null && !_publicRoutes.contains(path) && path != '/splash';
        return usable ? from : '/home';
      }
      if (_publicRoutes.contains(location)) return '/home';
      return null;
    },
    routes: [
      GoRoute(path: '/language', builder: (_, _) => const LanguageScreen()),
      GoRoute(path: '/splash', builder: (_, _) => const SplashScreen()),
      GoRoute(path: '/welcome', builder: (_, _) => const WelcomeScreen()),
      GoRoute(path: '/login', builder: (_, _) => const LoginScreen()),
      GoRoute(path: '/signup', builder: (_, _) => const SignupScreen()),
      GoRoute(path: '/forgot-password', builder: (_, _) => const ForgotPasswordScreen()),
      GoRoute(
        path: '/reset-password',
        builder: (_, state) => ResetPasswordScreen(token: state.uri.queryParameters['token'] ?? ''),
      ),
      GoRoute(path: '/home', builder: (_, _) => const HomeScreen()),
      GoRoute(path: '/profile', builder: (_, _) => const ProfileScreen()),
      GoRoute(path: '/profile/details', builder: (_, _) => const DetailsScreen()),
      GoRoute(path: '/schemes', builder: (_, _) => const SchemesScreen()),
      GoRoute(path: '/application', builder: (_, _) => const ApplicationScreen()),
      GoRoute(path: '/receipt', builder: (_, _) => const ReceiptScreen()),
      GoRoute(path: '/applications', builder: (_, _) => const ApplicationsScreen()),
      GoRoute(
        path: '/applications/:id/complaint',
        builder: (_, state) => ComplaintScreen(id: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/applications/:id',
        builder: (_, state) => ReceiptScreen(id: state.pathParameters['id']),
      ),
    ],
  );
  ref.onDispose(router.dispose);
  return router;
});

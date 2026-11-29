import 'password_keeper.dart';

PasswordKeeper passwordKeeper() => const NoPasswordKeeper();

class NoPasswordKeeper implements PasswordKeeper {
  const NoPasswordKeeper();

  @override
  Future<bool> keep({required String email, required String password, required String name}) =>
      Future.value(false);

  @override
  Future<SavedLogin?> saved() => Future.value();
}

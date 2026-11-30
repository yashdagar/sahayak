import 'package:material_ui/material_ui.dart';

abstract final class AppColors {
  static const ink = Color(0xFF0B0B0C);
  static const onInk = Color(0xFFFFFFFF);
  static const canvas = Color(0xFFFAFAF8);
  static const surface = Color(0xFFFFFFFF);
  static const surfaceMuted = Color(0xFFF2F1EE);
  static const border = Color(0xFFE4E2DD);
  static const borderStrong = Color(0xFFC9C6BF);
  static const textPrimary = Color(0xFF16161A);
  static const textSecondary = Color(0xFF5E5D63);
  static const textTertiary = Color(0xFF8C8A90);
  static const accent = Color(0xFFE8A33D);
  static const accentSoft = Color(0xFFFBEBD3);
  static const danger = Color(0xFFB42318);
  static const dangerSoft = Color(0xFFFDECEA);
  static const success = Color(0xFF1F7A4D);
  static const successSoft = Color(0xFFE6F4EC);
  static const focus = Color(0xFF3A3A40);
}

abstract final class AppSpace {
  static const double xxs = 4;
  static const double xs = 8;
  static const double sm = 12;
  static const double md = 16;
  static const double lg = 24;
  static const double xl = 32;
  static const double xxl = 48;
  static const double page = 24;
}

abstract final class AppRadius {
  static const double sm = 10;
  static const double md = 14;
  static const double lg = 20;
  static const double xl = 28;
  static const double pill = 999;
}

abstract final class AppSize {
  static const double buttonHeight = 56;
  static const double fieldHeight = 56;
  static const double maxContentWidth = 440;
  static const double touchTarget = 48;
}

abstract final class AppMotion {
  static const fast = Duration(milliseconds: 150);
  static const base = Duration(milliseconds: 240);
  static const slow = Duration(milliseconds: 420);
  static const curve = Curves.easeOutCubic;
}

abstract final class AppShadow {
  static const soft = [
    BoxShadow(color: Color(0x0D16161A), blurRadius: 2, offset: Offset(0, 1)),
    BoxShadow(color: Color(0x0F16161A), blurRadius: 8, offset: Offset(0, 4)),
    BoxShadow(color: Color(0x1216161A), blurRadius: 20, offset: Offset(0, 12)),
  ];
  static const receipt = [
    BoxShadow(color: Color(0x0A16161A), blurRadius: 2, offset: Offset(0, 1)),
    BoxShadow(color: Color(0x0D16161A), blurRadius: 8, offset: Offset(0, 4)),
    BoxShadow(color: Color(0x0F16161A), blurRadius: 20, offset: Offset(0, 10), spreadRadius: -4),
  ];
  static const stack = [
    BoxShadow(color: Color(0x0D16161A), blurRadius: 2, offset: Offset(0, 1)),
    BoxShadow(color: Color(0x1216161A), blurRadius: 12, offset: Offset(0, 6)),
    BoxShadow(color: Color(0x1716161A), blurRadius: 36, offset: Offset(0, 20)),
    BoxShadow(color: Color(0x1F16161A), blurRadius: 84, offset: Offset(0, 48), spreadRadius: -12),
  ];
}

import 'package:google_fonts/google_fonts.dart';
import 'package:material_ui/material_ui.dart';

import 'tokens.dart';

abstract final class AppText {
  static bool useGoogleFonts = true;

  static TextStyle get _base {
    const style = TextStyle(color: AppColors.textPrimary, height: 1.35);
    if (!useGoogleFonts) return style;
    return GoogleFonts.plusJakartaSans(textStyle: style)
        .copyWith(fontFamilyFallback: [GoogleFonts.notoSansDevanagari().fontFamily!]);
  }

  static TextStyle get display =>
      _base.copyWith(fontSize: 34, fontWeight: FontWeight.w700, height: 1.12, letterSpacing: -0.8);
  static TextStyle get title =>
      _base.copyWith(fontSize: 26, fontWeight: FontWeight.w700, height: 1.18, letterSpacing: -0.4);
  static TextStyle get heading => _base.copyWith(fontSize: 19, fontWeight: FontWeight.w600);
  static TextStyle get body => _base.copyWith(fontSize: 16, fontWeight: FontWeight.w400);
  static TextStyle get bodyStrong => _base.copyWith(fontSize: 16, fontWeight: FontWeight.w600);
  static TextStyle get label => _base.copyWith(fontSize: 14, fontWeight: FontWeight.w600);
  static TextStyle get caption =>
      _base.copyWith(fontSize: 13, fontWeight: FontWeight.w500, color: AppColors.textSecondary);
  static TextStyle get hindi {
    const style = TextStyle(
      fontSize: 15,
      fontWeight: FontWeight.w500,
      color: AppColors.textSecondary,
      height: 1.4,
    );
    return useGoogleFonts ? GoogleFonts.notoSansDevanagari(textStyle: style) : style;
  }
}

ThemeData buildAppTheme() {
  const scheme = ColorScheme.light(
    primary: AppColors.ink,
    onPrimary: AppColors.onInk,
    secondary: AppColors.accent,
    onSecondary: AppColors.ink,
    surface: AppColors.surface,
    onSurface: AppColors.textPrimary,
    error: AppColors.danger,
    onError: AppColors.onInk,
    outline: AppColors.border,
  );

  final fieldBorder = OutlineInputBorder(
    borderRadius: BorderRadius.circular(AppRadius.md),
    borderSide: const BorderSide(color: AppColors.border),
  );

  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: AppColors.canvas,
    splashFactory: InkSparkle.splashFactory,
    textTheme: TextTheme(
      displaySmall: AppText.display,
      headlineSmall: AppText.title,
      titleMedium: AppText.heading,
      bodyLarge: AppText.body,
      bodyMedium: AppText.body,
      labelLarge: AppText.label,
      bodySmall: AppText.caption,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: AppColors.surface,
      contentPadding: const EdgeInsets.symmetric(horizontal: AppSpace.md, vertical: 18),
      hintStyle: AppText.body.copyWith(color: AppColors.textTertiary),
      labelStyle: AppText.body.copyWith(color: AppColors.textSecondary),
      floatingLabelStyle: AppText.label.copyWith(color: AppColors.textPrimary),
      border: fieldBorder,
      enabledBorder: fieldBorder,
      focusedBorder: fieldBorder.copyWith(
        borderSide: const BorderSide(color: AppColors.focus, width: 1.6),
      ),
      errorBorder: fieldBorder.copyWith(borderSide: const BorderSide(color: AppColors.danger)),
      focusedErrorBorder: fieldBorder.copyWith(
        borderSide: const BorderSide(color: AppColors.danger, width: 1.6),
      ),
      errorStyle: AppText.caption.copyWith(color: AppColors.danger),
    ),
    textSelectionTheme: const TextSelectionThemeData(
      cursorColor: AppColors.ink,
      selectionColor: AppColors.accentSoft,
      selectionHandleColor: AppColors.ink,
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: AppColors.textPrimary,
      contentTextStyle: AppText.body.copyWith(color: AppColors.onInk),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadius.md)),
    ),
    dividerTheme: const DividerThemeData(color: AppColors.border, thickness: 1, space: 1),
  );
}

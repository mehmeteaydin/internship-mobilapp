import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_typography.dart';

/// Erciyes Üniversitesi kurumsal Material 3 teması.
abstract final class ErciyesTheme {
  static ThemeData light() {
    const colorScheme = ColorScheme.light(
      primary: ErciyesColors.navyDeep,
      onPrimary: ErciyesColors.surface,
      secondary: ErciyesColors.crestBlue,
      onSecondary: ErciyesColors.surface,
      surface: ErciyesColors.surface,
      onSurface: ErciyesColors.inkPrimary,
      error: ErciyesColors.notEligibleFg,
      onError: ErciyesColors.surface,
      outline: ErciyesColors.border,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: ErciyesColors.canvas,
      textTheme: ErciyesTypography.textTheme,
      dividerColor: ErciyesColors.border,
      splashFactory: InkSparkle.splashFactory,
      appBarTheme: const AppBarTheme(
        backgroundColor: ErciyesColors.surface,
        foregroundColor: ErciyesColors.navyDeep,
        elevation: 0,
        scrolledUnderElevation: 1,
        surfaceTintColor: Colors.transparent,
        centerTitle: true,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: ErciyesColors.surfaceSoft,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: ErciyesColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: ErciyesColors.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: ErciyesColors.crestBlue, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: ErciyesColors.notEligibleFg),
        ),
        labelStyle: const TextStyle(
          fontSize: 13,
          fontWeight: FontWeight.w500,
          color: ErciyesColors.inkMuted,
        ),
      ),
      datePickerTheme: DatePickerThemeData(
        backgroundColor: ErciyesColors.surface,
        headerBackgroundColor: ErciyesColors.navyDeep,
        headerForegroundColor: ErciyesColors.surface,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      ),
    );
  }
}

import 'package:flutter/material.dart';

/// Akıcı buton ve gezinme geçişleri için standart süreler ve eğriler.
abstract final class ErciyesMotion {
  static const Duration press = Duration(milliseconds: 110);
  static const Duration release = Duration(milliseconds: 210);
  static const Duration fast = Duration(milliseconds: 160);
  static const Duration normal = Duration(milliseconds: 260);
  static const Duration medium = Duration(milliseconds: 340);
  static const Duration slow = Duration(milliseconds: 440);

  static const Curve standard = Curves.easeOutCubic;
  static const Curve emphasized = Curves.easeInOutCubic;
  static const Curve springOut = Curves.easeOutBack;
}

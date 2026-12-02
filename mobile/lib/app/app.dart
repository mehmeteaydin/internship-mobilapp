import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/app/navigation/app_shell.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_theme.dart';

class StajYardimcisiApp extends StatelessWidget {
  const StajYardimcisiApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Erciyes Staj Yardımcısı',
      debugShowCheckedModeBanner: false,
      theme: ErciyesTheme.light(),
      home: const AppShell(),
    );
  }
}

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/app/app.dart';
import 'package:staj_yardimcisi/core/services/file_download_helper.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  // Önceki oturum yarıda kesildiyse cihazda kişisel belge kopyası bırakma.
  unawaited(cleanupPickedFiles());
  unawaited(cleanupTemporaryExports());
  runApp(const StajYardimcisiApp());
}

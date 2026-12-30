import 'dart:typed_data';

import 'file_download_helper_types.dart';

Future<FileSaveResult> saveFileBytes({
  required Uint8List bytes,
  required String filename,
  required String contentType,
}) async {
  return const FileSaveResult(saved: false);
}

Future<bool> openSavedFile({
  required String filePath,
  required String contentType,
}) async {
  return false;
}

Future<bool> shareSavedFile({
  required String filePath,
  required String filename,
  required String contentType,
}) async {
  return false;
}

Future<void> cleanupTemporaryExports() async {}

Future<void> cleanupPickedFiles() async {}

// ignore_for_file: avoid_web_libraries_in_flutter, deprecated_member_use

import 'dart:html' as html;
import 'dart:typed_data';

import 'file_download_helper_types.dart';

Future<FileSaveResult> saveFileBytes({
  required Uint8List bytes,
  required String filename,
  required String contentType,
}) async {
  final safeName = sanitizeDownloadFilename(filename);
  final blob = html.Blob(<dynamic>[bytes], contentType);
  final url = html.Url.createObjectUrlFromBlob(blob);
  final anchor = html.AnchorElement(href: url)
    ..download = safeName
    ..style.display = 'none';
  html.document.body?.children.add(anchor);
  anchor.click();
  anchor.remove();
  html.Url.revokeObjectUrl(url);
  return const FileSaveResult(
    saved: true,
    locationLabel: 'Tarayıcı İndirilenler',
  );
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

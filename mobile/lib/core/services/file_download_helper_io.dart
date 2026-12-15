import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/services.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';

import 'file_download_helper_types.dart';

Future<FileSaveResult> saveFileBytesToDirectory({
  required Directory directory,
  required String locationLabel,
  required Uint8List bytes,
  required String filename,
}) async {
  final safeName = sanitizeDownloadFilename(filename);
  if (!await directory.exists()) {
    await directory.create(recursive: true);
  }

  final dotIndex = safeName.lastIndexOf('.');
  final baseName = dotIndex > 0 ? safeName.substring(0, dotIndex) : safeName;
  final extension = dotIndex > 0 ? safeName.substring(dotIndex) : '';

  var candidate = File('${directory.path}${Platform.pathSeparator}$safeName');
  var suffix = 1;
  while (await candidate.exists()) {
    candidate = File(
      '${directory.path}${Platform.pathSeparator}${baseName}_$suffix$extension',
    );
    suffix++;
  }

  await candidate.writeAsBytes(bytes, flush: true);
  return FileSaveResult(
    saved: true,
    filePath: candidate.path,
    locationLabel: locationLabel,
  );
}

Future<FileSaveResult> saveFileBytes({
  required Uint8List bytes,
  required String filename,
  required String contentType,
}) async {
  try {
    Directory? targetDir;
    String locationLabel;

    if (Platform.isAndroid) {
      targetDir = await getDownloadsDirectory();
      if (targetDir != null) {
        locationLabel = 'Uygulama İndirilenler (Download)';
      } else {
        targetDir = await getApplicationDocumentsDirectory();
        locationLabel = 'Uygulama Belgeleri';
      }
    } else if (Platform.isIOS) {
      targetDir = await getApplicationDocumentsDirectory();
      locationLabel = 'Uygulama Belgeleri (Dosyalar)';
    } else {
      targetDir = await getDownloadsDirectory();
      if (targetDir != null) {
        locationLabel = 'İndirilenler (Downloads)';
      } else {
        targetDir = await getApplicationDocumentsDirectory();
        locationLabel = 'Belgeler';
      }
    }

    return await saveFileBytesToDirectory(
      directory: targetDir,
      locationLabel: locationLabel,
      bytes: bytes,
      filename: filename,
    );
  } on MissingPluginException {
    return const FileSaveResult(saved: false);
  } on UnsupportedError {
    return const FileSaveResult(saved: false);
  } catch (_) {
    return const FileSaveResult(saved: false);
  }
}

Future<bool> shareSavedFile({
  required String filePath,
  required String filename,
  required String contentType,
}) async {
  try {
    await Share.shareXFiles(
      [XFile(filePath, mimeType: contentType, name: filename)],
      subject: filename,
    );
    return true;
  } on MissingPluginException {
    return false;
  } catch (_) {
    return false;
  }
}

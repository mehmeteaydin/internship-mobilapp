import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/services.dart';
import 'package:open_filex/open_filex.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';

import 'file_download_helper_types.dart';

const String _tempExportsFolderName = 'staj_yardimcisi_exports';

Future<void> cleanupTemporaryExports() async {
  try {
    final tempDir = await getTemporaryDirectory();
    final exportDir = Directory(
      '${tempDir.path}${Platform.pathSeparator}$_tempExportsFolderName',
    );
    if (await exportDir.exists()) {
      await exportDir.delete(recursive: true);
    }
  } catch (_) {
    // Geçici dosya temizliği başarısız olursa kaydetme akışı kesilmez.
  }
}

/// Dosya seçicinin uygulama önbelleğine kopyaladığı transkript PDF'lerini siler.
Future<void> cleanupPickedFiles() async {
  try {
    await FilePicker.platform.clearTemporaryFiles();
  } catch (_) {
    // Masaüstü gibi önbellek kopyası oluşturmayan platformlarda desteklenmez.
  }
}

Future<File> _writeTempExportCopy({
  required Uint8List bytes,
  required String safeName,
}) async {
  await cleanupTemporaryExports();
  final tempDir = await getTemporaryDirectory();
  final exportDir = Directory(
    '${tempDir.path}${Platform.pathSeparator}$_tempExportsFolderName',
  );
  if (!await exportDir.exists()) {
    await exportDir.create(recursive: true);
  }
  final file = File('${exportDir.path}${Platform.pathSeparator}$safeName');
  await file.writeAsBytes(bytes, flush: true);
  return file;
}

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
  final safeName = sanitizeDownloadFilename(filename);
  try {
    final chosenPath = await FilePicker.platform.saveFile(
      dialogTitle: 'Belgeyi Kaydet',
      fileName: safeName,
      bytes: bytes,
    );

    if (chosenPath == null || chosenPath.trim().isEmpty) {
      return const FileSaveResult(saved: false, cancelled: true);
    }

    final trimmedPath = chosenPath.trim();
    final isContentUri = trimmedPath.startsWith('content://');
    String? accessiblePath;

    if (!isContentUri) {
      final savedFile = File(trimmedPath);
      if (Platform.isLinux || Platform.isMacOS || Platform.isWindows) {
        await savedFile.writeAsBytes(bytes, flush: true);
      }
      if (await savedFile.exists()) {
        accessiblePath = savedFile.path;
      }
    }

    if (accessiblePath == null) {
      final tempCopy = await _writeTempExportCopy(
        bytes: bytes,
        safeName: safeName,
      );
      accessiblePath = tempCopy.path;
    } else {
      await cleanupTemporaryExports();
    }

    return FileSaveResult(
      saved: true,
      filePath: accessiblePath,
      locationLabel: 'Seçtiğiniz Konum',
    );
  } on MissingPluginException {
    return const FileSaveResult(saved: false);
  } on UnsupportedError {
    return const FileSaveResult(saved: false);
  } catch (_) {
    return const FileSaveResult(saved: false);
  }
}

Future<bool> openSavedFile({
  required String filePath,
  required String contentType,
}) async {
  try {
    final result = await OpenFilex.open(filePath, type: contentType);
    return result.type == ResultType.done;
  } on MissingPluginException {
    return false;
  } catch (_) {
    return false;
  }
}

Future<bool> shareSavedFile({
  required String filePath,
  required String filename,
  required String contentType,
}) async {
  try {
    await Share.shareXFiles([
      XFile(filePath, mimeType: contentType, name: filename),
    ], subject: filename);
    return true;
  } on MissingPluginException {
    return false;
  } catch (_) {
    return false;
  }
}

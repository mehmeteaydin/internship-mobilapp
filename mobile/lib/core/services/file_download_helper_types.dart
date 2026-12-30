class FileSaveResult {
  const FileSaveResult({
    required this.saved,
    this.filePath,
    this.locationLabel,
    this.cancelled = false,
  });

  final bool saved;
  final String? filePath;
  final String? locationLabel;
  final bool cancelled;
}

String sanitizeDownloadFilename(String raw) {
  final stripped = raw
      .replaceAll(RegExp(r'[/\\]'), '_')
      .replaceAll(RegExp(r'[\x00-\x1F\x7F]'), '')
      .replaceAll(RegExp(r'\.{2,}'), '_')
      .trim()
      .replaceFirst(RegExp(r'^\.+'), '');
  if (stripped.isEmpty || stripped.replaceAll('_', '').isEmpty) {
    return 'staj_belgesi.bin';
  }
  return stripped;
}

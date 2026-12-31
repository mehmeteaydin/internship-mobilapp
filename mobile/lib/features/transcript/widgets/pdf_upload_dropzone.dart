import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/services/file_download_helper.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Gerçek dijital transkript PDF seçici kartı.
class PdfUploadDropzone extends StatefulWidget {
  const PdfUploadDropzone({
    super.key,
    required this.isAnalyzing,
    required this.errorMessage,
    required this.onPickPdf,
  });

  final bool isAnalyzing;
  final String? errorMessage;
  final Future<void> Function(Uint8List bytes, String filename) onPickPdf;

  @override
  State<PdfUploadDropzone> createState() => _PdfUploadDropzoneState();
}

class _PdfUploadDropzoneState extends State<PdfUploadDropzone> {
  String? _localError;

  Future<void> _selectAndAnalyzePdf() async {
    if (widget.isAnalyzing) return;
    setState(() => _localError = null);

    try {
      final result = await FilePicker.platform.pickFiles(
        type: FileType.custom,
        allowedExtensions: const ['pdf'],
        withData: true,
      );
      // İçerik artık bellekte; önbellekteki transkript kopyasını hemen sil.
      await cleanupPickedFiles();
      if (!mounted) return;
      if (result == null || result.files.isEmpty) {
        return;
      }
      final file = result.files.single;
      final bytes = file.bytes;
      if (bytes == null || bytes.isEmpty) {
        setState(() {
          _localError =
              'Seçilen PDF dosyası okunamadı. Lütfen cihazınızdan geçerli bir PDF seçin.';
        });
        return;
      }
      if (bytes.length > InternshipFlowController.maxTranscriptBytes) {
        setState(() {
          _localError = 'PDF dosyası en fazla 5 MB olabilir.';
        });
        return;
      }
      final filename =
          file.name.trim().isEmpty ? 'transkript.pdf' : file.name.trim();
      await widget.onPickPdf(bytes, filename);
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _localError =
            'Dosya seçici açılamadı. Lütfen uygulama izinlerini kontrol edip tekrar deneyin.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final displayError = _localError ?? widget.errorMessage;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    width: 42,
                    height: 42,
                    decoration: BoxDecoration(
                      color: ErciyesColors.infoBg,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: const Icon(
                      Icons.picture_as_pdf_rounded,
                      color: ErciyesColors.crestBlue,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Dijital Transkript PDF Yükle',
                          style: Theme.of(context).textTheme.titleMedium,
                        ),
                        Text(
                          'e-Devlet veya OBİSİS metin katmanlı PDF · En fazla 5 MB',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              TactileScale(
                onTap: widget.isAnalyzing ? null : _selectAndAnalyzePdf,
                borderRadius: BorderRadius.circular(16),
                child: AnimatedContainer(
                  duration: ErciyesMotion.normal,
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(
                    horizontal: 18,
                    vertical: 24,
                  ),
                  decoration: BoxDecoration(
                    color: ErciyesColors.surfaceSoft,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(
                      color: ErciyesColors.crestBlue.withAlpha(110),
                      width: 1.5,
                    ),
                  ),
                  child: Column(
                    children: [
                      if (widget.isAnalyzing)
                        const SizedBox(
                          width: 34,
                          height: 34,
                          child: CircularProgressIndicator(
                            strokeWidth: 3,
                            color: ErciyesColors.crestBlue,
                          ),
                        )
                      else
                        const Icon(
                          Icons.cloud_upload_outlined,
                          size: 36,
                          color: ErciyesColors.crestBlue,
                        ),
                      const SizedBox(height: 10),
                      Text(
                        widget.isAnalyzing
                            ? 'Transkriptiniz ayrıştırılıyor...'
                            : 'Dijital Transkript PDF Seç',
                        style: Theme.of(context).textTheme.titleSmall,
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Kamera fotoğrafı veya metin katmanı olmayan taramalar kabul edilmez.',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 14),
              ErciyesButton(
                label: widget.isAnalyzing
                    ? 'Transkript Analiz Ediliyor...'
                    : 'Cihazdan PDF Seç',
                icon: Icons.upload_file_rounded,
                isLoading: widget.isAnalyzing,
                onPressed: widget.isAnalyzing ? null : _selectAndAnalyzePdf,
              ),
              if (displayError != null && displayError.isNotEmpty) ...[
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: ErciyesColors.notEligibleBg,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: ErciyesColors.notEligibleFg.withAlpha(70),
                    ),
                  ),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(
                        Icons.error_outline_rounded,
                        size: 18,
                        color: ErciyesColors.notEligibleFg,
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          displayError,
                          style: const TextStyle(
                            fontSize: 12.5,
                            fontWeight: FontWeight.w500,
                            color: ErciyesColors.notEligibleFg,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: ErciyesColors.eligibleBg,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: ErciyesColors.eligibleFg.withAlpha(50),
                  ),
                ),
                child: const Row(
                  children: [
                    Icon(
                      Icons.memory_rounded,
                      size: 18,
                      color: ErciyesColors.eligibleFg,
                    ),
                    SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        'Belgeniz sunucuda saklanmaz. Yüklenen transkript PDF dosyası yalnızca işlem sırasında geçici olarak değerlendirilir.',
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w500,
                          color: ErciyesColors.eligibleFg,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

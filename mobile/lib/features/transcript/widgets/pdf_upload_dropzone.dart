import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Zero-Retention transkript PDF yükleme ve örnek profil seçici.
class PdfUploadDropzone extends StatefulWidget {
  const PdfUploadDropzone({
    super.key,
    required this.onAnalyzeSample,
  });

  final ValueChanged<TranscriptSampleProfile> onAnalyzeSample;

  @override
  State<PdfUploadDropzone> createState() => _PdfUploadDropzoneState();
}

class _PdfUploadDropzoneState extends State<PdfUploadDropzone> {
  String? _analyzingId;

  Future<void> _runSimulatedAnalysis(TranscriptSampleProfile sample) async {
    setState(() => _analyzingId = sample.id);
    await Future<void>.delayed(const Duration(milliseconds: 520));
    if (!mounted) return;
    setState(() => _analyzingId = null);
    widget.onAnalyzeSample(sample);
  }

  @override
  Widget build(BuildContext context) {
    const samples = ErciyesMockData.transcriptSamples;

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
                onTap: () => _runSimulatedAnalysis(samples.first),
                borderRadius: BorderRadius.circular(16),
                child: AnimatedContainer(
                  duration: ErciyesMotion.normal,
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(
                    horizontal: 18,
                    vertical: 22,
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
                      const Icon(
                        Icons.cloud_upload_outlined,
                        size: 36,
                        color: ErciyesColors.crestBlue,
                      ),
                      const SizedBox(height: 10),
                      Text(
                        _analyzingId != null
                            ? 'RAM üzerinde ayrıştırılıyor...'
                            : 'Dijital PDF Seç veya Örnekle Test Et',
                        style: Theme.of(context).textTheme.titleSmall,
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Kamera fotoğrafı veya metin katmanı olmayan taramalar kabul edilmez (Karar 2026/01).',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
              ),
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
                        'Zero-Retention: PDF belgeniz diske veya veritabanına yazılmaz; yalnızca geçici bellekte okunur.',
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
        const SizedBox(height: 14),
        SectionCard(
          title: 'Hızlı Örnek Transkript Profilleri',
          child: Column(
            children: [
              for (var i = 0; i < samples.length; i++) ...[
                _SampleProfileTile(
                  sample: samples[i],
                  isLoading: _analyzingId == samples[i].id,
                  onTap: _analyzingId == null
                      ? () => _runSimulatedAnalysis(samples[i])
                      : null,
                ),
                if (i < samples.length - 1) const SizedBox(height: 10),
              ],
            ],
          ),
        ),
      ],
    );
  }
}

class _SampleProfileTile extends StatelessWidget {
  const _SampleProfileTile({
    required this.sample,
    required this.isLoading,
    this.onTap,
  });

  final TranscriptSampleProfile sample;
  final bool isLoading;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return TactileScale(
      onTap: onTap,
      borderRadius: BorderRadius.circular(14),
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: ErciyesColors.surfaceSoft,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: ErciyesColors.border),
        ),
        child: Row(
          children: [
            Container(
              width: 38,
              height: 38,
              decoration: BoxDecoration(
                color: ErciyesColors.infoBg,
                borderRadius: BorderRadius.circular(10),
              ),
              child: isLoading
                  ? const Padding(
                      padding: EdgeInsets.all(9),
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: ErciyesColors.navyDeep,
                      ),
                    )
                  : const Icon(
                      Icons.description_outlined,
                      size: 20,
                      color: ErciyesColors.navyDeep,
                    ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    sample.label,
                    style: Theme.of(context).textTheme.titleSmall,
                  ),
                  const SizedBox(height: 2),
                  Text(
                    '${sample.subtitle} · ${sample.fileSizeKb} KB',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
            const Icon(
              Icons.chevron_right_rounded,
              color: ErciyesColors.inkMuted,
            ),
          ],
        ),
      ),
    );
  }
}

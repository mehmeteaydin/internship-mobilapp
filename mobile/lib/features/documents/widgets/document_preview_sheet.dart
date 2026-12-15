import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/erciyes_crest.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Üretilen belgenin önizleme, güvenlik başlıkları ve cihaza indirme onay sayfası.
class DocumentPreviewSheet extends StatefulWidget {
  const DocumentPreviewSheet({
    super.key,
    required this.template,
    required this.outputExtension,
    required this.studentName,
    required this.studentNo,
    required this.companyName,
    required this.dateRangeText,
    this.onDownload,
  });

  final DocumentTemplateOption template;
  final String outputExtension;
  final String studentName;
  final String studentNo;
  final String companyName;
  final String dateRangeText;
  final Future<TemplateDownloadOutcome> Function()? onDownload;

  static Future<TemplateDownloadOutcome?> show(
    BuildContext context, {
    required DocumentTemplateOption template,
    required String outputExtension,
    required String studentName,
    required String studentNo,
    required String companyName,
    required String dateRangeText,
    Future<TemplateDownloadOutcome> Function()? onDownload,
  }) {
    return showModalBottomSheet<TemplateDownloadOutcome>(
      context: context,
      isScrollControlled: true,
      backgroundColor: ErciyesColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (_) => DocumentPreviewSheet(
        template: template,
        outputExtension: outputExtension,
        studentName: studentName,
        studentNo: studentNo,
        companyName: companyName,
        dateRangeText: dateRangeText,
        onDownload: onDownload,
      ),
    );
  }

  @override
  State<DocumentPreviewSheet> createState() => _DocumentPreviewSheetState();
}

class _DocumentPreviewSheetState extends State<DocumentPreviewSheet> {
  bool _isDownloading = false;

  Future<void> _handleDownloadPressed(String fileName) async {
    final onDownload = widget.onDownload;
    if (onDownload == null) {
      Navigator.of(context).pop();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: ErciyesColors.navyDeep,
          content: Text('$fileName indirilmeye hazır.'),
        ),
      );
      return;
    }

    setState(() => _isDownloading = true);
    final outcome = await onDownload();
    if (!mounted) return;
    Navigator.of(context).pop(outcome);
  }

  @override
  Widget build(BuildContext context) {
    final fileName =
        '${widget.template.templateKey}_${widget.studentNo}.${widget.outputExtension}';

    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(20, 14, 20, 22),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Center(
              child: Container(
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  color: ErciyesColors.borderStrong,
                  borderRadius: BorderRadius.circular(4),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                const ErciyesCrest(size: 36),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Belge Hazır (${widget.outputExtension.toUpperCase()})',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      Text(
                        fileName,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
                const StatusBadge(
                  label: 'Zero-Retention',
                  foreground: ErciyesColors.eligibleFg,
                  background: ErciyesColors.eligibleBg,
                  compact: true,
                ),
              ],
            ),
            const SizedBox(height: 16),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: ErciyesColors.surfaceSoft,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: ErciyesColors.border),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _PreviewRow(
                    label: 'Şablon',
                    value:
                        '${widget.template.name} (${widget.template.versionLabel})',
                  ),
                  const Divider(height: 16),
                  _PreviewRow(
                    label: 'Kategori / Biçim',
                    value:
                        '${widget.template.category.displayLabel} · ${widget.template.formatLabel}',
                  ),
                  const Divider(height: 16),
                  _PreviewRow(
                    label: 'Öğrenci',
                    value: '${widget.studentName} (${widget.studentNo})',
                  ),
                  const Divider(height: 16),
                  _PreviewRow(
                    label: 'Staj Kurumu',
                    value: widget.companyName,
                  ),
                  const Divider(height: 16),
                  _PreviewRow(
                    label: 'Tarih Aralığı',
                    value: widget.dateRangeText,
                  ),
                  const Divider(height: 16),
                  const _PreviewRow(
                    label: 'Güvenlik Başlığı',
                    value: 'Cache-Control: no-store · RAM-only',
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: ErciyesButton(
                    label: 'Kapat',
                    variant: ErciyesButtonVariant.outline,
                    onPressed: _isDownloading
                        ? null
                        : () => Navigator.of(context).pop(),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: ErciyesButton(
                    label: 'Cihaza İndir',
                    icon: Icons.download_done_rounded,
                    isLoading: _isDownloading,
                    onPressed: () => _handleDownloadPressed(fileName),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _PreviewRow extends StatelessWidget {
  const _PreviewRow({
    required this.label,
    required this.value,
  });

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: 112,
          child: Text(label, style: Theme.of(context).textTheme.bodySmall),
        ),
        Expanded(
          child: Text(
            value,
            style: Theme.of(context).textTheme.titleSmall,
          ),
        ),
      ],
    );
  }
}

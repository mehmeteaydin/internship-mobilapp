import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// 15 resmî Erciyes şablonunu kategori filtresi ve anonim indirme ile sunan katalog görünümü.
class OfficialTemplateCatalog extends StatefulWidget {
  const OfficialTemplateCatalog({
    super.key,
    required this.templates,
    required this.syncedFromBackend,
    required this.isSyncing,
    required this.downloadingTemplateId,
    required this.onRefresh,
    required this.onDownload,
    required this.onFillTemplate,
  });

  final List<DocumentTemplateOption> templates;
  final bool syncedFromBackend;
  final bool isSyncing;
  final String? downloadingTemplateId;
  final VoidCallback onRefresh;
  final ValueChanged<DocumentTemplateOption> onDownload;
  final ValueChanged<DocumentTemplateOption> onFillTemplate;

  @override
  State<OfficialTemplateCatalog> createState() =>
      _OfficialTemplateCatalogState();
}

class _OfficialTemplateCatalogState extends State<OfficialTemplateCatalog> {
  TemplateCategory? _selectedCategory;

  static const List<TemplateCategory> _filterOrder = [
    TemplateCategory.applicationForm,
    TemplateCategory.petition,
    TemplateCategory.guide,
    TemplateCategory.reportTr,
    TemplateCategory.reportEn,
  ];

  @override
  Widget build(BuildContext context) {
    final all = widget.templates;
    final filtered = _selectedCategory == null
        ? all
        : all.where((t) => t.category == _selectedCategory).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionCard(
          title: 'Resmî Erciyes Şablon Kataloğu (${all.length})',
          trailing: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              StatusBadge(
                label: widget.syncedFromBackend ? 'Canlı API' : 'Yerel Katalog',
                foreground: widget.syncedFromBackend
                    ? ErciyesColors.eligibleFg
                    : ErciyesColors.crestBlue,
                background: widget.syncedFromBackend
                    ? ErciyesColors.eligibleBg
                    : ErciyesColors.infoBg,
                compact: true,
              ),
              const SizedBox(width: 4),
              IconButton(
                tooltip: 'Şablon Kataloğunu Yenile',
                visualDensity: VisualDensity.compact,
                onPressed: widget.isSyncing ? null : widget.onRefresh,
                icon: widget.isSyncing
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(
                        Icons.refresh_rounded,
                        size: 18,
                        color: ErciyesColors.crestBlue,
                      ),
              ),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Tüm resmî başvuru formları, dilekçeler, staj raporu yazım kılavuzu ve Türkçe/İngilizce rapor şablonları transkript onayı beklemeden anonim olarak indirilebilir.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const SizedBox(height: 12),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: [
                    _CategoryChip(
                      label: 'Tümü (${all.length})',
                      selected: _selectedCategory == null,
                      onTap: () => setState(() => _selectedCategory = null),
                    ),
                    for (final category in _filterOrder) ...[
                      const SizedBox(width: 8),
                      _CategoryChip(
                        label:
                            '${category.displayLabel} (${all.where((t) => t.category == category).length})',
                        selected: _selectedCategory == category,
                        onTap: () =>
                            setState(() => _selectedCategory = category),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        if (filtered.isEmpty)
          SectionCard(
            child: Text(
              'Bu kategoride aktif resmî belge bulunamadı.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          )
        else
          for (var i = 0; i < filtered.length; i++) ...[
            _CatalogTemplateCard(
              template: filtered[i],
              isDownloading: widget.downloadingTemplateId == filtered[i].id,
              isOnline: widget.syncedFromBackend,
              onDownload: () => widget.onDownload(filtered[i]),
              onFill: filtered[i].isFillable
                  ? () => widget.onFillTemplate(filtered[i])
                  : null,
            ),
            if (i < filtered.length - 1) const SizedBox(height: 10),
          ],
      ],
    );
  }
}

class _CategoryChip extends StatelessWidget {
  const _CategoryChip({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return TactileScale(
      onTap: () {
        HapticFeedback.selectionClick();
        onTap();
      },
      pressedScale: 0.95,
      borderRadius: BorderRadius.circular(999),
      child: AnimatedContainer(
        duration: ErciyesMotion.fast,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
        decoration: BoxDecoration(
          color: selected ? ErciyesColors.navyDeep : ErciyesColors.surfaceSoft,
          borderRadius: BorderRadius.circular(999),
          border: Border.all(
            color: selected ? ErciyesColors.navyDeep : ErciyesColors.border,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 12,
            fontWeight: FontWeight.w600,
            color: selected ? ErciyesColors.surface : ErciyesColors.inkBody,
          ),
        ),
      ),
    );
  }
}

class _CatalogTemplateCard extends StatelessWidget {
  const _CatalogTemplateCard({
    required this.template,
    required this.isDownloading,
    required this.isOnline,
    required this.onDownload,
    this.onFill,
  });

  final DocumentTemplateOption template;
  final bool isDownloading;
  final bool isOnline;
  final VoidCallback onDownload;
  final VoidCallback? onFill;

  @override
  Widget build(BuildContext context) {
    final isPdf = template.fileFormat == TemplateFileFormat.pdf;
    final fillabilityText = template.supportsPdfOverlay
        ? 'Doğrudan PDF (${template.placeholdersCount} alan)'
        : template.isFillable
            ? 'Doldurulabilir (${template.placeholdersCount} alan)'
            : 'Statik Resmî Belge';

    return SectionCard(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              StatusBadge(
                label: template.fileExtension.toUpperCase(),
                foreground:
                    isPdf ? ErciyesColors.notEligibleFg : ErciyesColors.crestBlue,
                background:
                    isPdf ? ErciyesColors.notEligibleBg : ErciyesColors.infoBg,
                compact: true,
              ),
              StatusBadge(
                label: template.category.displayLabel,
                foreground: ErciyesColors.inkBody,
                background: ErciyesColors.surfaceSoft,
                compact: true,
              ),
              StatusBadge(
                label: fillabilityText,
                foreground: template.isFillable
                    ? ErciyesColors.eligibleFg
                    : ErciyesColors.inkMuted,
                background: template.isFillable
                    ? ErciyesColors.eligibleBg
                    : ErciyesColors.surfaceSoft,
                compact: true,
              ),
            ],
          ),
          const SizedBox(height: 10),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Text(
                  template.name,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
              const SizedBox(width: 8),
              Text(
                template.versionLabel,
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      fontWeight: FontWeight.w700,
                      color: ErciyesColors.crestBlue,
                    ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            template.description,
            style: Theme.of(context).textTheme.bodySmall,
          ),
          if (!isOnline) ...[
            const SizedBox(height: 8),
            const Text(
              'İndirmek için sunucu bağlantısı gerekir.',
              style: TextStyle(
                fontSize: 11.5,
                fontWeight: FontWeight.w500,
                color: ErciyesColors.reviewFg,
              ),
            ),
          ],
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: ErciyesButton(
                  label: 'İndir (${template.fileExtension.toUpperCase()})',
                  icon: Icons.download_rounded,
                  variant: onFill != null
                      ? ErciyesButtonVariant.outline
                      : ErciyesButtonVariant.primary,
                  compact: true,
                  isLoading: isDownloading,
                  onPressed: isOnline ? onDownload : null,
                ),
              ),
              if (onFill != null) ...[
                const SizedBox(width: 8),
                Expanded(
                  child: ErciyesButton(
                    label: 'Formu Doldur',
                    icon: Icons.edit_document,
                    compact: true,
                    onPressed: onFill,
                  ),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}

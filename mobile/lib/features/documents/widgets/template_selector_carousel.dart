import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Doldurulabilir resmî Erciyes belge şablonlarını yatay seçilebilir kartlar olarak sunar.
class TemplateSelectorCarousel extends StatelessWidget {
  const TemplateSelectorCarousel({
    super.key,
    required this.templates,
    required this.selectedTemplateKey,
    required this.onSelect,
    this.onDownloadBlank,
    this.downloadingTemplateId,
  });

  final List<DocumentTemplateOption> templates;
  final String selectedTemplateKey;
  final ValueChanged<DocumentTemplateOption> onSelect;
  final ValueChanged<DocumentTemplateOption>? onDownloadBlank;
  final String? downloadingTemplateId;

  @override
  Widget build(BuildContext context) {
    return SectionCard(
      title: 'Doldurulabilir Resmî Şablon Seçin',
      child: templates.isEmpty
          ? Text(
              'Doldurulabilir belge şablonu bulunamadı.',
              style: Theme.of(context).textTheme.bodySmall,
            )
          : SizedBox(
              height: 172,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: templates.length,
                separatorBuilder: (_, __) => const SizedBox(width: 10),
                itemBuilder: (context, index) {
                  final tpl = templates[index];
                  final selected = tpl.templateKey == selectedTemplateKey;
                  final isDownloading = downloadingTemplateId == tpl.id;

                  return SizedBox(
                    width: 262,
                    child: TactileScale(
                      onTap: () {
                        HapticFeedback.selectionClick();
                        onSelect(tpl);
                      },
                      pressedScale: 0.965,
                      borderRadius: BorderRadius.circular(15),
                      child: AnimatedContainer(
                        duration: ErciyesMotion.normal,
                        curve: ErciyesMotion.standard,
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: selected
                              ? ErciyesColors.navyDeep
                              : ErciyesColors.surfaceSoft,
                          borderRadius: BorderRadius.circular(15),
                          border: Border.all(
                            color: selected
                                ? ErciyesColors.navyDeep
                                : ErciyesColors.border,
                            width: selected ? 1.5 : 1,
                          ),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Container(
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 8,
                                    vertical: 4,
                                  ),
                                  decoration: BoxDecoration(
                                    color: selected
                                        ? const Color(0x28FFFFFF)
                                        : ErciyesColors.infoBg,
                                    borderRadius: BorderRadius.circular(999),
                                  ),
                                  child: Text(
                                    '${tpl.formatLabel} · ${tpl.versionLabel}',
                                    style: TextStyle(
                                      fontSize: 10.5,
                                      fontWeight: FontWeight.w700,
                                      color: selected
                                          ? ErciyesColors.surface
                                          : ErciyesColors.crestBlue,
                                    ),
                                  ),
                                ),
                                const Spacer(),
                                if (onDownloadBlank != null)
                                  IconButton(
                                    tooltip: 'Boş Şablonu İndir',
                                    padding: EdgeInsets.zero,
                                    constraints: const BoxConstraints(
                                      minWidth: 28,
                                      minHeight: 28,
                                    ),
                                    onPressed: isDownloading
                                        ? null
                                        : () => onDownloadBlank!(tpl),
                                    icon: isDownloading
                                        ? SizedBox(
                                            width: 14,
                                            height: 14,
                                            child: CircularProgressIndicator(
                                              strokeWidth: 2,
                                              color: selected
                                                  ? ErciyesColors.surface
                                                  : ErciyesColors.crestBlue,
                                            ),
                                          )
                                        : Icon(
                                            Icons.download_rounded,
                                            size: 17,
                                            color: selected
                                                ? ErciyesColors.surface
                                                : ErciyesColors.crestBlue,
                                          ),
                                  ),
                                const SizedBox(width: 2),
                                Icon(
                                  selected
                                      ? Icons.check_circle_rounded
                                      : Icons.radio_button_unchecked_rounded,
                                  size: 18,
                                  color: selected
                                      ? const Color(0xFF7CE2A6)
                                      : ErciyesColors.inkMuted,
                                ),
                              ],
                            ),
                            const SizedBox(height: 8),
                            Text(
                              tpl.name,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                fontSize: 13.5,
                                fontWeight: FontWeight.w700,
                                height: 1.25,
                                color: selected
                                    ? ErciyesColors.surface
                                    : ErciyesColors.inkPrimary,
                              ),
                            ),
                            const SizedBox(height: 6),
                            Text(
                              tpl.description,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                fontSize: 11.5,
                                color: selected
                                    ? const Color(0xFFD5E1F2)
                                    : ErciyesColors.inkMuted,
                              ),
                            ),
                            const Spacer(),
                            Text(
                              '${tpl.placeholdersCount} alan · ${tpl.category.displayLabel}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                fontSize: 10.5,
                                fontWeight: FontWeight.w600,
                                color: selected
                                    ? const Color(0xFF9AC0F5)
                                    : ErciyesColors.crestBlue,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  );
                },
              ),
            ),
    );
  }
}

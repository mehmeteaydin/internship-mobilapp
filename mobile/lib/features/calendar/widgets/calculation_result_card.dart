import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Hesaplanan kapsayıcı bitiş tarihi, tatil dökümü ve belge aktarım kartı.
class CalculationResultCard extends StatelessWidget {
  const CalculationResultCard({
    super.key,
    required this.result,
    required this.onUseInDocument,
  });

  final DateCalculationResultModel result;
  final VoidCallback onUseInDocument;

  String _formatDate(DateTime d) =>
      '${d.day.toString().padLeft(2, '0')}.${d.month.toString().padLeft(2, '0')}.${d.year}';

  @override
  Widget build(BuildContext context) {
    final allImpacts = [
      ...result.excludedHolidays,
      ...result.halfDayHolidays,
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Text(
                    'Hesaplanan Staj Tarihleri',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  const Spacer(),
                  StatusBadge(
                    label: result.outsideOfficialWindow
                        ? 'Pencere Dışı'
                        : 'Dönem İçi',
                    foreground: result.outsideOfficialWindow
                        ? ErciyesColors.notEligibleFg
                        : ErciyesColors.eligibleFg,
                    background: result.outsideOfficialWindow
                        ? ErciyesColors.notEligibleBg
                        : ErciyesColors.eligibleBg,
                    compact: true,
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(
                    child: _DateStatTile(
                      label: 'Efektif Başlangıç',
                      value: _formatDate(result.effectiveStartDate),
                      icon: Icons.play_arrow_rounded,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: _DateStatTile(
                      label: 'Kapsayıcı Bitiş',
                      value: _formatDate(result.endDate),
                      icon: Icons.flag_rounded,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: _DateStatTile(
                      label: 'Sayılan İş Günü',
                      value: '${result.countedWorkDays} gün',
                      icon: Icons.work_history_outlined,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: _DateStatTile(
                      label: 'Toplam Takvim Aralığı',
                      value: '${result.calendarDaysSpan} gün',
                      icon: Icons.date_range_rounded,
                    ),
                  ),
                ],
              ),
              if (result.warnings.isNotEmpty) ...[
                const SizedBox(height: 14),
                for (final w in result.warnings)
                  Container(
                    margin: const EdgeInsets.only(bottom: 8),
                    padding: const EdgeInsets.all(11),
                    decoration: BoxDecoration(
                      color: ErciyesColors.reviewBg,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: ErciyesColors.reviewFg.withAlpha(65),
                      ),
                    ),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Icon(
                          Icons.warning_amber_rounded,
                          size: 17,
                          color: ErciyesColors.reviewFg,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            w,
                            style: const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                              color: ErciyesColors.reviewFg,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
              ],
              const SizedBox(height: 6),
              ErciyesButton(
                label: 'Bu Tarihlerle Belge Oluştur',
                icon: Icons.description_outlined,
                onPressed: onUseInDocument,
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        SmoothExpandableCard(
          title: 'Tatil Etkisi Dökümü (${allImpacts.length})',
          subtitle: allImpacts.isEmpty
              ? 'Seçilen aralıkta resmî/yarım gün tatil bulunmuyor'
              : 'Düşülen tam tatiller ve tam sayılan arife günleri',
          icon: Icons.event_busy_outlined,
          initiallyExpanded: allImpacts.isNotEmpty,
          child: allImpacts.isEmpty
              ? Text(
                  'Seçilen tarih aralığı yalnızca hafta içi (veya onaylı Cumartesi) iş günlerinden oluşmaktadır.',
                  style: Theme.of(context).textTheme.bodySmall,
                )
              : Column(
                  children: [
                    for (var i = 0; i < allImpacts.length; i++) ...[
                      _HolidayImpactRow(
                        item: allImpacts[i],
                        dateText: _formatDate(allImpacts[i].date),
                      ),
                      if (i < allImpacts.length - 1) const Divider(height: 16),
                    ],
                  ],
                ),
        ),
      ],
    );
  }
}

class _DateStatTile extends StatelessWidget {
  const _DateStatTile({
    required this.label,
    required this.value,
    required this.icon,
  });

  final String label;
  final String value;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: ErciyesColors.surfaceSoft,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: ErciyesColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 15, color: ErciyesColors.crestBlue),
              const SizedBox(width: 5),
              Expanded(
                child: Text(
                  label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
            ],
          ),
          const SizedBox(height: 5),
          Text(
            value,
            style: const TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w700,
              color: ErciyesColors.navyDeep,
            ),
          ),
        ],
      ),
    );
  }
}

class _HolidayImpactRow extends StatelessWidget {
  const _HolidayImpactRow({
    required this.item,
    required this.dateText,
  });

  final HolidayImpactModel item;
  final String dateText;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
          decoration: BoxDecoration(
            color: item.countedAsWorkday
                ? ErciyesColors.eligibleBg
                : ErciyesColors.notEligibleBg,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Text(
            dateText,
            style: TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w700,
              color: item.countedAsWorkday
                  ? ErciyesColors.eligibleFg
                  : ErciyesColors.notEligibleFg,
            ),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(item.name, style: Theme.of(context).textTheme.titleSmall),
              Text(item.note, style: Theme.of(context).textTheme.bodySmall),
            ],
          ),
        ),
      ],
    );
  }
}

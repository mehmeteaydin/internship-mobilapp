import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';

/// 2026–2027 Erciyes Üniversitesi resmî staj pencereleri ve tatil listesi.
class AcademicPeriodsTimeline extends StatelessWidget {
  const AcademicPeriodsTimeline({
    super.key,
    required this.periods,
    required this.holidays,
    this.syncedFromBackend = false,
    this.isSyncing = false,
    this.onRefresh,
  });

  final List<AcademicPeriodModel> periods;
  final List<CalendarHolidayModel> holidays;
  final bool syncedFromBackend;
  final bool isSyncing;
  final VoidCallback? onRefresh;

  String _formatDate(DateTime d) =>
      '${d.day.toString().padLeft(2, '0')}.${d.month.toString().padLeft(2, '0')}.${d.year}';

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionCard(
          title: 'Staj Pencereleri (${periods.length})',
          trailing: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              StatusBadge(
                label: syncedFromBackend ? 'Canlı API' : 'Yerel Veri',
                foreground: syncedFromBackend
                    ? ErciyesColors.eligibleFg
                    : ErciyesColors.crestBlue,
                background: syncedFromBackend
                    ? ErciyesColors.eligibleBg
                    : ErciyesColors.infoBg,
                compact: true,
              ),
              if (onRefresh != null) ...[
                const SizedBox(width: 4),
                IconButton(
                  tooltip: 'Takvimi Sunucudan Yenile',
                  visualDensity: VisualDensity.compact,
                  onPressed: isSyncing ? null : onRefresh,
                  icon: isSyncing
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
            ],
          ),
          child: periods.isEmpty
              ? Text(
                  'Tanımlı akademik staj dönemi bulunamadı.',
                  style: Theme.of(context).textTheme.bodySmall,
                )
              : Column(
                  children: [
                    for (var i = 0; i < periods.length; i++) ...[
                      _PeriodWindowTile(
                        period: periods[i],
                        rangeText:
                            '${periods[i].academicYear} · ${_formatDate(periods[i].internshipStartDate)} – ${_formatDate(periods[i].internshipEndDate)}',
                      ),
                      if (i < periods.length - 1) const SizedBox(height: 8),
                    ],
                  ],
                ),
        ),
        const SizedBox(height: 12),
        SmoothExpandableCard(
          title: 'Resmî Tatil ve Takvim Günleri (${holidays.length})',
          subtitle: '2429 Sayılı Kanun ve Komisyon Kararı 2026/03',
          icon: Icons.calendar_today_outlined,
          child: holidays.isEmpty
              ? Text(
                  'Kayıtlı tatil veya takvim günü bulunamadı.',
                  style: Theme.of(context).textTheme.bodySmall,
                )
              : Column(
                  children: [
                    for (var i = 0; i < holidays.length; i++) ...[
                      _HolidayCalendarRow(
                        holiday: holidays[i],
                        dateText: _formatDate(holidays[i].date),
                      ),
                      if (i < holidays.length - 1) const Divider(height: 16),
                    ],
                  ],
                ),
        ),
      ],
    );
  }
}

class _HolidayCalendarRow extends StatelessWidget {
  const _HolidayCalendarRow({
    required this.holiday,
    required this.dateText,
  });

  final CalendarHolidayModel holiday;
  final String dateText;

  @override
  Widget build(BuildContext context) {
    final countsAsWorkday = holiday.countsAsWorkday;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
          decoration: BoxDecoration(
            color: countsAsWorkday
                ? ErciyesColors.eligibleBg
                : ErciyesColors.infoBg,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Text(
            dateText,
            style: TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w700,
              color: countsAsWorkday
                  ? ErciyesColors.eligibleFg
                  : ErciyesColors.crestBlue,
            ),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                holiday.name,
                style: Theme.of(context).textTheme.titleSmall,
              ),
              const SizedBox(height: 2),
              Text(
                holiday.source,
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const SizedBox(height: 6),
              Wrap(
                spacing: 6,
                runSpacing: 4,
                children: [
                  StatusBadge(
                    label: holiday.dayTypeLabel,
                    foreground: ErciyesColors.inkBody,
                    background: ErciyesColors.surfaceSoft,
                    compact: true,
                  ),
                  if (countsAsWorkday)
                    StatusBadge(
                      label: holiday.isHalfDay
                          ? 'Yarım Gün · İş Günü Sayılır'
                          : 'İş Günü İstisnası',
                      foreground: ErciyesColors.eligibleFg,
                      background: ErciyesColors.eligibleBg,
                      compact: true,
                    ),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _PeriodWindowTile extends StatelessWidget {
  const _PeriodWindowTile({
    required this.period,
    required this.rangeText,
  });

  final AcademicPeriodModel period;
  final String rangeText;

  @override
  Widget build(BuildContext context) {
    final isSummer = period.periodType == PeriodType.sum;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: ErciyesColors.surfaceSoft,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: ErciyesColors.border),
      ),
      child: Row(
        children: [
          Container(
            width: 34,
            height: 34,
            decoration: BoxDecoration(
              color: isSummer ? ErciyesColors.reviewBg : ErciyesColors.infoBg,
              borderRadius: BorderRadius.circular(9),
            ),
            child: Icon(
              isSummer ? Icons.wb_sunny_outlined : Icons.ac_unit_rounded,
              size: 18,
              color: isSummer ? ErciyesColors.reviewFg : ErciyesColors.crestBlue,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  period.displayLabel,
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                Text(
                  rangeText,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

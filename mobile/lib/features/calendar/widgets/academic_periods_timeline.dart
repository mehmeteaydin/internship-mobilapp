import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';

/// 2026–2027 Erciyes Üniversitesi resmî staj pencereleri ve tatil listesi.
class AcademicPeriodsTimeline extends StatelessWidget {
  const AcademicPeriodsTimeline({super.key});

  String _formatDate(DateTime d) =>
      '${d.day.toString().padLeft(2, '0')}.${d.month.toString().padLeft(2, '0')}.${d.year}';

  @override
  Widget build(BuildContext context) {
    final periods = ErciyesMockData.academicPeriods;
    final holidays = ErciyesMockData.officialHolidays2027;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionCard(
          title: '2026–2027 Staj Pencereleri',
          child: Column(
            children: [
              for (var i = 0; i < periods.length; i++) ...[
                _PeriodWindowTile(
                  period: periods[i],
                  rangeText:
                      '${_formatDate(periods[i].internshipStartDate)} – ${_formatDate(periods[i].internshipEndDate)}',
                ),
                if (i < periods.length - 1) const SizedBox(height: 8),
              ],
            ],
          ),
        ),
        const SizedBox(height: 12),
        SmoothExpandableCard(
          title: '2027 Resmî Tatil Takvimi (${holidays.length})',
          subtitle: '2429 Sayılı Kanun ve Komisyon Kararı 2026/03',
          icon: Icons.calendar_today_outlined,
          child: Column(
            children: [
              for (var i = 0; i < holidays.length; i++) ...[
                Row(
                  children: [
                    Text(
                      _formatDate(holidays[i].date),
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                        color: ErciyesColors.crestBlue,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            holidays[i].name,
                            style: Theme.of(context).textTheme.titleSmall,
                          ),
                          Text(
                            holidays[i].source,
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ],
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

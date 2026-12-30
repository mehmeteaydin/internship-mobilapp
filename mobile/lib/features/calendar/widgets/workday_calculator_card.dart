import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/smooth_tab_bar.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Başlangıç tarihi, hedef iş günü, 5/6 gün modu ve dönem seçici.
class WorkdayCalculatorCard extends StatelessWidget {
  const WorkdayCalculatorCard({
    super.key,
    required this.periods,
    required this.startDate,
    required this.targetWorkDays,
    required this.workdayModeIndex,
    required this.selectedPeriodId,
    required this.onPickDate,
    required this.onChangeWorkDays,
    required this.onChangeWorkdayMode,
    required this.onChangePeriod,
    this.allowSaturdayWorkday = true,
  });

  final List<AcademicPeriodModel> periods;
  final DateTime startDate;
  final int targetWorkDays;
  final int workdayModeIndex; // 0: 5 gün, 1: 6 gün
  final String selectedPeriodId;
  final bool allowSaturdayWorkday;
  final VoidCallback onPickDate;
  final ValueChanged<int> onChangeWorkDays;
  final ValueChanged<int> onChangeWorkdayMode;
  final ValueChanged<String> onChangePeriod;

  String _formatDate(DateTime d) {
    const months = [
      'Ocak',
      'Şubat',
      'Mart',
      'Nisan',
      'Mayıs',
      'Haziran',
      'Temmuz',
      'Ağustos',
      'Eylül',
      'Ekim',
      'Kasım',
      'Aralık',
    ];
    return '${d.day} ${months[d.month - 1]} ${d.year}';
  }

  @override
  Widget build(BuildContext context) {
    const presets = [20, 30, 40];
    final String? effectivePeriodId = periods.any((p) => p.id == selectedPeriodId)
        ? selectedPeriodId
        : (periods.isNotEmpty ? periods.first.id : null);

    return SectionCard(
      title: 'Staj İş Günü Hesaplayıcı',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Staj Başlangıç Tarihi',
            style: Theme.of(context).textTheme.titleSmall,
          ),
          const SizedBox(height: 8),
          TactileScale(
            onTap: onPickDate,
            borderRadius: BorderRadius.circular(14),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
              decoration: BoxDecoration(
                color: ErciyesColors.surfaceSoft,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: ErciyesColors.border),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.event_rounded,
                    size: 20,
                    color: ErciyesColors.crestBlue,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      _formatDate(startDate),
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  ),
                  const Text(
                    'Değiştir',
                    style: TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w700,
                      color: ErciyesColors.crestBlue,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          Text(
            'Hedeflenen Toplam İş Günü',
            style: Theme.of(context).textTheme.titleSmall,
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              for (final preset in presets) ...[
                _PresetPill(
                  label: '$preset Gün',
                  selected: targetWorkDays == preset,
                  onTap: () {
                    HapticFeedback.selectionClick();
                    onChangeWorkDays(preset);
                  },
                ),
                const SizedBox(width: 8),
              ],
              const Spacer(),
              _StepperButton(
                icon: Icons.remove_rounded,
                onTap: targetWorkDays > 1
                    ? () {
                        HapticFeedback.selectionClick();
                        onChangeWorkDays(targetWorkDays - 1);
                      }
                    : null,
              ),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 10),
                child: Text(
                  '$targetWorkDays',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
              _StepperButton(
                icon: Icons.add_rounded,
                onTap: targetWorkDays < 120
                    ? () {
                        HapticFeedback.selectionClick();
                        onChangeWorkDays(targetWorkDays + 1);
                      }
                    : null,
              ),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            'Haftalık Çalışma Düzeni',
            style: Theme.of(context).textTheme.titleSmall,
          ),
          const SizedBox(height: 8),
          SmoothSegmentedControl(
            options: const ['5 İş Günü (Pzt–Cum)', '6 İş Günü (Onaylı)'],
            selectedIndex: workdayModeIndex,
            disabledIndices: allowSaturdayWorkday ? const <int>{} : const {1},
            onChanged: onChangeWorkdayMode,
          ),
          if (!allowSaturdayWorkday) ...[
            const SizedBox(height: 6),
            Text(
              'Aktif kurallarda Cumartesi çalışması kapalı olduğu için yalnızca 5 günlük düzen seçilebilir.',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: ErciyesColors.reviewFg,
                    fontWeight: FontWeight.w500,
                  ),
            ),
          ],
          const SizedBox(height: 14),
          Text(
            'Akademik Staj Dönemi',
            style: Theme.of(context).textTheme.titleSmall,
          ),
          const SizedBox(height: 8),
          DropdownButtonFormField<String>(
            key: ValueKey<String?>(effectivePeriodId),
            initialValue: effectivePeriodId,
            isExpanded: true,
            decoration: const InputDecoration(
              prefixIcon: Icon(
                Icons.school_outlined,
                color: ErciyesColors.crestBlue,
              ),
            ),
            items: [
              for (final AcademicPeriodModel p in periods)
                DropdownMenuItem<String>(
                  value: p.id,
                  child: Text(
                    p.displayLabel,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
            ],
            onChanged: (val) {
              if (val != null) onChangePeriod(val);
            },
          ),
        ],
      ),
    );
  }
}

class _PresetPill extends StatelessWidget {
  const _PresetPill({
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
      onTap: onTap,
      pressedScale: 0.94,
      borderRadius: BorderRadius.circular(10),
      child: AnimatedContainer(
        duration: ErciyesMotion.fast,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: selected ? ErciyesColors.navyDeep : ErciyesColors.surfaceSoft,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(
            color: selected ? ErciyesColors.navyDeep : ErciyesColors.border,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 12.5,
            fontWeight: FontWeight.w600,
            color: selected ? ErciyesColors.surface : ErciyesColors.inkPrimary,
          ),
        ),
      ),
    );
  }
}

class _StepperButton extends StatelessWidget {
  const _StepperButton({
    required this.icon,
    this.onTap,
  });

  final IconData icon;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return TactileScale(
      onTap: onTap,
      pressedScale: 0.90,
      borderRadius: BorderRadius.circular(10),
      child: Container(
        width: 34,
        height: 34,
        decoration: BoxDecoration(
          color: ErciyesColors.surfaceSoft,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: ErciyesColors.border),
        ),
        child: Icon(
          icon,
          size: 18,
          color: onTap != null ? ErciyesColors.navyDeep : ErciyesColors.inkMuted,
        ),
      ),
    );
  }
}

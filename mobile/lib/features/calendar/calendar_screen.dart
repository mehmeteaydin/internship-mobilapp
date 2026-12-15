import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/features/calendar/widgets/academic_periods_timeline.dart';
import 'package:staj_yardimcisi/features/calendar/widgets/calculation_result_card.dart';
import 'package:staj_yardimcisi/features/calendar/widgets/workday_calculator_card.dart';

/// İş günü hesaplayıcı ve akademik staj takvimi ekranı.
class CalendarScreen extends StatefulWidget {
  const CalendarScreen({
    super.key,
    required this.controller,
  });

  final InternshipFlowController controller;

  @override
  State<CalendarScreen> createState() => _CalendarScreenState();
}

class _CalendarScreenState extends State<CalendarScreen> {
  late DateTime _startDate;
  late int _targetWorkDays;
  late int _workdayModeIndex;
  late String _selectedPeriodId;

  @override
  void initState() {
    super.initState();
    final saved = widget.controller.lastDateCalculation;
    _startDate = saved?.startDate ?? DateTime(2027, 6, 28);
    _targetWorkDays = saved?.targetWorkDays ?? 20;
    _workdayModeIndex = (saved?.workdayMode ?? 5) == 6 ? 1 : 0;
    _selectedPeriodId = _resolveSelectedPeriodId(
      widget.controller.academicPeriods,
      widget.controller.selectedPeriodId ?? 'Y3_SUM',
    );
  }

  String _resolveSelectedPeriodId(
    List<AcademicPeriodModel> periods,
    String candidate,
  ) {
    if (periods.any((p) => p.id == candidate)) {
      return candidate;
    }
    if (periods.any((p) => p.id == 'Y3_SUM')) {
      return 'Y3_SUM';
    }
    return periods.isNotEmpty ? periods.first.id : candidate;
  }

  DateCalculationResultModel _calculateResult(
    List<AcademicPeriodModel> periods,
    List<CalendarHolidayModel> holidays,
    String effectivePeriodId,
  ) {
    AcademicPeriodModel? period;
    for (final p in periods) {
      if (p.id == effectivePeriodId) {
        period = p;
        break;
      }
    }
    return ErciyesMockData.calculateWorkdays(
      startDate: _startDate,
      targetWorkDays: _targetWorkDays,
      workdayMode: _workdayModeIndex == 1 ? 6 : 5,
      selectedPeriod: period,
      holidays: holidays,
    );
  }

  Future<void> _pickStartDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _startDate,
      firstDate: DateTime(2026, 11, 1),
      lastDate: DateTime(2028, 12, 31),
    );
    if (picked == null || !mounted) return;
    setState(() {
      _startDate = picked;
    });
  }

  @override
  Widget build(BuildContext context) {
    final periods = widget.controller.academicPeriods;
    final holidays = widget.controller.calendarDays;
    final effectivePeriodId =
        _resolveSelectedPeriodId(periods, _selectedPeriodId);
    final result = _calculateResult(periods, holidays, effectivePeriodId);

    return RefreshIndicator(
      color: ErciyesColors.navyDeep,
      onRefresh: widget.controller.refreshAcademicCalendar,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 14, 14, 114),
        children: [
          WorkdayCalculatorCard(
            periods: periods,
            startDate: _startDate,
            targetWorkDays: _targetWorkDays,
            workdayModeIndex: _workdayModeIndex,
            selectedPeriodId: effectivePeriodId,
            onPickDate: _pickStartDate,
            onChangeWorkDays: (days) => setState(() {
              _targetWorkDays = days;
            }),
            onChangeWorkdayMode: (idx) => setState(() {
              _workdayModeIndex = idx;
            }),
            onChangePeriod: (pid) => setState(() {
              _selectedPeriodId = pid;
            }),
          ),
          const SizedBox(height: 14),
          CalculationResultCard(
            result: result,
            onUseInDocument: () {
              widget.controller.saveDateCalculation(result);
              widget.controller.setTabIndex(3);
            },
          ),
          const SizedBox(height: 14),
          AcademicPeriodsTimeline(
            periods: periods,
            holidays: holidays,
            syncedFromBackend: widget.controller.calendarSyncedFromBackend,
            isSyncing: widget.controller.isSyncingCalendar,
            onRefresh: widget.controller.refreshAcademicCalendar,
          ),
        ],
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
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
  late DateCalculationResultModel _result;

  @override
  void initState() {
    super.initState();
    final saved = widget.controller.lastDateCalculation;
    _startDate = saved?.startDate ?? DateTime(2027, 6, 28);
    _targetWorkDays = saved?.targetWorkDays ?? 20;
    _workdayModeIndex = (saved?.workdayMode ?? 5) == 6 ? 1 : 0;
    _selectedPeriodId = widget.controller.selectedPeriodId ?? 'Y3_SUM';
    if (!ErciyesMockData.academicPeriods.any((p) => p.id == _selectedPeriodId)) {
      _selectedPeriodId = 'Y3_SUM';
    }
    _recalculate();
  }

  void _recalculate() {
    AcademicPeriodModel? period;
    for (final p in ErciyesMockData.academicPeriods) {
      if (p.id == _selectedPeriodId) {
        period = p;
        break;
      }
    }
    _result = ErciyesMockData.calculateWorkdays(
      startDate: _startDate,
      targetWorkDays: _targetWorkDays,
      workdayMode: _workdayModeIndex == 1 ? 6 : 5,
      selectedPeriod: period,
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
      _recalculate();
    });
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.fromLTRB(14, 14, 14, 114),
      children: [
        WorkdayCalculatorCard(
          startDate: _startDate,
          targetWorkDays: _targetWorkDays,
          workdayModeIndex: _workdayModeIndex,
          selectedPeriodId: _selectedPeriodId,
          onPickDate: _pickStartDate,
          onChangeWorkDays: (days) => setState(() {
            _targetWorkDays = days;
            _recalculate();
          }),
          onChangeWorkdayMode: (idx) => setState(() {
            _workdayModeIndex = idx;
            _recalculate();
          }),
          onChangePeriod: (pid) => setState(() {
            _selectedPeriodId = pid;
            _recalculate();
          }),
        ),
        const SizedBox(height: 14),
        CalculationResultCard(
          result: _result,
          onUseInDocument: () {
            widget.controller.saveDateCalculation(_result);
            widget.controller.setTabIndex(3);
          },
        ),
        const SizedBox(height: 14),
        const AcademicPeriodsTimeline(),
      ],
    );
  }
}

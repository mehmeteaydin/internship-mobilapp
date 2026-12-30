import 'dart:async';

import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/services/public_api_service.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/features/calendar/widgets/academic_periods_timeline.dart';
import 'package:staj_yardimcisi/features/calendar/widgets/calculation_result_card.dart';
import 'package:staj_yardimcisi/features/calendar/widgets/workday_calculator_card.dart';

/// Sunucu tabanlı iş günü hesaplayıcı ve akademik staj takvimi ekranı.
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
  DateTime? _startDate;
  late int _targetWorkDays;
  late int _workdayModeIndex;
  String? _selectedPeriodId;

  DateCalculationResultModel? _serverResult;
  bool _isCalculating = false;
  String? _calculationError;
  Timer? _debounceTimer;
  int _calcRequestSeq = 0;

  @override
  void initState() {
    super.initState();
    final saved = widget.controller.lastDateCalculation;
    _targetWorkDays = saved?.targetWorkDays ?? 20;
    _workdayModeIndex =
        (!widget.controller.allowSaturdayWorkday ||
                (saved?.workdayMode ?? 5) == 5)
            ? 0
            : 1;
    final availablePeriods = _availablePeriods();
    _selectedPeriodId = _resolveSelectedPeriodId(
      availablePeriods,
      widget.controller.selectedPeriodId,
    );
    _startDate = saved?.startDate ??
        _periodById(availablePeriods, _selectedPeriodId)?.internshipStartDate;
    _serverResult = saved;

    if (_startDate != null && saved == null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _scheduleCalculation(immediate: true);
      });
    }
  }

  @override
  void dispose() {
    _debounceTimer?.cancel();
    super.dispose();
  }

  List<AcademicPeriodModel> _availablePeriods() {
    final all = widget.controller.academicPeriods;
    final eligibleIds = widget.controller.eligibilityResult?.eligiblePeriodIds;
    if (eligibleIds != null && eligibleIds.isNotEmpty) {
      final filtered =
          all.where((p) => eligibleIds.contains(p.id)).toList(growable: false);
      if (filtered.isNotEmpty) return filtered;
    }
    return all;
  }

  String? _resolveSelectedPeriodId(
    List<AcademicPeriodModel> periods,
    String? candidate,
  ) {
    if (periods.isEmpty) return null;
    if (candidate != null && periods.any((p) => p.id == candidate)) {
      return candidate;
    }
    final summer = periods.where((p) => p.periodType == PeriodType.sum);
    if (summer.isNotEmpty) {
      return summer.first.id;
    }
    return periods.first.id;
  }

  AcademicPeriodModel? _periodById(
    List<AcademicPeriodModel> periods,
    String? id,
  ) {
    if (id == null) return null;
    for (final p in periods) {
      if (p.id == id) return p;
    }
    return null;
  }

  void _scheduleCalculation({bool immediate = false}) {
    _debounceTimer?.cancel();
    if (_startDate == null) return;
    if (immediate) {
      unawaited(_runCalculation());
      return;
    }
    _debounceTimer = Timer(const Duration(milliseconds: 300), () {
      if (mounted) {
        unawaited(_runCalculation());
      }
    });
  }

  Future<void> _runCalculation() async {
    final startDate = _startDate;
    if (startDate == null) return;

    final requestId = ++_calcRequestSeq;
    final allowSat = widget.controller.allowSaturdayWorkday;
    final mode = (allowSat && _workdayModeIndex == 1) ? 6 : 5;
    final availablePeriods = _availablePeriods();
    final effectivePeriodId =
        _resolveSelectedPeriodId(availablePeriods, _selectedPeriodId);

    setState(() {
      _isCalculating = true;
      _calculationError = null;
    });

    try {
      final calculated = await widget.controller.calculateDatesOnServer(
        startDate: startDate,
        targetWorkDays: _targetWorkDays,
        workdayMode: mode,
        periodId: effectivePeriodId,
      );
      if (!mounted || requestId != _calcRequestSeq) return;
      setState(() {
        _serverResult = calculated;
        _isCalculating = false;
        _calculationError = null;
      });
    } on PublicApiException catch (err) {
      if (!mounted || requestId != _calcRequestSeq) return;
      setState(() {
        _serverResult = null;
        _isCalculating = false;
        _calculationError = err.message.isNotEmpty
            ? err.message
            : 'İş günü hesaplaması yapılamadı. Lütfen tekrar deneyin.';
      });
    } on TimeoutException {
      if (!mounted || requestId != _calcRequestSeq) return;
      setState(() {
        _serverResult = null;
        _isCalculating = false;
        _calculationError =
            'İş günü hesaplama zaman aşımına uğradı. Lütfen tekrar deneyin.';
      });
    } catch (_) {
      if (!mounted || requestId != _calcRequestSeq) return;
      setState(() {
        _serverResult = null;
        _isCalculating = false;
        _calculationError =
            'Hesaplama servisine ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.';
      });
    }
  }

  Future<void> _pickStartDate(AcademicPeriodModel? selectedPeriod) async {
    final now = DateTime.now();
    final fallbackDate =
        selectedPeriod?.internshipStartDate ?? DateTime(now.year, now.month, now.day);
    final initial = _startDate ?? fallbackDate;
    final firstDate = DateTime(now.year - 1, 1, 1);
    final lastDate = DateTime(now.year + 3, 12, 31);
    final safeInitial = initial.isBefore(firstDate)
        ? firstDate
        : (initial.isAfter(lastDate) ? lastDate : initial);

    final picked = await showDatePicker(
      context: context,
      initialDate: safeInitial,
      firstDate: firstDate,
      lastDate: lastDate,
    );
    if (picked == null || !mounted) return;
    setState(() {
      _startDate = picked;
    });
    _scheduleCalculation();
  }

  @override
  Widget build(BuildContext context) {
    final allPeriods = widget.controller.academicPeriods;
    final availablePeriods = _availablePeriods();
    final holidays = widget.controller.calendarDays;
    final allowSat = widget.controller.allowSaturdayWorkday;
    final effectiveModeIndex = allowSat ? _workdayModeIndex : 0;
    final effectivePeriodId =
        _resolveSelectedPeriodId(availablePeriods, _selectedPeriodId);
    final selectedPeriod = _periodById(availablePeriods, effectivePeriodId);
    final effectiveStartDate =
        _startDate ?? selectedPeriod?.internshipStartDate ?? DateTime.now();

    final canUseInDocument =
        !_isCalculating && _calculationError == null && _serverResult != null;

    return RefreshIndicator(
      color: ErciyesColors.navyDeep,
      onRefresh: () async {
        await widget.controller.refreshAcademicCalendar();
        await widget.controller.refreshActiveRules();
        if (mounted) _scheduleCalculation(immediate: true);
      },
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 14, 14, 114),
        children: [
          WorkdayCalculatorCard(
            periods: availablePeriods,
            startDate: effectiveStartDate,
            targetWorkDays: _targetWorkDays,
            workdayModeIndex: effectiveModeIndex,
            selectedPeriodId: effectivePeriodId ?? '',
            allowSaturdayWorkday: allowSat,
            onPickDate: () => _pickStartDate(selectedPeriod),
            onChangeWorkDays: (days) {
              setState(() => _targetWorkDays = days);
              _scheduleCalculation();
            },
            onChangeWorkdayMode: (idx) {
              if (!allowSat && idx == 1) return;
              setState(() => _workdayModeIndex = idx);
              _scheduleCalculation();
            },
            onChangePeriod: (pid) {
              final nextPeriod = _periodById(availablePeriods, pid);
              setState(() {
                _selectedPeriodId = pid;
                if (nextPeriod != null) {
                  _startDate = nextPeriod.internshipStartDate;
                }
              });
              _scheduleCalculation();
            },
          ),
          const SizedBox(height: 14),
          CalculationResultCard(
            result: _serverResult,
            isLoading: _isCalculating,
            errorMessage: _calculationError,
            onRetry: () => _scheduleCalculation(immediate: true),
            onUseInDocument: canUseInDocument
                ? () {
                    widget.controller.saveDateCalculation(_serverResult!);
                    widget.controller.setTabIndex(3);
                  }
                : null,
          ),
          const SizedBox(height: 14),
          AcademicPeriodsTimeline(
            periods: allPeriods,
            holidays: holidays,
            syncedFromBackend: widget.controller.calendarSyncedFromBackend,
            isSyncing: widget.controller.isSyncingCalendar,
            onRefresh: () async {
              await widget.controller.refreshAcademicCalendar();
              if (mounted) _scheduleCalculation(immediate: true);
            },
          ),
        ],
      ),
    );
  }
}

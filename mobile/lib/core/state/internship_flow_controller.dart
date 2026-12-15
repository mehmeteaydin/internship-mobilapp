import 'package:flutter/foundation.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/services/public_api_service.dart';

/// Uygulama genelindeki sekmeler, uygunluk durumu, public takvim verileri ve hesaplanan staj tarihlerini yönetir.
class InternshipFlowController extends ChangeNotifier {
  InternshipFlowController({PublicApiService? apiService})
      : _apiService = apiService ?? PublicApiService(),
        _ownsApiService = apiService == null;

  final PublicApiService _apiService;
  final bool _ownsApiService;
  bool _disposed = false;

  int _tabIndex = 2; // ReferansUI'daki gibi ortadaki Ana Sayfa varsayılan açılır.
  int _assistantSegmentIndex = 0; // 0: Asistan, 1: Kural Matrisi

  TranscriptSampleProfile? _selectedSample;
  TranscriptSnapshotModel? _parsedSnapshot;
  TranscriptSnapshotModel? _confirmedSnapshot;
  bool _studentConfirmed = false;
  bool _assumeInProgressPassed = false;
  EligibilityResultModel? _eligibilityResult;

  DateCalculationResultModel? _lastDateCalculation;
  String? _selectedPeriodId;

  List<AcademicPeriodModel> _academicPeriods =
      List<AcademicPeriodModel>.from(ErciyesMockData.academicPeriods);
  List<CalendarHolidayModel> _calendarDays =
      List<CalendarHolidayModel>.from(ErciyesMockData.officialHolidays2027);

  bool _isSyncingCalendar = false;
  bool _calendarSyncedFromBackend = false;

  int get tabIndex => _tabIndex;
  int get assistantSegmentIndex => _assistantSegmentIndex;

  TranscriptSampleProfile? get selectedSample => _selectedSample;
  TranscriptSnapshotModel? get parsedSnapshot => _parsedSnapshot;
  TranscriptSnapshotModel? get confirmedSnapshot => _confirmedSnapshot;
  bool get studentConfirmed => _studentConfirmed;
  bool get assumeInProgressPassed => _assumeInProgressPassed;
  EligibilityResultModel? get eligibilityResult => _eligibilityResult;

  DateCalculationResultModel? get lastDateCalculation => _lastDateCalculation;
  String? get selectedPeriodId => _selectedPeriodId;

  List<AcademicPeriodModel> get academicPeriods =>
      List<AcademicPeriodModel>.unmodifiable(_academicPeriods);
  List<CalendarHolidayModel> get calendarDays =>
      List<CalendarHolidayModel>.unmodifiable(_calendarDays);

  bool get isSyncingCalendar => _isSyncingCalendar;
  bool get calendarSyncedFromBackend => _calendarSyncedFromBackend;
  String get apiBaseUrl => _apiService.baseUrl;

  bool get isDocumentAuthorized =>
      _eligibilityResult?.documentAuthorized ?? false;

  void _notify() {
    if (!_disposed) {
      notifyListeners();
    }
  }

  Future<void> refreshAcademicCalendar() async {
    if (_isSyncingCalendar) return;
    _isSyncingCalendar = true;
    _notify();
    try {
      final periodsFuture = _apiService.fetchAcademicPeriods();
      final daysFuture = _apiService.fetchCalendarDays();
      final periods = await periodsFuture;
      final days = await daysFuture;
      if (periods.isNotEmpty) {
        _academicPeriods = periods;
      }
      if (days.isNotEmpty) {
        _calendarDays = days;
      }
      _calendarSyncedFromBackend = true;
    } catch (_) {
      _calendarSyncedFromBackend = false;
    } finally {
      _isSyncingCalendar = false;
      _notify();
    }
  }

  void setTabIndex(int index) {
    if (_tabIndex == index) return;
    _tabIndex = index;
    _notify();
  }

  void openRulesMatrix() {
    _assistantSegmentIndex = 1;
    _tabIndex = 4;
    _notify();
  }

  void setAssistantSegmentIndex(int index) {
    if (_assistantSegmentIndex == index) return;
    _assistantSegmentIndex = index;
    _notify();
  }

  void loadTranscriptSample(TranscriptSampleProfile sample) {
    _selectedSample = sample;
    _parsedSnapshot = sample.snapshot;
    _confirmedSnapshot = sample.snapshot;
    _studentConfirmed = false;
    _assumeInProgressPassed = false;
    _eligibilityResult = null;
    _notify();
  }

  void updateConfirmedSnapshot(TranscriptSnapshotModel snapshot) {
    _confirmedSnapshot = snapshot;
    _notify();
  }

  void setStudentConfirmed(bool value) {
    _studentConfirmed = value;
    _notify();
  }

  void setAssumeInProgressPassed(bool value) {
    _assumeInProgressPassed = value;
    _notify();
  }

  EligibilityResultModel evaluateCurrentEligibility() {
    final parsed =
        _parsedSnapshot ?? ErciyesMockData.transcriptSamples.first.snapshot;
    final confirmed = _confirmedSnapshot ?? parsed;
    final result = ErciyesMockData.evaluateSnapshot(
      parsed: parsed,
      confirmed: confirmed,
      studentConfirmed: _studentConfirmed,
      assumeInProgressPassed: _assumeInProgressPassed,
    );
    _eligibilityResult = result;
    if (result.eligiblePeriodIds.isNotEmpty) {
      _selectedPeriodId = result.eligiblePeriodIds.first;
    }
    _notify();
    return result;
  }

  void resetTranscriptFlow() {
    _selectedSample = null;
    _parsedSnapshot = null;
    _confirmedSnapshot = null;
    _studentConfirmed = false;
    _assumeInProgressPassed = false;
    _eligibilityResult = null;
    _notify();
  }

  void saveDateCalculation(DateCalculationResultModel result) {
    _lastDateCalculation = result;
    if (result.periodId != null) {
      _selectedPeriodId = result.periodId;
    }
    _notify();
  }

  @override
  void dispose() {
    _disposed = true;
    if (_ownsApiService) {
      _apiService.dispose();
    }
    super.dispose();
  }
}

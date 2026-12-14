import 'package:flutter/foundation.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';

/// Uygulama genelindeki sekmeler, uygunluk durumu ve hesaplanan staj tarihlerini yönetir.
class InternshipFlowController extends ChangeNotifier {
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

  bool get isDocumentAuthorized =>
      _eligibilityResult?.documentAuthorized ?? false;

  void setTabIndex(int index) {
    if (_tabIndex == index) return;
    _tabIndex = index;
    notifyListeners();
  }

  void openRulesMatrix() {
    _assistantSegmentIndex = 1;
    _tabIndex = 4;
    notifyListeners();
  }

  void setAssistantSegmentIndex(int index) {
    if (_assistantSegmentIndex == index) return;
    _assistantSegmentIndex = index;
    notifyListeners();
  }

  void loadTranscriptSample(TranscriptSampleProfile sample) {
    _selectedSample = sample;
    _parsedSnapshot = sample.snapshot;
    _confirmedSnapshot = sample.snapshot;
    _studentConfirmed = false;
    _assumeInProgressPassed = false;
    _eligibilityResult = null;
    notifyListeners();
  }

  void updateConfirmedSnapshot(TranscriptSnapshotModel snapshot) {
    _confirmedSnapshot = snapshot;
    notifyListeners();
  }

  void setStudentConfirmed(bool value) {
    _studentConfirmed = value;
    notifyListeners();
  }

  void setAssumeInProgressPassed(bool value) {
    _assumeInProgressPassed = value;
    notifyListeners();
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
    notifyListeners();
    return result;
  }

  void resetTranscriptFlow() {
    _selectedSample = null;
    _parsedSnapshot = null;
    _confirmedSnapshot = null;
    _studentConfirmed = false;
    _assumeInProgressPassed = false;
    _eligibilityResult = null;
    notifyListeners();
  }

  void saveDateCalculation(DateCalculationResultModel result) {
    _lastDateCalculation = result;
    if (result.periodId != null) {
      _selectedPeriodId = result.periodId;
    }
    notifyListeners();
  }
}

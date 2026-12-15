import 'package:flutter/foundation.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/services/file_download_helper.dart';
import 'package:staj_yardimcisi/core/services/public_api_service.dart';

class TemplateDownloadOutcome {
  const TemplateDownloadOutcome({
    required this.succeeded,
    required this.savedToDevice,
    required this.fromBackend,
    required this.filename,
    required this.byteLength,
    required this.downloadUrl,
    required this.message,
  });

  final bool succeeded;
  final bool savedToDevice;
  final bool fromBackend;
  final String filename;
  final int byteLength;
  final String downloadUrl;
  final String message;
}

/// Uygulama genelindeki sekmeler, uygunluk durumu, public takvim/şablon verileri ve hesaplanan staj tarihlerini yönetir.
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
  List<DocumentTemplateOption> _documentTemplates =
      _sortTemplates(ErciyesMockData.documentTemplates);

  bool _isSyncingCalendar = false;
  bool _isSyncingTemplates = false;
  bool _calendarSyncedFromBackend = false;
  bool _templatesSyncedFromBackend = false;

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
  List<DocumentTemplateOption> get documentTemplates =>
      List<DocumentTemplateOption>.unmodifiable(_documentTemplates);

  List<DocumentTemplateOption> get fillableTemplates => _documentTemplates
      .where((t) => t.isFillable)
      .toList(growable: false);

  List<DocumentTemplateOption> get staticTemplates => _documentTemplates
      .where((t) => !t.isFillable)
      .toList(growable: false);

  bool get isSyncingCalendar => _isSyncingCalendar;
  bool get isSyncingTemplates => _isSyncingTemplates;
  bool get calendarSyncedFromBackend => _calendarSyncedFromBackend;
  bool get templatesSyncedFromBackend => _templatesSyncedFromBackend;
  String get apiBaseUrl => _apiService.baseUrl;

  bool get isDocumentAuthorized =>
      _eligibilityResult?.documentAuthorized ?? false;

  void _notify() {
    if (!_disposed) {
      notifyListeners();
    }
  }

  static List<DocumentTemplateOption> _sortTemplates(
    List<DocumentTemplateOption> items,
  ) {
    const categoryOrder = {
      TemplateCategory.applicationForm: 0,
      TemplateCategory.petition: 1,
      TemplateCategory.guide: 2,
      TemplateCategory.reportTr: 3,
      TemplateCategory.reportEn: 4,
      TemplateCategory.other: 5,
    };
    final copy = List<DocumentTemplateOption>.from(items);
    copy.sort((a, b) {
      if (a.isFillable != b.isFillable) {
        return a.isFillable ? -1 : 1;
      }
      final catCompare = (categoryOrder[a.category] ?? 9)
          .compareTo(categoryOrder[b.category] ?? 9);
      if (catCompare != 0) return catCompare;
      if (a.templateKey == 'erciyes_mandatory_internship_form') return -1;
      if (b.templateKey == 'erciyes_mandatory_internship_form') return 1;
      return a.name.compareTo(b.name);
    });
    return copy;
  }

  Future<void> syncPublicData() async {
    await Future.wait<void>([
      refreshAcademicCalendar(),
      refreshDocumentTemplates(),
    ]);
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

  Future<void> refreshDocumentTemplates() async {
    if (_isSyncingTemplates) return;
    _isSyncingTemplates = true;
    _notify();
    try {
      final templates = await _apiService.fetchPublicTemplates();
      if (templates.isNotEmpty) {
        _documentTemplates = _sortTemplates(templates);
      }
      _templatesSyncedFromBackend = true;
    } catch (_) {
      _templatesSyncedFromBackend = false;
    } finally {
      _isSyncingTemplates = false;
      _notify();
    }
  }

  Future<TemplateDownloadOutcome> downloadOfficialTemplate(
    DocumentTemplateOption template,
  ) async {
    final fallbackUrl = _apiService.templateDownloadUri(template.id).toString();
    try {
      final downloaded = await _apiService.downloadPublicTemplate(template);
      final saved = await saveFileBytes(
        bytes: downloaded.bytes,
        filename: downloaded.filename,
        contentType: downloaded.contentType,
      );
      final sizeLabel = _formatBytes(downloaded.bytes.length);
      return TemplateDownloadOutcome(
        succeeded: true,
        savedToDevice: saved,
        fromBackend: true,
        filename: downloaded.filename,
        byteLength: downloaded.bytes.length,
        downloadUrl: downloaded.downloadUrl,
        message: saved
            ? '${downloaded.filename} indirildi ($sizeLabel).'
            : '${downloaded.filename} sunucudan alındı ($sizeLabel).',
      );
    } catch (_) {
      return TemplateDownloadOutcome(
        succeeded: false,
        savedToDevice: false,
        fromBackend: false,
        filename: template.downloadFileName,
        byteLength: 0,
        downloadUrl: fallbackUrl,
        message:
            'Canlı sunucuya ulaşılamadı (${_apiService.baseUrl}). Şablon yolu: /api/v1/documents/templates/${template.id}/download',
      );
    }
  }

  static String _formatBytes(int bytes) {
    if (bytes >= 1024 * 1024) {
      return '${(bytes / (1024 * 1024)).toStringAsFixed(1)} MB';
    }
    if (bytes >= 1024) {
      return '${(bytes / 1024).toStringAsFixed(0)} KB';
    }
    return '$bytes B';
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

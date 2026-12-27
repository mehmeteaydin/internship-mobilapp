import 'dart:async';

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
    this.contentType = 'application/octet-stream',
    this.savedFilePath,
    this.savedLocationLabel,
    this.errorCode,
    this.requiresReEvaluation = false,
  });

  final bool succeeded;
  final bool savedToDevice;
  final bool fromBackend;
  final String filename;
  final int byteLength;
  final String downloadUrl;
  final String message;
  final String contentType;
  final String? savedFilePath;
  final String? savedLocationLabel;
  final String? errorCode;
  final bool requiresReEvaluation;
}

/// Uygulama genelindeki sekmeler, uygunluk durumu, public takvim/şablon verileri ve hesaplanan staj tarihlerini yönetir.
class InternshipFlowController extends ChangeNotifier {
  InternshipFlowController({PublicApiService? apiService})
      : _apiService = apiService ?? PublicApiService(),
        _ownsApiService = apiService == null;

  static const int maxTranscriptBytes = 5 * 1024 * 1024;

  final PublicApiService _apiService;
  final bool _ownsApiService;
  bool _disposed = false;

  int _tabIndex = 2; // ReferansUI'daki gibi ortadaki Ana Sayfa varsayılan açılır.
  int _assistantSegmentIndex = 0; // 0: Asistan, 1: Kural Matrisi

  // RAM-only transcript & HMAC session state (asla diske yazılmaz).
  String? _uploadedFileName;
  TranscriptSourceFormat _sourceFormat = TranscriptSourceFormat.unknown;
  TranscriptSnapshotModel? _parsedSnapshot;
  Map<String, dynamic>? _rawParserSnapshotJson;
  TranscriptSnapshotModel? _confirmedSnapshot;
  String? _transcriptAnalysisToken;
  List<String> _lowConfidenceFields = const [];
  List<String> _transcriptWarnings = const [];
  bool _isAnalyzingTranscript = false;
  bool _isEvaluatingEligibility = false;
  String? _transcriptErrorMessage;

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

  String? get uploadedFileName => _uploadedFileName;
  TranscriptSourceFormat get sourceFormat => _sourceFormat;
  TranscriptSnapshotModel? get parsedSnapshot => _parsedSnapshot;
  TranscriptSnapshotModel? get confirmedSnapshot => _confirmedSnapshot;
  List<String> get lowConfidenceFields =>
      List<String>.unmodifiable(_lowConfidenceFields);
  List<String> get transcriptWarnings =>
      List<String>.unmodifiable(_transcriptWarnings);
  bool get isAnalyzingTranscript => _isAnalyzingTranscript;
  bool get isEvaluatingEligibility => _isEvaluatingEligibility;
  String? get transcriptErrorMessage => _transcriptErrorMessage;
  bool get hasTranscriptSession =>
      _parsedSnapshot != null &&
      _rawParserSnapshotJson != null &&
      _transcriptAnalysisToken != null &&
      _transcriptAnalysisToken!.isNotEmpty;

  bool get studentConfirmed => _studentConfirmed;
  bool get assumeInProgressPassed => _assumeInProgressPassed;
  EligibilityResultModel? get eligibilityResult => _eligibilityResult;
  String? get documentAuthorizationToken =>
      _eligibilityResult?.documentAuthorizationToken;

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

  bool get isDocumentAuthorized {
    final result = _eligibilityResult;
    if (result == null) return false;
    final token = result.documentAuthorizationToken;
    return result.documentAuthorized &&
        result.overallStatus == EligibilityStatus.eligible &&
        !result.studentDeclared &&
        token != null &&
        token.trim().isNotEmpty;
  }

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

  Future<bool> analyzeTranscriptPdf({
    required Uint8List bytes,
    required String filename,
  }) async {
    if (bytes.isEmpty) {
      _transcriptErrorMessage = 'Seçilen PDF dosyası boş görünüyor.';
      _notify();
      return false;
    }
    if (bytes.length > maxTranscriptBytes) {
      _transcriptErrorMessage = 'PDF dosyası en fazla 5 MB olabilir.';
      _notify();
      return false;
    }

    _isAnalyzingTranscript = true;
    _transcriptErrorMessage = null;
    _notify();

    try {
      final analyzed = await _apiService.analyzeTranscript(
        bytes: bytes,
        filename: filename,
      );
      _uploadedFileName = analyzed.fileName;
      _sourceFormat = analyzed.sourceFormat;
      _parsedSnapshot = analyzed.parserSnapshot;
      _rawParserSnapshotJson = analyzed.rawParserSnapshotJson;
      _confirmedSnapshot = analyzed.parserSnapshot;
      _transcriptAnalysisToken = analyzed.transcriptAnalysisToken;
      _lowConfidenceFields = analyzed.lowConfidenceFields;
      _transcriptWarnings = analyzed.warnings;
      _studentConfirmed = false;
      _assumeInProgressPassed = false;
      _eligibilityResult = null;
      return true;
    } on PublicApiException catch (err) {
      _transcriptErrorMessage = _mapTranscriptError(err);
      return false;
    } on TimeoutException {
      _transcriptErrorMessage =
          'Transkript analizi zaman aşımına uğradı. Lütfen tekrar deneyin.';
      return false;
    } catch (_) {
      _transcriptErrorMessage =
          'Sunucuya ulaşılamadı (${_apiService.baseUrl}). Bağlantınızı kontrol edip tekrar deneyin.';
      return false;
    } finally {
      _isAnalyzingTranscript = false;
      _notify();
    }
  }

  String _mapTranscriptError(PublicApiException err) {
    if (err.statusCode == 413 || err.code == 'FILE_TOO_LARGE') {
      return 'PDF dosyası en fazla 5 MB olabilir.';
    }
    if (err.statusCode == 415) {
      return 'Yalnızca e-Devlet veya OBİSİS metin katmanlı dijital PDF kabul edilir. Taranmış/fotoğraf PDF yüklemeyin.';
    }
    if (err.statusCode == 422) {
      final validation = err.validationErrorMessages;
      if (validation.isNotEmpty) {
        return 'Transkript doğrulanamadı: ${validation.join(', ')}';
      }
      return err.message;
    }
    if (err.statusCode == 401) {
      return 'Transkript analiz jetonunun süresi doldu. Lütfen PDF dosyanızı yeniden yükleyin.';
    }
    return err.message;
  }

  Future<EligibilityResultModel?> evaluateCurrentEligibility() async {
    final rawParser = _rawParserSnapshotJson;
    final confirmed = _confirmedSnapshot;
    final token = _transcriptAnalysisToken;
    if (rawParser == null || confirmed == null || token == null || token.isEmpty) {
      _transcriptErrorMessage =
          'Önce dijital transkript PDF dosyanızı yükleyip analiz edin.';
      _notify();
      return null;
    }

    _isEvaluatingEligibility = true;
    _transcriptErrorMessage = null;
    _notify();

    try {
      final result = await _apiService.evaluateEligibility(
        parserSnapshotJson: rawParser,
        confirmedSnapshot: confirmed,
        transcriptAnalysisToken: token,
        studentConfirmed: _studentConfirmed,
        assumeInProgressPassed: _assumeInProgressPassed,
      );
      _eligibilityResult = result;
      if (result.eligiblePeriodIds.isNotEmpty) {
        _selectedPeriodId = result.eligiblePeriodIds.first;
      }
      return result;
    } on PublicApiException catch (err) {
      _transcriptErrorMessage = _mapTranscriptError(err);
      return null;
    } on TimeoutException {
      _transcriptErrorMessage =
          'Uygunluk değerlendirmesi zaman aşımına uğradı. Lütfen tekrar deneyin.';
      return null;
    } catch (_) {
      _transcriptErrorMessage =
          'Uygunluk servisine ulaşılamadı (${_apiService.baseUrl}).';
      return null;
    } finally {
      _isEvaluatingEligibility = false;
      _notify();
    }
  }

  Future<TemplateDownloadOutcome> downloadOfficialTemplate(
    DocumentTemplateOption template,
  ) async {
    final fallbackUrl = _apiService.templateDownloadUri(template.id).toString();
    try {
      final downloaded = await _apiService.downloadPublicTemplate(template);
      final saveResult = await saveFileBytes(
        bytes: downloaded.bytes,
        filename: downloaded.filename,
        contentType: downloaded.contentType,
      );
      final sizeLabel = _formatBytes(downloaded.bytes.length);
      final locationHint =
          saveResult.saved && saveResult.locationLabel != null
              ? ' (${saveResult.locationLabel} · $sizeLabel)'
              : ' ($sizeLabel)';
      return TemplateDownloadOutcome(
        succeeded: true,
        savedToDevice: saveResult.saved,
        fromBackend: true,
        filename: downloaded.filename,
        byteLength: downloaded.bytes.length,
        downloadUrl: downloaded.downloadUrl,
        contentType: downloaded.contentType,
        savedFilePath: saveResult.filePath,
        savedLocationLabel: saveResult.locationLabel,
        message: saveResult.saved
            ? '${downloaded.filename} cihaza kaydedildi$locationHint.'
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

  Future<TemplateDownloadOutcome> generateAndDownloadDocument({
    required DocumentTemplateOption template,
    required String outputExtension,
    required Map<String, dynamic> payload,
    String? authorizationToken,
  }) async {
    final fallbackFilename = '${template.templateKey}.$outputExtension';
    final fallbackContentType = outputExtension == 'pdf'
        ? 'application/pdf'
        : 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
    final generateUrl = '${_apiService.baseUrl}/api/v1/documents/generate';
    final effectiveToken =
        (authorizationToken ?? documentAuthorizationToken ?? '').trim();

    if (effectiveToken.isEmpty) {
      return TemplateDownloadOutcome(
        succeeded: false,
        savedToDevice: false,
        fromBackend: false,
        filename: fallbackFilename,
        byteLength: 0,
        downloadUrl: generateUrl,
        contentType: fallbackContentType,
        errorCode: 'DOCUMENT_AUTHORIZATION_INVALID',
        requiresReEvaluation: true,
        message:
            'Değerlendirme süreniz doldu veya belge yetki jetonu bulunmuyor. Lütfen transkriptinizi yeniden doğrulayın.',
      );
    }

    try {
      final generated = await _apiService.generateDocument(
        payload: payload,
        fallbackFilename: fallbackFilename,
        fallbackContentType: fallbackContentType,
        authorizationToken: effectiveToken,
      );
      final saveResult = await saveFileBytes(
        bytes: generated.bytes,
        filename: generated.filename,
        contentType: generated.contentType,
      );
      final sizeLabel = _formatBytes(generated.bytes.length);
      final locationHint =
          saveResult.saved && saveResult.locationLabel != null
              ? ' (${saveResult.locationLabel} · $sizeLabel)'
              : ' ($sizeLabel)';
      return TemplateDownloadOutcome(
        succeeded: true,
        savedToDevice: saveResult.saved,
        fromBackend: true,
        filename: generated.filename,
        byteLength: generated.bytes.length,
        downloadUrl: generated.downloadUrl,
        contentType: generated.contentType,
        savedFilePath: saveResult.filePath,
        savedLocationLabel: saveResult.locationLabel,
        message: saveResult.saved
            ? '${generated.filename} üretildi ve cihaza kaydedildi$locationHint.'
            : '${generated.filename} sunucudan üretildi ($sizeLabel).',
      );
    } on PublicApiException catch (err) {
      return _mapGenerateErrorOutcome(
        err: err,
        fallbackFilename: fallbackFilename,
        fallbackContentType: fallbackContentType,
        generateUrl: generateUrl,
      );
    } on TimeoutException {
      return TemplateDownloadOutcome(
        succeeded: false,
        savedToDevice: false,
        fromBackend: false,
        filename: fallbackFilename,
        byteLength: 0,
        downloadUrl: generateUrl,
        contentType: fallbackContentType,
        errorCode: 'TIMEOUT',
        message:
            'Belge üretimi zaman aşımına uğradı. Lütfen tekrar deneyin veya DOCX çıktısını seçin.',
      );
    } catch (_) {
      return TemplateDownloadOutcome(
        succeeded: false,
        savedToDevice: false,
        fromBackend: false,
        filename: fallbackFilename,
        byteLength: 0,
        downloadUrl: generateUrl,
        contentType: fallbackContentType,
        message:
            'Canlı belge sunucusuna ulaşılamadı (${_apiService.baseUrl}). İsterseniz boş şablonu Resmî Katalog sekmesinden indirebilirsiniz.',
      );
    }
  }

  TemplateDownloadOutcome _mapGenerateErrorOutcome({
    required PublicApiException err,
    required String fallbackFilename,
    required String fallbackContentType,
    required String generateUrl,
  }) {
    final code = err.code ?? 'HTTP_${err.statusCode}';
    String message;
    var requiresReEvaluation = false;

    if (code == 'DOCUMENT_AUTHORIZATION_INVALID' || err.statusCode == 401) {
      requiresReEvaluation = true;
      message =
          'Değerlendirme süreniz doldu, lütfen transkriptinizi yeniden doğrulayın.';
    } else if (code == 'DOCUMENT_NOT_AUTHORIZED') {
      message =
          'Bu değerlendirme sonucuyla otomatik resmî belge üretilemez; lütfen Bölüm Staj Komisyonuna danışın.';
    } else if (code == 'PERIOD_NOT_AUTHORIZED') {
      message =
          'Seçilen staj dönemi için yetkilendirme bulunmuyor. Lütfen uygun bir dönem seçin veya yeniden değerlendirin.';
    } else if (code == 'RULE_VERSION_CHANGED' || err.statusCode == 409) {
      requiresReEvaluation = true;
      message =
          'Staj kuralları güncellendi, lütfen uygunluğunuzu yeniden hesaplayın.';
    } else if (err.statusCode == 422) {
      final details = err.validationErrorMessages;
      message = details.isNotEmpty
          ? 'Form alanlarını kontrol edin: ${details.join(' · ')}'
          : err.message;
    } else {
      message = err.message;
    }

    return TemplateDownloadOutcome(
      succeeded: false,
      savedToDevice: false,
      fromBackend: true,
      filename: fallbackFilename,
      byteLength: 0,
      downloadUrl: generateUrl,
      contentType: fallbackContentType,
      errorCode: code,
      requiresReEvaluation: requiresReEvaluation,
      message: message,
    );
  }

  Future<bool> shareDownloadedOutcome(TemplateDownloadOutcome outcome) async {
    final path = outcome.savedFilePath;
    if (path == null || path.isEmpty) {
      return false;
    }
    return shareSavedFile(
      filePath: path,
      filename: outcome.filename,
      contentType: outcome.contentType,
    );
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

  void clearTranscriptError() {
    if (_transcriptErrorMessage == null) return;
    _transcriptErrorMessage = null;
    _notify();
  }

  void resetTranscriptFlow() {
    _uploadedFileName = null;
    _sourceFormat = TranscriptSourceFormat.unknown;
    _parsedSnapshot = null;
    _rawParserSnapshotJson = null;
    _confirmedSnapshot = null;
    _transcriptAnalysisToken = null;
    _lowConfidenceFields = const [];
    _transcriptWarnings = const [];
    _transcriptErrorMessage = null;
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

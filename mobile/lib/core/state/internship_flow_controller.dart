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
    this.cancelled = false,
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
  final bool cancelled;
}

/// Uygulama genelindeki sekmeler, uygunluk durumu, canlı takvim/kural/şablon verileri,
/// asistan sohbet geçmişi ve belge form taslağını yalnızca bellekte (RAM) yönetir.
class InternshipFlowController extends ChangeNotifier {
  InternshipFlowController({
    PublicApiService? apiService,
    DateTime Function()? clock,
  })  : _apiService = apiService ?? PublicApiService(),
        _ownsApiService = apiService == null,
        _clock = clock ?? DateTime.now;

  static const int maxTranscriptBytes = 5 * 1024 * 1024;

  static const AssistantMessageModel _welcomeMessage = AssistantMessageModel(
    id: 'welcome',
    isUser: false,
    status: AssistantStatus.answered,
    text:
        'Merhaba! Ben Erciyes Staj Mevzuatı Asistanıyım. Resmî yönerge, komisyon esasları ve sık sorulan sorulara dayalı sorularınızı yanıtlayabilirim.',
  );

  final PublicApiService _apiService;
  final bool _ownsApiService;
  final DateTime Function() _clock;
  bool _disposed = false;

  int _tabIndex = 2; // Ortadaki Ana Sayfa varsayılan açılır.
  int _assistantSegmentIndex = 0; // 0: Asistan, 1: Kural Matrisi

  // Yalnızca bellekte tutulan transkript ve belge yetkilendirme oturumu.
  String? _uploadedFileName;
  TranscriptSourceFormat _sourceFormat = TranscriptSourceFormat.unknown;
  TranscriptSnapshotModel? _parsedSnapshot;
  Map<String, dynamic>? _rawParserSnapshotJson;
  TranscriptSnapshotModel? _confirmedSnapshot;
  String? _transcriptAnalysisToken;
  DateTime? _transcriptTokenExpiresAt;
  DateTime? _documentTokenExpiresAt;
  bool _documentAuthorizationExpired = false;
  bool _documentRulesChanged = false;
  Timer? _documentTokenExpiryTimer;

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
  final DocumentFormDraft documentFormDraft = DocumentFormDraft();

  List<AcademicPeriodModel> _academicPeriods = List<AcademicPeriodModel>.from(
    ErciyesMockData.academicPeriods,
  );
  List<CalendarHolidayModel> _calendarDays = List<CalendarHolidayModel>.from(
    ErciyesMockData.officialHolidays2027,
  );
  List<DocumentTemplateOption> _documentTemplates = _sortTemplates(
    ErciyesMockData.documentTemplates,
  );
  ActiveRuleSetModel? _activeRuleSet;

  bool _isSyncingCalendar = false;
  bool _isSyncingTemplates = false;
  bool _isSyncingRules = false;
  bool _calendarSyncedFromBackend = false;
  bool _templatesSyncedFromBackend = false;
  bool _rulesSyncedFromBackend = false;
  bool _hasAttemptedPublicSync = false;

  final List<AssistantMessageModel> _assistantMessages = [_welcomeMessage];
  bool _isAskingAssistant = false;
  int _assistantMsgSeq = 0;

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

  bool get isTranscriptTokenValid {
    final token = _transcriptAnalysisToken;
    final expiresAt = _transcriptTokenExpiresAt;
    if (token == null || token.isEmpty || expiresAt == null) return false;
    return _clock().isBefore(expiresAt);
  }

  bool get hasTranscriptSession =>
      _parsedSnapshot != null &&
      _rawParserSnapshotJson != null &&
      _transcriptAnalysisToken != null &&
      _transcriptAnalysisToken!.isNotEmpty;

  bool get studentConfirmed => _studentConfirmed;
  bool get assumeInProgressPassed => _assumeInProgressPassed;
  EligibilityResultModel? get eligibilityResult => _eligibilityResult;
  bool get documentAuthorizationExpired => _documentAuthorizationExpired;

  /// Yetki, süre dolduğu için değil kurallar güncellendiği için düştü.
  bool get documentRulesChanged => _documentRulesChanged;

  Duration? get documentAuthorizationRemaining {
    if (!isDocumentAuthorized) return null;
    final expiresAt = _documentTokenExpiresAt;
    if (expiresAt == null) return null;
    final diff = expiresAt.difference(_clock());
    if (diff.isNegative) return Duration.zero;
    return diff;
  }

  String? get documentAuthorizationToken {
    if (!isDocumentAuthorized) return null;
    return _eligibilityResult?.documentAuthorizationToken;
  }

  DateCalculationResultModel? get lastDateCalculation => _lastDateCalculation;
  String? get selectedPeriodId => _selectedPeriodId;

  List<AcademicPeriodModel> get academicPeriods =>
      List<AcademicPeriodModel>.unmodifiable(_academicPeriods);
  List<CalendarHolidayModel> get calendarDays =>
      List<CalendarHolidayModel>.unmodifiable(_calendarDays);
  List<DocumentTemplateOption> get documentTemplates =>
      List<DocumentTemplateOption>.unmodifiable(_documentTemplates);
  ActiveRuleSetModel? get activeRuleSet => _activeRuleSet;

  String? get activeRuleVersionTag {
    final tag = _activeRuleSet?.versionTag.trim();
    if (tag != null && tag.isNotEmpty) return tag;
    return null;
  }

  bool get allowSaturdayWorkday =>
      _activeRuleSet?.globalToggles.allowSaturdayWorkday ?? true;

  List<DocumentTemplateOption> get fillableTemplates =>
      _documentTemplates.where((t) => t.isFillable).toList(growable: false);

  List<DocumentTemplateOption> get staticTemplates =>
      _documentTemplates.where((t) => !t.isFillable).toList(growable: false);

  bool get isSyncingCalendar => _isSyncingCalendar;
  bool get isSyncingTemplates => _isSyncingTemplates;
  bool get isSyncingRules => _isSyncingRules;
  bool get isSyncingAny =>
      _isSyncingCalendar || _isSyncingTemplates || _isSyncingRules;
  bool get calendarSyncedFromBackend => _calendarSyncedFromBackend;
  bool get templatesSyncedFromBackend => _templatesSyncedFromBackend;
  bool get rulesSyncedFromBackend => _rulesSyncedFromBackend;
  bool get isOffline =>
      _hasAttemptedPublicSync &&
      (!_calendarSyncedFromBackend ||
          !_templatesSyncedFromBackend ||
          !_rulesSyncedFromBackend);

  List<AssistantMessageModel> get assistantMessages =>
      List<AssistantMessageModel>.unmodifiable(_assistantMessages);
  bool get isAskingAssistant => _isAskingAssistant;

  bool get isDocumentAuthorized {
    final result = _eligibilityResult;
    if (result == null || _documentAuthorizationExpired) return false;
    final token = result.documentAuthorizationToken;
    final expiresAt = _documentTokenExpiresAt;
    if (expiresAt == null || !_clock().isBefore(expiresAt)) return false;
    return result.documentAuthorized &&
        result.overallStatus == EligibilityStatus.eligible &&
        !result.studentDeclared &&
        token != null &&
        token.trim().isNotEmpty;
  }

  AcademicPeriodModel? findAcademicPeriodById(String? periodId) {
    if (periodId == null || periodId.isEmpty) return null;
    for (final p in _academicPeriods) {
      if (p.id == periodId) return p;
    }
    return null;
  }

  void _syncAcademicYearForPeriod(String? periodId) {
    final period = findAcademicPeriodById(periodId);
    if (period != null) {
      documentFormDraft.academicYear = period.academicYear;
    }
  }

  void _cancelExpiryTimer() {
    _documentTokenExpiryTimer?.cancel();
    _documentTokenExpiryTimer = null;
  }

  void _scheduleExpiryTimer(int ttlSeconds) {
    _cancelExpiryTimer();
    if (ttlSeconds <= 0) {
      invalidateDocumentAuthorization(markExpired: true);
      return;
    }
    _documentTokenExpiryTimer = Timer(Duration(seconds: ttlSeconds), () {
      if (_disposed) return;
      invalidateDocumentAuthorization(markExpired: true);
    });
  }

  void invalidateDocumentAuthorization({
    bool markExpired = true,
    bool rulesChanged = false,
  }) {
    _cancelExpiryTimer();
    final hadToken = _documentTokenExpiresAt != null ||
        (_eligibilityResult?.documentAuthorizationToken?.isNotEmpty ?? false);
    _documentTokenExpiresAt = null;
    if (markExpired && hadToken) {
      _documentAuthorizationExpired = true;
      _documentRulesChanged = rulesChanged;
    }
    final current = _eligibilityResult;
    if (current != null &&
        (current.documentAuthorized ||
            current.documentAuthorizationToken != null)) {
      _eligibilityResult = EligibilityResultModel(
        ruleSetId: current.ruleSetId,
        ruleVersion: current.ruleVersion,
        overallStatus: current.overallStatus,
        activeProfile: current.activeProfile,
        activeProfileLabel: current.activeProfileLabel,
        studentConfirmed: current.studentConfirmed,
        studentDeclared: current.studentDeclared,
        modifiedFields: current.modifiedFields,
        declarationBadge: current.declarationBadge,
        documentAuthorized: false,
        documentAuthorizationToken: null,
        documentTokenExpiresInSeconds: null,
        eligiblePeriodIds: current.eligiblePeriodIds,
        periods: current.periods,
        assumptions: current.assumptions,
        warnings: current.warnings,
        informationalLimitsNote: current.informationalLimitsNote,
        commissionGuidance: current.commissionGuidance,
        documentPeriodIds: current.documentPeriodIds,
      );
    }
    _notify();
  }

  Future<bool> reEvaluateOrPromptUpload() async {
    if (isTranscriptTokenValid &&
        _rawParserSnapshotJson != null &&
        _confirmedSnapshot != null) {
      final result = await evaluateCurrentEligibility();
      return result != null;
    }
    resetTranscriptFlow();
    _tabIndex = 0;
    _notify();
    return false;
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
      final catCompare = (categoryOrder[a.category] ?? 9).compareTo(
        categoryOrder[b.category] ?? 9,
      );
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
      refreshActiveRules(),
    ]);
    _hasAttemptedPublicSync = true;
    _notify();
  }

  Future<void> refreshAcademicCalendar() async {
    if (_isSyncingCalendar) return;
    _isSyncingCalendar = true;
    _notify();
    try {
      final results = await Future.wait<dynamic>([
        _apiService.fetchAcademicPeriods(),
        _apiService.fetchCalendarDays(),
      ]);
      final periods = results[0] as List<AcademicPeriodModel>;
      final days = results[1] as List<CalendarHolidayModel>;
      if (periods.isNotEmpty) {
        _academicPeriods = periods;
        if (_selectedPeriodId != null) {
          _syncAcademicYearForPeriod(_selectedPeriodId);
        }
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

  Future<void> refreshActiveRules() async {
    if (_isSyncingRules) return;
    _isSyncingRules = true;
    _notify();
    try {
      final rules = await _apiService.fetchActiveRules();
      _activeRuleSet = rules;
      _rulesSyncedFromBackend = true;
    } catch (_) {
      _rulesSyncedFromBackend = false;
    } finally {
      _isSyncingRules = false;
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
      _cancelExpiryTimer();
      _uploadedFileName = analyzed.fileName;
      _sourceFormat = analyzed.sourceFormat;
      _parsedSnapshot = analyzed.parserSnapshot;
      _rawParserSnapshotJson = analyzed.rawParserSnapshotJson;
      _confirmedSnapshot = analyzed.parserSnapshot;
      _transcriptAnalysisToken = analyzed.transcriptAnalysisToken;
      _transcriptTokenExpiresAt = _clock().add(
        Duration(seconds: analyzed.tokenExpiresInSeconds),
      );
      _documentTokenExpiresAt = null;
      _documentAuthorizationExpired = false;
      _documentRulesChanged = false;
      _lowConfidenceFields = analyzed.lowConfidenceFields;
      _transcriptWarnings = analyzed.warnings;
      _studentConfirmed = false;
      _assumeInProgressPassed = false;
      _eligibilityResult = null;
      _lastDateCalculation = null;
      _selectedPeriodId = null;
      documentFormDraft.academicYear = '';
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
          'Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.';
      return false;
    } finally {
      _isAnalyzingTranscript = false;
      _notify();
    }
  }

  String _mapTranscriptError(PublicApiException err) {
    final code = (err.code ?? '').trim().toUpperCase();
    if (err.statusCode == 413 || code == 'FILE_TOO_LARGE') {
      return 'PDF dosyası en fazla 5 MB olabilir.';
    }
    if (code == 'NOT_A_TRANSCRIPT') {
      return 'Bu dosya transkripte benzemiyor. e-Devlet veya OBİSİS transkriptinizi yükleyin.';
    }
    if (code == 'PDF_NO_TEXT_LAYER' || code == 'SCANNED_PDF_NOT_SUPPORTED') {
      return 'Taranmış veya metin katmanı olmayan PDF dosyaları desteklenmez. e-Devlet veya OBİSİS dijital transkriptinizi yükleyin.';
    }
    if (code == 'INVALID_PDF_FILE') {
      return 'Yüklenen dosya okunamadı veya geçerli bir PDF değil.';
    }
    if (code == 'PDF_TOO_MANY_PAGES') {
      return 'PDF dosyası sayfa sınırını aşıyor. Lütfen yalnızca transkriptinizi yükleyin.';
    }
    if (code == 'PDF_PARSE_TIMEOUT' || err.statusCode == 504) {
      return 'Transkript analizi zaman aşımına uğradı. Lütfen tekrar deneyin.';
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
      return 'Transkript analiz oturumunun süresi doldu. Lütfen PDF dosyanızı yeniden yükleyin.';
    }
    return err.message;
  }

  Future<EligibilityResultModel?> evaluateCurrentEligibility() async {
    final rawParser = _rawParserSnapshotJson;
    final confirmed = _confirmedSnapshot;
    final token = _transcriptAnalysisToken;
    if (rawParser == null ||
        confirmed == null ||
        token == null ||
        token.isEmpty) {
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
      _documentAuthorizationExpired = false;
      _documentRulesChanged = false;

      final hasToken = result.documentAuthorized &&
          result.overallStatus == EligibilityStatus.eligible &&
          !result.studentDeclared &&
          result.documentAuthorizationToken != null &&
          result.documentAuthorizationToken!.trim().isNotEmpty;

      if (hasToken) {
        final ttl = result.documentTokenExpiresInSeconds ?? 600;
        _documentTokenExpiresAt = _clock().add(Duration(seconds: ttl));
        _scheduleExpiryTimer(ttl);
      } else {
        _cancelExpiryTimer();
        _documentTokenExpiresAt = null;
      }

      final periodIds = result.selectablePeriodIds;
      if (periodIds.isNotEmpty) {
        final nextPeriodId = periodIds.contains(_selectedPeriodId)
            ? _selectedPeriodId!
            : periodIds.first;
        if (_selectedPeriodId != nextPeriodId) {
          _lastDateCalculation = null;
        }
        _selectedPeriodId = nextPeriodId;
        _syncAcademicYearForPeriod(nextPeriodId);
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
          'Uygunluk servisine ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.';
      return null;
    } finally {
      _isEvaluatingEligibility = false;
      _notify();
    }
  }

  Future<DateCalculationResultModel> calculateDatesOnServer({
    required DateTime startDate,
    required int targetWorkDays,
    required int workdayMode,
    String? periodId,
  }) {
    return _apiService.calculateDates(
      startDate: startDate,
      targetWorkDays: targetWorkDays,
      workdayMode: workdayMode,
      periodId: periodId,
      applicationDate: _clock(),
    );
  }

  Future<void> askAssistant(String rawQuestion) async {
    final question = rawQuestion.trim();
    if (_isAskingAssistant || question.isEmpty) return;

    if (question.length < 2 || question.length > 1500) {
      _assistantMsgSeq++;
      _assistantMessages.add(
        AssistantMessageModel(
          id: 'err-$_assistantMsgSeq',
          isUser: false,
          status: AssistantStatus.outOfScope,
          isError: true,
          text: 'Sorunuz 2 ile 1500 karakter arasında olmalıdır.',
        ),
      );
      _notify();
      return;
    }

    _assistantMsgSeq++;
    _assistantMessages.add(
      AssistantMessageModel(
        id: 'u-$_assistantMsgSeq',
        isUser: true,
        text: question,
        status: AssistantStatus.answered,
      ),
    );
    _isAskingAssistant = true;
    _notify();

    await _executeAssistantRequest(question);
  }

  Future<void> retryAssistantMessage(String messageId) async {
    if (_isAskingAssistant) return;
    final index = _assistantMessages.indexWhere((m) => m.id == messageId);
    if (index == -1) return;
    final failed = _assistantMessages[index];
    final question = failed.failedQuestion;
    if (question == null || question.trim().isEmpty) return;

    _assistantMessages.removeAt(index);
    _isAskingAssistant = true;
    _notify();

    await _executeAssistantRequest(question);
  }

  Future<void> _executeAssistantRequest(String question) async {
    try {
      final response = await _apiService.askAssistant(question);
      _assistantMsgSeq++;
      _assistantMessages.add(
        AssistantMessageModel(
          id: 'a-$_assistantMsgSeq',
          isUser: false,
          text: response.answer,
          status: response.status,
          citations: response.citations,
          conflictDetected: response.conflictDetected,
          redirectToTranscript:
              response.status == AssistantStatus.eligibilityRedirect,
          redirectTarget: response.redirectTarget,
          piiMasked: response.piiMasked,
        ),
      );
    } on PublicApiException catch (err) {
      _assistantMsgSeq++;
      _assistantMessages.add(
        AssistantMessageModel(
          id: 'err-$_assistantMsgSeq',
          isUser: false,
          status: AssistantStatus.outOfScope,
          isError: true,
          failedQuestion: question,
          text: err.message.isNotEmpty
              ? err.message
              : 'Asistana ulaşılamadı. Lütfen tekrar deneyin.',
        ),
      );
    } on TimeoutException {
      _assistantMsgSeq++;
      _assistantMessages.add(
        AssistantMessageModel(
          id: 'err-$_assistantMsgSeq',
          isUser: false,
          status: AssistantStatus.outOfScope,
          isError: true,
          failedQuestion: question,
          text: 'Asistana ulaşılamadı (istek zaman aşımına uğradı).',
        ),
      );
    } catch (_) {
      _assistantMsgSeq++;
      _assistantMessages.add(
        AssistantMessageModel(
          id: 'err-$_assistantMsgSeq',
          isUser: false,
          status: AssistantStatus.outOfScope,
          isError: true,
          failedQuestion: question,
          text:
              'Asistana ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.',
        ),
      );
    } finally {
      _isAskingAssistant = false;
      _notify();
    }
  }

  Future<TemplateDownloadOutcome> downloadOfficialTemplate(
    DocumentTemplateOption template,
  ) async {
    try {
      final downloaded = await _apiService.downloadPublicTemplate(template);
      final saveResult = await saveFileBytes(
        bytes: downloaded.bytes,
        filename: downloaded.filename,
        contentType: downloaded.contentType,
      );
      if (saveResult.cancelled) {
        return TemplateDownloadOutcome(
          succeeded: false,
          savedToDevice: false,
          fromBackend: true,
          cancelled: true,
          filename: downloaded.filename,
          byteLength: downloaded.bytes.length,
          downloadUrl: '',
          contentType: downloaded.contentType,
          message: 'Dosya kaydetme iptal edildi.',
        );
      }
      final sizeLabel = _formatBytes(downloaded.bytes.length);
      final locationHint = saveResult.saved && saveResult.locationLabel != null
          ? ' (${saveResult.locationLabel} · $sizeLabel)'
          : ' ($sizeLabel)';
      return TemplateDownloadOutcome(
        succeeded: saveResult.saved,
        savedToDevice: saveResult.saved,
        fromBackend: true,
        filename: downloaded.filename,
        byteLength: downloaded.bytes.length,
        downloadUrl: '',
        contentType: downloaded.contentType,
        savedFilePath: saveResult.filePath,
        savedLocationLabel: saveResult.locationLabel,
        message: saveResult.saved
            ? '${downloaded.filename} cihaza kaydedildi$locationHint.'
            : 'Dosya cihaza kaydedilemedi. Depolama alanını kontrol edip tekrar deneyin.',
      );
    } on TimeoutException {
      return TemplateDownloadOutcome(
        succeeded: false,
        savedToDevice: false,
        fromBackend: false,
        filename: template.downloadFileName,
        byteLength: 0,
        downloadUrl: '',
        message: 'Şablon indirme zaman aşımına uğradı. Lütfen tekrar deneyin.',
      );
    } catch (_) {
      return TemplateDownloadOutcome(
        succeeded: false,
        savedToDevice: false,
        fromBackend: false,
        filename: template.downloadFileName,
        byteLength: 0,
        downloadUrl: '',
        message:
            'Sunucuya ulaşılamadığı için şablon indirilemedi. Bağlantınızı kontrol edip tekrar deneyin.',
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
    final effectiveToken =
        (authorizationToken ?? documentAuthorizationToken ?? '').trim();

    if (effectiveToken.isEmpty) {
      invalidateDocumentAuthorization(markExpired: true);
      return TemplateDownloadOutcome(
        succeeded: false,
        savedToDevice: false,
        fromBackend: false,
        filename: fallbackFilename,
        byteLength: 0,
        downloadUrl: '',
        contentType: fallbackContentType,
        errorCode: 'DOCUMENT_AUTHORIZATION_INVALID',
        requiresReEvaluation: true,
        message:
            'Değerlendirme süreniz doldu veya belge yetkiniz bulunmuyor. Lütfen transkriptinizi yeniden değerlendirin.',
      );
    }

    try {
      final generated = await _apiService.generateDocument(
        // Bu şablonda sorulmayan alanlar boş metin yerine hiç gönderilmez.
        payload: {...payload}..removeWhere((_, value) => value == ''),
        fallbackFilename: fallbackFilename,
        fallbackContentType: fallbackContentType,
        authorizationToken: effectiveToken,
      );
      final saveResult = await saveFileBytes(
        bytes: generated.bytes,
        filename: generated.filename,
        contentType: generated.contentType,
      );
      if (saveResult.cancelled) {
        return TemplateDownloadOutcome(
          succeeded: false,
          savedToDevice: false,
          fromBackend: true,
          cancelled: true,
          filename: generated.filename,
          byteLength: generated.bytes.length,
          downloadUrl: '',
          contentType: generated.contentType,
          message: 'Dosya kaydetme iptal edildi.',
        );
      }
      final sizeLabel = _formatBytes(generated.bytes.length);
      final locationHint = saveResult.saved && saveResult.locationLabel != null
          ? ' (${saveResult.locationLabel} · $sizeLabel)'
          : ' ($sizeLabel)';
      return TemplateDownloadOutcome(
        succeeded: saveResult.saved,
        savedToDevice: saveResult.saved,
        fromBackend: true,
        filename: generated.filename,
        byteLength: generated.bytes.length,
        downloadUrl: '',
        contentType: generated.contentType,
        savedFilePath: saveResult.filePath,
        savedLocationLabel: saveResult.locationLabel,
        message: saveResult.saved
            ? '${generated.filename} üretildi ve cihaza kaydedildi$locationHint.'
            : 'Belge üretildi ancak cihaza kaydedilemedi. Depolama alanını kontrol edip tekrar deneyin.',
      );
    } on PublicApiException catch (err) {
      return _mapGenerateErrorOutcome(
        err: err,
        fallbackFilename: fallbackFilename,
        fallbackContentType: fallbackContentType,
      );
    } on TimeoutException {
      return TemplateDownloadOutcome(
        succeeded: false,
        savedToDevice: false,
        fromBackend: false,
        filename: fallbackFilename,
        byteLength: 0,
        downloadUrl: '',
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
        downloadUrl: '',
        contentType: fallbackContentType,
        message:
            'Sunucuya ulaşılamadığı için belge üretilemedi. Bağlantınızı kontrol edip tekrar deneyin.',
      );
    }
  }

  TemplateDownloadOutcome _mapGenerateErrorOutcome({
    required PublicApiException err,
    required String fallbackFilename,
    required String fallbackContentType,
  }) {
    final code = err.code ?? 'HTTP_${err.statusCode}';
    String message;
    var requiresReEvaluation = false;

    if (code == 'DOCUMENT_AUTHORIZATION_INVALID' || err.statusCode == 401) {
      requiresReEvaluation = true;
      invalidateDocumentAuthorization(markExpired: true);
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
      invalidateDocumentAuthorization(rulesChanged: true);
      unawaited(refreshActiveRules());
      message =
          'Staj kuralları güncellendi, lütfen uygunluğunuzu yeniden hesaplayın.';
    } else if (code == 'DATES_REQUIRED') {
      message = 'Önce Takvim sekmesinden staj tarihini hesaplayın.';
    } else if (code == 'PERIOD_NOT_DEFINED') {
      message =
          'Seçilen dönemin tarihleri henüz akademik takvimde tanımlı değil; bu dönem için belge oluşturulamaz.';
    } else if (code == 'DATE_OUTSIDE_PERIOD') {
      message =
          'Seçilen staj tarihleri seçili dönemin resmî staj aralığı dışındadır. Lütfen Takvim sekmesinde tarihleri güncelleyin.';
    } else if (code == 'START_DATE_NOT_WORKDAY') {
      final expectedStart = err.details?['expected_start_date_tr'] as String?;
      message = expectedStart != null && expectedStart.isNotEmpty
          ? 'Staj başlangıç tarihi iş günü olmalıdır. Önerilen başlangıç: $expectedStart.'
          : 'Staj başlangıç tarihi hafta sonu veya resmî tatil olamaz.';
    } else if (code == 'WORK_DAYS_MISMATCH') {
      final expectedEnd = (err.details?['expected_end_date_tr'] as String?) ??
          (err.details?['expected_end_date'] as String?);
      message = expectedEnd != null && expectedEnd.isNotEmpty
          ? 'Staj bitiş tarihi veya iş günü sayısı takvim hesabıyla uyuşmuyor. Beklenen bitiş tarihi: $expectedEnd.'
          : 'Staj bitiş tarihi veya iş günü sayısı takvim hesabıyla uyuşmuyor. Lütfen Takvim sekmesinde yeniden hesaplayın.';
    } else if (code == 'SATURDAY_NOT_ALLOWED') {
      message =
          'Aktif kurallarda Cumartesi çalışması kapalı olduğu için 6 günlük düzen seçilemez.';
    } else if (err.statusCode == 503 || code == 'SERVICE_BUSY') {
      message =
          'Belge dönüştürme hizmeti şu anda yoğun. Lütfen kısa süre sonra tekrar deneyin.';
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
      downloadUrl: '',
      contentType: fallbackContentType,
      errorCode: code,
      requiresReEvaluation: requiresReEvaluation,
      message: message,
    );
  }

  Future<bool> openDownloadedOutcome(TemplateDownloadOutcome outcome) async {
    final path = outcome.savedFilePath;
    if (path == null || path.isEmpty) {
      return false;
    }
    return openSavedFile(filePath: path, contentType: outcome.contentType);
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
    _cancelExpiryTimer();
    _uploadedFileName = null;
    _sourceFormat = TranscriptSourceFormat.unknown;
    _parsedSnapshot = null;
    _rawParserSnapshotJson = null;
    _confirmedSnapshot = null;
    _transcriptAnalysisToken = null;
    _transcriptTokenExpiresAt = null;
    _documentTokenExpiresAt = null;
    _documentAuthorizationExpired = false;
    _documentRulesChanged = false;
    _lowConfidenceFields = const [];
    _transcriptWarnings = const [];
    _transcriptErrorMessage = null;
    _studentConfirmed = false;
    _assumeInProgressPassed = false;
    _eligibilityResult = null;
    _lastDateCalculation = null;
    _selectedPeriodId = null;
    documentFormDraft.academicYear = '';
    _notify();
  }

  void selectPeriodForDocument(String periodId) {
    if (_selectedPeriodId != periodId) {
      _selectedPeriodId = periodId;
      _lastDateCalculation = null;
    }
    _syncAcademicYearForPeriod(periodId);
    _notify();
  }

  void saveDateCalculation(DateCalculationResultModel result) {
    _lastDateCalculation = result;
    if (result.periodId != null && result.periodId!.isNotEmpty) {
      _selectedPeriodId = result.periodId;
      _syncAcademicYearForPeriod(result.periodId);
    }
    _notify();
  }

  @override
  void dispose() {
    _disposed = true;
    _cancelExpiryTimer();
    if (_ownsApiService) {
      _apiService.dispose();
    }
    super.dispose();
  }
}

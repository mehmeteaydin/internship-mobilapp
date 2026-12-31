import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/services/api_base_url_resolver.dart';

class PublicApiException implements Exception {
  const PublicApiException({
    required this.statusCode,
    required this.message,
    this.code,
    this.details,
    this.requestId,
  });

  final int statusCode;
  final String message;
  final String? code;
  final Map<String, dynamic>? details;
  final String? requestId;

  static const Map<String, String> _fieldLabels = {
    'student_name': 'Ad soyad',
    'student_no': 'Öğrenci no',
    'academic_year': 'Akademik yıl',
    'phone': 'Telefon',
    'email': 'E-posta',
    'address': 'İkamet adresi',
    'start_date': 'Başlangıç tarihi',
    'end_date': 'Bitiş tarihi',
    'work_days': 'İş günü sayısı',
    'company_name': 'Kurum adı',
    'company_activity_area': 'Faaliyet alanı',
    'company_phone': 'Kurum telefonu',
    'company_email': 'Kurum e-postası',
    'company_address': 'İşyeri adresi',
    'supervisor_name': 'Danışman mühendis',
    'supervisor_title': 'Danışman unvanı',
    'supervisor_phone': 'Yetkili telefonu',
    'supervisor_email': 'Yetkili e-postası',
    'prev_internship_1_days': '1. önceki staj günü',
    'prev_internship_2_days': '2. önceki staj günü',
  };

  List<String> get validationErrorMessages {
    final errors = details?['errors'];
    if (errors is! List) return const [];
    final messages = <String>[];
    for (final item in errors) {
      if (item is Map<String, dynamic>) {
        final loc = item['loc'];
        final locText = loc is List
            ? loc.where((part) => part != 'body').join('.')
            : '';
        final msg = (item['msg'] ?? '').toString().trim();
        if (msg.isEmpty) continue;
        const ownPrefix = 'Value error, ';
        final label = _fieldLabels[locText] ?? locText;
        if (msg.startsWith(ownPrefix)) {
          // Sunucunun kendi yazdığı Türkçe açıklama.
          final own = msg.substring(ownPrefix.length);
          messages.add(label.isNotEmpty ? '$label: $own' : own);
        } else {
          // Doğrulama kütüphanesinin İngilizce teknik metni öğrenciye gösterilmez.
          messages.add(
            label.isNotEmpty ? '$label eksik veya geçersiz' : 'Geçersiz bilgi',
          );
        }
      }
    }
    return messages;
  }

  @override
  String toString() =>
      'PublicApiException($statusCode${code != null ? ', $code' : ''}): $message';
}

class DownloadedDocument {
  const DownloadedDocument({
    required this.bytes,
    required this.filename,
    required this.contentType,
    required this.downloadUrl,
  });

  final Uint8List bytes;
  final String filename;
  final String contentType;
  final String downloadUrl;
}

/// Anonim öğrenci/mobil istemci için public FastAPI endpoint istemcisi.
class PublicApiService {
  PublicApiService({
    http.Client? client,
    String? baseUrl,
    this.timeout = const Duration(seconds: 10),
    this.analyzeTimeout = const Duration(seconds: 35),
    this.generateTimeout = const Duration(seconds: 60),
    this.askTimeout = const Duration(seconds: 30),
  })  : _client = client ?? http.Client(),
        _ownsClient = client == null,
        baseUrl = _normalizeBaseUrl(baseUrl ?? defaultBaseUrl);

  static const String _configuredBaseUrl = String.fromEnvironment('API_BASE_URL');

  @visibleForTesting
  static String resolveBaseUrl({
    required String configuredBaseUrl,
    required bool isReleaseMode,
  }) {
    final trimmed = configuredBaseUrl.trim();
    if (trimmed.isNotEmpty) {
      return trimmed;
    }
    if (isReleaseMode) {
      throw StateError(
        'Release derlemesinde --dart-define=API_BASE_URL zorunludur.',
      );
    }
    return resolveDefaultApiBaseUrl();
  }

  static String get defaultBaseUrl {
    return resolveBaseUrl(
      configuredBaseUrl: _configuredBaseUrl,
      isReleaseMode: kReleaseMode,
    );
  }

  final http.Client _client;
  final bool _ownsClient;
  final String baseUrl;
  final Duration timeout;
  final Duration analyzeTimeout;
  final Duration generateTimeout;
  final Duration askTimeout;

  static String _normalizeBaseUrl(String raw) {
    final trimmed = raw.trim();
    if (trimmed.endsWith('/')) {
      return trimmed.substring(0, trimmed.length - 1);
    }
    return trimmed;
  }

  Uri _buildUri(String path, [Map<String, String>? queryParameters]) {
    final parsed = Uri.parse('$baseUrl$path');
    if (queryParameters == null || queryParameters.isEmpty) {
      return parsed;
    }
    return parsed.replace(queryParameters: queryParameters);
  }

  Future<TranscriptAnalyzeResultModel> analyzeTranscript({
    required Uint8List bytes,
    required String filename,
  }) async {
    final uri = _buildUri('/api/v1/transcript/analyze');
    final request = http.MultipartRequest('POST', uri)
      ..files.add(
        http.MultipartFile.fromBytes(
          'file',
          bytes,
          filename: filename,
        ),
      );
    final streamed = await _client.send(request).timeout(analyzeTimeout);
    final response =
        await http.Response.fromStream(streamed).timeout(analyzeTimeout);
    _ensureSuccess(response);

    final decoded =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return TranscriptAnalyzeResultModel.fromJson(decoded, fileName: filename);
  }

  Future<EligibilityResultModel> evaluateEligibility({
    required Map<String, dynamic> parserSnapshotJson,
    required TranscriptSnapshotModel confirmedSnapshot,
    required String transcriptAnalysisToken,
    required bool studentConfirmed,
    bool assumeInProgressPassed = false,
    List<String>? targetPeriods,
  }) async {
    final payload = <String, dynamic>{
      'parser_snapshot': parserSnapshotJson,
      'confirmed_snapshot': confirmedSnapshot.toJson(),
      'transcript_analysis_token': transcriptAnalysisToken,
      'student_confirmed': studentConfirmed,
      'assume_in_progress_passed': assumeInProgressPassed,
      if (targetPeriods != null && targetPeriods.isNotEmpty)
        'target_periods': targetPeriods,
    };

    final response = await _client
        .post(
          _buildUri('/api/v1/eligibility/evaluate'),
          headers: const {'Content-Type': 'application/json'},
          body: jsonEncode(payload),
        )
        .timeout(timeout);
    _ensureSuccess(response);

    final decoded =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return EligibilityResultModel.fromJson(decoded);
  }

  Future<List<AcademicPeriodModel>> fetchAcademicPeriods({
    String? academicYear,
  }) async {
    final query = <String, String>{
      if (academicYear != null && academicYear.trim().isNotEmpty)
        'academic_year': academicYear.trim(),
    };
    final response = await _client
        .get(_buildUri('/api/v1/academic-periods', query))
        .timeout(timeout);
    _ensureSuccess(response);

    final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as List<dynamic>;
    return decoded
        .map((e) => AcademicPeriodModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<List<CalendarHolidayModel>> fetchCalendarDays({int? year}) async {
    final query = <String, String>{
      if (year != null) 'year': '$year',
    };
    final response = await _client
        .get(_buildUri('/api/v1/calendar-days', query))
        .timeout(timeout);
    _ensureSuccess(response);

    final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as List<dynamic>;
    return decoded
        .map((e) => CalendarHolidayModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<List<DocumentTemplateOption>> fetchPublicTemplates({
    String? templateKey,
  }) async {
    final query = <String, String>{
      if (templateKey != null && templateKey.trim().isNotEmpty)
        'template_key': templateKey.trim(),
    };
    final response = await _client
        .get(_buildUri('/api/v1/documents/templates', query))
        .timeout(timeout);
    _ensureSuccess(response);

    final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as List<dynamic>;
    return decoded.map((e) {
      final map = e as Map<String, dynamic>;
      final key = map['template_key'] as String? ?? '';
      final category = TemplateCategory.fromApiValue(map['category'] as String?);
      return DocumentTemplateOption.fromJson(
        map,
        fallbackDescription:
            ErciyesMockData.descriptionForTemplateKey(key, category),
      );
    }).toList();
  }

  Uri templateDownloadUri(String templateId) {
    return _buildUri('/api/v1/documents/templates/$templateId/download');
  }

  Future<DownloadedDocument> downloadPublicTemplate(
    DocumentTemplateOption template,
  ) async {
    final uri = templateDownloadUri(template.id);
    final response = await _client.get(uri).timeout(timeout);
    _ensureSuccess(response);

    final disposition = response.headers['content-disposition'] ?? '';
    final filename =
        _extractFilename(disposition) ?? template.downloadFileName;
    final contentType =
        response.headers['content-type'] ?? _defaultMimeFor(template);

    return DownloadedDocument(
      bytes: response.bodyBytes,
      filename: filename,
      contentType: contentType,
      downloadUrl: uri.toString(),
    );
  }

  Future<DownloadedDocument> generateDocument({
    required Map<String, dynamic> payload,
    required String fallbackFilename,
    required String fallbackContentType,
    String? authorizationToken,
  }) async {
    final uri = _buildUri('/api/v1/documents/generate');
    final headers = <String, String>{
      'Content-Type': 'application/json',
      if (authorizationToken != null && authorizationToken.trim().isNotEmpty)
        'X-Document-Authorization': authorizationToken.trim(),
    };
    final response = await _client
        .post(
          uri,
          headers: headers,
          body: jsonEncode(payload),
        )
        .timeout(generateTimeout);
    _ensureSuccess(response);

    final disposition = response.headers['content-disposition'] ?? '';
    final filename = _extractFilename(disposition) ?? fallbackFilename;
    final contentType =
        response.headers['content-type'] ?? fallbackContentType;

    return DownloadedDocument(
      bytes: response.bodyBytes,
      filename: filename,
      contentType: contentType,
      downloadUrl: uri.toString(),
    );
  }

  Future<DateCalculationResultModel> calculateDates({
    required DateTime startDate,
    required int targetWorkDays,
    int workdayMode = 5,
    String? periodId,
    DateTime? applicationDate,
  }) async {
    final payload = <String, dynamic>{
      'start_date': _formatIsoDate(startDate),
      'target_work_days': targetWorkDays,
      'workday_mode': workdayMode,
      if (periodId != null && periodId.trim().isNotEmpty)
        'period_id': periodId.trim(),
      if (applicationDate != null)
        'application_date': _formatIsoDate(applicationDate),
    };

    final response = await _client
        .post(
          _buildUri('/api/v1/documents/calculate-dates'),
          headers: const {'Content-Type': 'application/json'},
          body: jsonEncode(payload),
        )
        .timeout(timeout);
    _ensureSuccess(response);

    final decoded =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return DateCalculationResultModel.fromJson(decoded);
  }

  Future<AssistantAskResponseModel> askAssistant(String question) async {
    final trimmed = question.trim();
    if (trimmed.length < 2 || trimmed.length > 1500) {
      throw const PublicApiException(
        statusCode: 422,
        code: 'INVALID_QUESTION_LENGTH',
        message: 'Sorunuz 2 ile 1500 karakter arasında olmalıdır.',
      );
    }

    final response = await _client
        .post(
          _buildUri('/api/v1/assistant/ask'),
          headers: const {'Content-Type': 'application/json'},
          body: jsonEncode(<String, dynamic>{'question': trimmed}),
        )
        .timeout(askTimeout);
    _ensureSuccess(response);

    final decoded =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return AssistantAskResponseModel.fromJson(decoded);
  }

  Future<ActiveRuleSetModel> fetchActiveRules() async {
    final response = await _client
        .get(_buildUri('/api/v1/rules/active'))
        .timeout(timeout);
    _ensureSuccess(response);

    final decoded =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return ActiveRuleSetModel.fromJson(decoded);
  }

  void _ensureSuccess(http.Response response) {
    if (response.statusCode >= 200 && response.statusCode < 300) {
      return;
    }
    String message = 'İstek başarısız oldu (HTTP ${response.statusCode}).';
    String? code;
    Map<String, dynamic>? details;
    String? requestId = response.headers['x-request-id'];
    try {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      if (decoded is Map<String, dynamic>) {
        final detail = decoded['detail'];
        if (detail is Map<String, dynamic>) {
          message = detail['message'] as String? ?? message;
          code = detail['code'] as String?;
          if (detail['details'] is Map<String, dynamic>) {
            details = detail['details'] as Map<String, dynamic>;
          }
          requestId = detail['request_id'] as String? ?? requestId;
        } else {
          message = decoded['message'] as String? ?? message;
          code = decoded['code'] as String?;
          if (decoded['details'] is Map<String, dynamic>) {
            details = decoded['details'] as Map<String, dynamic>;
          }
          requestId = decoded['request_id'] as String? ?? requestId;
        }
      }
    } catch (_) {
      // Keep default error message for non-JSON responses.
    }
    throw PublicApiException(
      statusCode: response.statusCode,
      message: message,
      code: code,
      details: details,
      requestId: requestId,
    );
  }

  static String? _extractFilename(String contentDisposition) {
    if (contentDisposition.isEmpty) return null;
    final quoted = RegExp(r'filename="([^"]+)"', caseSensitive: false)
        .firstMatch(contentDisposition);
    if (quoted != null) return quoted.group(1);
    final unquoted = RegExp(r'filename=([^;\s]+)', caseSensitive: false)
        .firstMatch(contentDisposition);
    return unquoted?.group(1);
  }

  static String _defaultMimeFor(DocumentTemplateOption template) {
    if (template.fileFormat == TemplateFileFormat.pdf) {
      return 'application/pdf';
    }
    return 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
  }

  static String _formatIsoDate(DateTime date) {
    final y = date.year.toString().padLeft(4, '0');
    final m = date.month.toString().padLeft(2, '0');
    final d = date.day.toString().padLeft(2, '0');
    return '$y-$m-$d';
  }

  void dispose() {
    if (_ownsClient) {
      _client.close();
    }
  }
}

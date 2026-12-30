import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:staj_yardimcisi/app/navigation/app_shell.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/services/file_download_helper.dart';
import 'package:staj_yardimcisi/core/services/file_download_helper_io.dart';
import 'package:staj_yardimcisi/core/services/public_api_service.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_theme.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/features/assistant/widgets/rules_matrix_view.dart';
import 'package:staj_yardimcisi/features/calendar/calendar_screen.dart';
import 'package:staj_yardimcisi/features/documents/documents_screen.dart';
import 'package:staj_yardimcisi/features/documents/widgets/authorization_status_banner.dart';
import 'package:staj_yardimcisi/features/documents/widgets/template_selector_carousel.dart';
import 'package:staj_yardimcisi/features/transcript/widgets/snapshot_confirmation_card.dart';

http.Response _jsonResponse(Object body, [int statusCode = 200]) {
  return http.Response.bytes(
    utf8.encode(jsonEncode(body)),
    statusCode,
    headers: const {'content-type': 'application/json; charset=utf-8'},
  );
}

Map<String, dynamic> _sampleActiveRulesJson({
  bool allowSaturday = false,
  List<Map<String, dynamic>> periodOverrides = const [],
}) {
  return <String, dynamic>{
    'id': 'rs-live-1',
    'version_tag': '2026.2',
    'academic_year': '2026-2027',
    'status': 'PUBLISHED',
    'lock_version': 1,
    'effective_from': '2026-09-01',
    'effective_until': null,
    'created_by': 'komisyon@erciyes.edu.tr',
    'approved_by': 'baskan@erciyes.edu.tr',
    'created_at': '2026-09-01T10:00:00Z',
    'config_json': {
      'schema_version': '3.1',
      'global_toggles': {
        'isg1_validity_academic_years': 2,
        'exclude_public_holidays': true,
        'allow_saturday_workday': allowSaturday,
        'count_half_day_public_holidays_as_full_workday': true,
      },
      'period_overrides': periodOverrides,
    },
    'standard_matrix': [
      {
        'profile_id': 'ISG2',
        'profile_label': 'İSG-1 + İSG-2 Tam Profili',
        'overall_status': 'ELIGIBLE',
        'periods': [
          {
            'period_id': 'Y3_SUM',
            'status': 'ELIGIBLE',
            'max_count_info': 2,
            'reason': 'Uygun yaz stajı dönemi.',
            'overridden_by': null,
          },
        ],
      },
    ],
  };
}

Map<String, dynamic> _sampleCalculateDatesJson({
  String startDate = '2027-06-21',
  String endDate = '2027-07-19',
  int targetWorkDays = 20,
  int workdayMode = 5,
  String periodId = 'Y3_SUM',
  List<String> warnings = const [],
}) {
  return <String, dynamic>{
    'start_date': startDate,
    'effective_start_date': startDate,
    'end_date': endDate,
    'target_work_days': targetWorkDays,
    'counted_work_days': targetWorkDays,
    'calendar_days_span': 29,
    'workday_mode_requested': workdayMode,
    'saturday_counted': workdayMode == 6,
    'excluded_holidays': <Map<String, dynamic>>[],
    'half_day_holidays': <Map<String, dynamic>>[],
    'period_id': periodId,
    'outside_official_window': false,
    'warnings': warnings,
  };
}

void main() {
  testWidgets(
    'AppShell renders Erciyes header, hides announcements, and switches tabs',
    (WidgetTester tester) async {
      final mockClient = MockClient((http.Request request) async {
        if (request.url.path == '/api/v1/academic-periods') {
          return _jsonResponse([
            {
              'id': 'Y3_SUM',
              'academic_year': '2026-2027',
              'academic_year_index': 3,
              'period_type': 'SUM',
              'start_date': '2027-06-14',
              'end_date': '2027-09-10',
              'internship_start_date': '2027-06-21',
              'internship_end_date': '2027-09-04',
            },
          ]);
        }
        if (request.url.path == '/api/v1/calendar-days') {
          return _jsonResponse(<Map<String, dynamic>>[]);
        }
        if (request.url.path == '/api/v1/documents/templates') {
          return _jsonResponse(<Map<String, dynamic>>[]);
        }
        if (request.url.path == '/api/v1/rules/active') {
          return _jsonResponse(_sampleActiveRulesJson());
        }
        if (request.url.path == '/api/v1/documents/calculate-dates') {
          return _jsonResponse(_sampleCalculateDatesJson());
        }
        return http.Response('Not found', 404);
      });
      final api = PublicApiService(
        client: mockClient,
        baseUrl: 'http://localhost:8000',
      );
      final controller = InternshipFlowController(apiService: api);
      addTearDown(() {
        controller.dispose();
        api.dispose();
      });

      await tester.pumpWidget(
        MaterialApp(
          theme: ErciyesTheme.light(),
          home: AppShell(controller: controller),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('ERCİYES ÜNİVERSİTESİ'), findsOneWidget);
      expect(find.text('Genel Duyurular'), findsNothing);
      expect(find.text('Öğrenci Duyuruları'), findsNothing);
      expect(find.text('Staj Süreci'), findsOneWidget);

      await tester.tap(find.text('Transkript'));
      await tester.pumpAndSettle();
      expect(find.text('Dijital Transkript PDF Yükle'), findsOneWidget);

      await tester.tap(find.text('Takvim'));
      await tester.pumpAndSettle();
      expect(find.text('Staj İş Günü Hesaplayıcı'), findsOneWidget);

      await tester.tap(find.text('Asistan'));
      await tester.pumpAndSettle();
      expect(find.text('Kural Matrisi (2026.2)'), findsOneWidget);

      await tester.tap(find.text('Kural Matrisi (2026.2)'));
      await tester.pumpAndSettle();
      expect(find.text('Standart Profil Matrisi (2026.2)'), findsOneWidget);
    },
  );

  group('PublicApiService contracts & release guard', () {
    test(
      'resolveBaseUrl throws StateError in release mode without API_BASE_URL',
      () {
        expect(
          () => PublicApiService.resolveBaseUrl(
            configuredBaseUrl: '',
            isReleaseMode: true,
          ),
          throwsStateError,
        );
        expect(
          PublicApiService.resolveBaseUrl(
            configuredBaseUrl: 'https://staj.erciyes.edu.tr',
            isReleaseMode: true,
          ),
          'https://staj.erciyes.edu.tr',
        );
      },
    );

    test(
        'fetches academic periods, calendar days, templates, active rules and downloads file',
        () async {
      final requestedPaths = <String>[];
      final mockClient = MockClient((http.Request request) async {
        requestedPaths.add(request.url.path);
        if (request.url.path == '/api/v1/academic-periods') {
          return _jsonResponse([
            {
              'id': 'Y2_SUM',
              'academic_year': '2026-2027',
              'academic_year_index': 2,
              'period_type': 'SUM',
              'start_date': '2027-06-14',
              'end_date': '2027-09-10',
              'internship_start_date': '2027-06-21',
              'internship_end_date': '2027-09-04',
            },
          ]);
        }
        if (request.url.path == '/api/v1/calendar-days') {
          return _jsonResponse([
            {
              'id': 'cal-2027-03-08',
              'date': '2027-03-08',
              'name': 'Ramazan Bayramı Arifesi',
              'day_type': 'RELIGIOUS_HOLIDAY',
              'is_half_day': true,
              'is_workday_override': true,
              'source': 'Resmî Staj Takvimi',
            },
          ]);
        }
        if (request.url.path == '/api/v1/documents/templates') {
          return _jsonResponse([
            {
              'id': 'tpl-erciyes-control-v31',
              'template_key': 'erciyes_control_form',
              'name': 'Erciyes Staj Başvuru Kontrol Formu',
              'version': '3.1.0',
              'file_path': 'assets/templates/staj_basvuru_kontrol_formu.pdf',
              'checksum': 'sha256:abc',
              'placeholders_json': ['student_name', 'student_no'],
              'is_active': true,
              'uploaded_by': 'komisyon@erciyes.edu.tr',
              'created_at': '2026-12-14T20:00:00Z',
              'updated_at': '2026-12-14T20:00:00Z',
              'archived_at': null,
              'file_format': 'pdf',
              'is_fillable': true,
              'supports_pdf_overlay': true,
              'category': 'application_form',
            },
            {
              'id': 'tpl-erciyes-report-guide-v10',
              'template_key': 'erciyes_report_writing_guide',
              'name': 'Staj Raporu Yazım Kılavuzu',
              'version': '1.0.0',
              'file_path':
                  'assets/templates/erciyes/staj_raporu_yazim_kilavuzu.pdf',
              'checksum': 'sha256:def',
              'placeholders_json': <String>[],
              'is_active': true,
              'uploaded_by': 'komisyon@erciyes.edu.tr',
              'created_at': '2026-12-14T20:00:00Z',
              'updated_at': '2026-12-14T20:00:00Z',
              'archived_at': null,
              'file_format': 'pdf',
              'is_fillable': false,
              'supports_pdf_overlay': false,
              'category': 'guide',
            },
          ]);
        }
        if (request.url.path == '/api/v1/rules/active') {
          return _jsonResponse(_sampleActiveRulesJson(allowSaturday: false));
        }
        if (request.url.path ==
            '/api/v1/documents/templates/tpl-erciyes-report-guide-v10/download') {
          return http.Response.bytes(
            utf8.encode('%PDF-1.4\nMock'),
            200,
            headers: const {
              'content-type': 'application/pdf',
              'content-disposition':
                  'attachment; filename="staj_raporu_yazim_kilavuzu.pdf"',
            },
          );
        }
        return http.Response('Not found', 404);
      });

      final api = PublicApiService(
        client: mockClient,
        baseUrl: 'http://localhost:8000',
      );
      addTearDown(api.dispose);

      final periods = await api.fetchAcademicPeriods();
      expect(periods, hasLength(1));
      expect(periods.first.id, 'Y2_SUM');

      final days = await api.fetchCalendarDays();
      expect(days, hasLength(1));
      expect(days.first.name, 'Ramazan Bayramı Arifesi');
      expect(days.first.countsAsWorkday, isTrue);

      final templates = await api.fetchPublicTemplates();
      expect(templates, hasLength(2));
      expect(templates[0].supportsPdfOverlay, isTrue);
      expect(templates[1].category, TemplateCategory.guide);

      final rules = await api.fetchActiveRules();
      expect(rules.versionTag, '2026.2');
      expect(rules.globalToggles.allowSaturdayWorkday, isFalse);
      expect(rules.standardMatrix, hasLength(1));
      expect(rules.standardMatrix.first.periods.first.periodId, 'Y3_SUM');

      final downloaded = await api.downloadPublicTemplate(templates[1]);
      expect(downloaded.filename, 'staj_raporu_yazim_kilavuzu.pdf');

      expect(requestedPaths, [
        '/api/v1/academic-periods',
        '/api/v1/calendar-days',
        '/api/v1/documents/templates',
        '/api/v1/rules/active',
        '/api/v1/documents/templates/tpl-erciyes-report-guide-v10/download',
      ]);
    });

    test(
      'askAssistant parses response and never falls back to mock on error',
      () async {
        var fail = false;
        final mockClient = MockClient((http.Request request) async {
          expect(request.url.path, '/api/v1/assistant/ask');
          if (fail) {
            return http.Response('Server Error', 500);
          }
          return _jsonResponse({
            'status': 'ANSWERED',
            'answer': 'Başvuru evrakları 10 iş günü önce teslim edilir.',
            'citations': [
              {
                'source_id': 'src-1',
                'source_title': 'Staj Yönergesi',
                'article_no': 'Madde 7',
                'source_url': 'https://ym.erciyes.edu.tr/staj',
                'priority': 1,
                'source_version': '2026.1',
              },
            ],
            'conflict_detected': false,
            'redirect_target': null,
            'pii_masked': true,
          });
        });

        final api = PublicApiService(
          client: mockClient,
          baseUrl: 'http://localhost:8000',
        );
        final controller = InternshipFlowController(apiService: api);
        addTearDown(() {
          controller.dispose();
          api.dispose();
        });

        await controller.askAssistant('Evraklar kaç gün önce teslim edilir?');
        expect(controller.assistantMessages.last.text, contains('10 iş günü'));
        expect(controller.assistantMessages.last.piiMasked, isTrue);
        expect(controller.assistantMessages.last.citations, hasLength(1));

        fail = true;
        await controller.askAssistant('Cumartesi sayılır mı?');
        final errorMsg = controller.assistantMessages.last;
        expect(errorMsg.isError, isTrue);
        expect(errorMsg.citations, isEmpty);
        expect(errorMsg.failedQuestion, 'Cumartesi sayılır mı?');

        fail = false;
        await controller.retryAssistantMessage(errorMsg.id);
        expect(controller.assistantMessages.last.isError, isFalse);
        expect(controller.assistantMessages.last.text, contains('10 iş günü'));
      },
    );
  });

  group('Updated Calendar, Documents, Rules & Overflow checks', () {
    testWidgets(
      'CalendarScreen uses server calculate-dates and scrolls to all 9 periods',
      (WidgetTester tester) async {
        final mockClient = MockClient((http.Request request) async {
          if (request.url.path == '/api/v1/documents/calculate-dates') {
            return _jsonResponse(
              _sampleCalculateDatesJson(warnings: ['Test uyarısı']),
            );
          }
          return _jsonResponse(<Map<String, dynamic>>[]);
        });
        final api = PublicApiService(
          client: mockClient,
          baseUrl: 'http://localhost:8000',
        );
        final controller = InternshipFlowController(apiService: api);
        addTearDown(() {
          controller.dispose();
          api.dispose();
        });

        await tester.pumpWidget(
          MaterialApp(
            theme: ErciyesTheme.light(),
            home: Scaffold(body: CalendarScreen(controller: controller)),
          ),
        );
        await tester.pumpAndSettle();

        await tester.scrollUntilVisible(find.text('Staj Pencereleri (9)'), 250);
        expect(find.text('Staj Pencereleri (9)'), findsOneWidget);

        final holidayCard = find.textContaining(
          'Resmî Tatil ve Takvim Günleri (8)',
        );
        await tester.scrollUntilVisible(holidayCard, 250);
        await tester.tap(holidayCard);
        await tester.pumpAndSettle();

        await tester.scrollUntilVisible(
          find.text('Ramazan Bayramı Arifesi'),
          150,
        );
        expect(find.text('Ramazan Bayramı Arifesi'), findsOneWidget);
      },
    );

    testWidgets(
      'DocumentsScreen supports fillable forms, default false checkboxes and 15-template catalog when online',
      (WidgetTester tester) async {
        final mockClient = MockClient((http.Request request) async {
          if (request.url.path == '/api/v1/documents/templates') {
            return _jsonResponse(<Map<String, dynamic>>[]);
          }
          if (request.url.path.endsWith('/download')) {
            return http.Response.bytes(
              utf8.encode('%PDF-1.4\nOfficial'),
              200,
              headers: const {
                'content-type': 'application/pdf',
                'content-disposition':
                    'attachment; filename="staj_yurtdisi_dilekce.pdf"',
              },
            );
          }
          return _jsonResponse(<Map<String, dynamic>>[]);
        });
        final api = PublicApiService(
          client: mockClient,
          baseUrl: 'http://localhost:8000',
        );
        final controller = InternshipFlowController(apiService: api);
        addTearDown(() {
          controller.dispose();
          api.dispose();
        });

        expect(controller.documentFormDraft.docsCompleted, isFalse);
        expect(controller.documentFormDraft.companyAgreement, isFalse);
        expect(controller.documentFormDraft.engineerPresent, isFalse);

        await controller.refreshDocumentTemplates();

        await tester.pumpWidget(
          MaterialApp(
            theme: ErciyesTheme.light(),
            home: Scaffold(
              body: AnimatedBuilder(
                animation: controller,
                builder: (_, __) => DocumentsScreen(controller: controller),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Form Üret (2)'), findsOneWidget);
        expect(find.text('Resmî Katalog (15)'), findsOneWidget);
        expect(find.text('Önce staj tarihini hesaplayın.'), findsOneWidget);

        await tester.tap(find.text('Resmî Katalog (15)'));
        await tester.pumpAndSettle();

        expect(find.text('Resmî Erciyes Şablon Kataloğu (15)'), findsOneWidget);
        expect(find.text('Dilekçe (2)'), findsOneWidget);
        await tester.tap(find.text('Dilekçe (2)'));
        await tester.pumpAndSettle();

        await tester.tap(find.text('İndir (PDF)').first);
        await tester.pumpAndSettle();

        // Test ortamında kayıt eklentisi yok: başarı gibi gösterilmemeli.
        expect(find.textContaining('kaydedilemedi'), findsWidgets);
      },
    );

    testWidgets(
      'TemplateSelectorCarousel has no overflow at 360dp and 1.3x text scale',
      (WidgetTester tester) async {
        final controller = InternshipFlowController();
        addTearDown(controller.dispose);

        await tester.pumpWidget(
          MediaQuery(
            data: const MediaQueryData(
              size: Size(360, 800),
              textScaler: TextScaler.linear(1.3),
            ),
            child: MaterialApp(
              theme: ErciyesTheme.light(),
              home: Scaffold(
                body: TemplateSelectorCarousel(
                  templates: controller.fillableTemplates,
                  selectedTemplateKey: 'erciyes_mandatory_internship_form',
                  onSelect: (_) {},
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
      },
    );

    testWidgets(
      'RulesMatrixView hides override card when period_overrides is empty',
      (WidgetTester tester) async {
        final mockClient = MockClient((http.Request request) async {
          return _jsonResponse(
            _sampleActiveRulesJson(periodOverrides: const []),
          );
        });
        final api = PublicApiService(
          client: mockClient,
          baseUrl: 'http://localhost:8000',
        );
        final controller = InternshipFlowController(apiService: api);
        addTearDown(() {
          controller.dispose();
          api.dispose();
        });

        await controller.refreshActiveRules();

        await tester.pumpWidget(
          MaterialApp(
            theme: ErciyesTheme.light(),
            home: Scaffold(
              body: SingleChildScrollView(
                child: RulesMatrixView(controller: controller),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Standart Profil Matrisi (2026.2)'), findsOneWidget);
        expect(find.textContaining('Aktif İstisna'), findsNothing);
      },
    );

    testWidgets(
      'SnapshotConfirmationCard shows full grades and missing grade warning',
      (WidgetTester tester) async {
        const snapshot = TranscriptSnapshotModel(
          currentClassYear: 3,
          classYearConfidence: ConfidenceLevel.high,
          isg1: CourseSnapshotModel(
            detected: true,
            courseCode: 'YZ 108',
            grade: null,
            confidence: ConfidenceLevel.low,
          ),
          isg2: CourseSnapshotModel(
            detected: false,
            confidence: ConfidenceLevel.high,
          ),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: ErciyesTheme.light(),
            home: Scaffold(
              body: SingleChildScrollView(
                child: SnapshotConfirmationCard(
                  fileName: 'test.pdf',
                  sourceFormat: TranscriptSourceFormat.obs,
                  parsed: snapshot,
                  confirmed: snapshot,
                  lowConfidenceFields: const [
                    'current_class_year',
                    'isg1.grade',
                  ],
                  studentConfirmed: true,
                  assumeInProgressPassed: false,
                  onUpdateSnapshot: (_) {},
                  onToggleStudentConfirmed: (_) {},
                  onToggleAssumeInProgress: (_) {},
                  onEvaluate: () {},
                  onReset: () {},
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(
          find.textContaining('Transkriptte okunan not: Not okunamadı'),
          findsOneWidget,
        );
        expect(find.text('Devam ediyor'), findsWidgets);
        expect(find.textContaining('Sınıf düzeyi'), findsOneWidget);
        expect(find.textContaining('İSG-1 notu'), findsOneWidget);
      },
    );
  });

  group('Token expiry, T-03 errors & offline banner', () {
    test('fake clock expiry invalidates document authorization', () async {
      var now = DateTime(2026, 12, 30, 12, 0, 0);
      final mockClient = MockClient((http.Request request) async {
        if (request.url.path == '/api/v1/transcript/analyze') {
          return _jsonResponse({
            'source_format': 'OBS',
            'parser_snapshot': {
              'current_class_year': 3,
              'class_year_confidence': 'HIGH',
              'isg1': {'detected': true, 'grade': 'AA', 'confidence': 'HIGH'},
              'isg2': {'detected': true, 'grade': 'BA', 'confidence': 'HIGH'},
              'only_internship_remaining': false,
            },
            'analysis_hash': 'sha256:test',
            'transcript_analysis_token': 'ta-tok',
            'token_expires_in_seconds': 900,
            'requires_student_confirmation': true,
            'low_confidence_fields': <String>[],
            'warnings': <String>[],
          });
        }
        if (request.url.path == '/api/v1/eligibility/evaluate') {
          return _jsonResponse({
            'rule_set_id': 'rs-1',
            'rule_version': '2026.2',
            'overall_status': 'ELIGIBLE',
            'active_profile': 'ISG2',
            'student_confirmed': true,
            'student_declared': false,
            'modified_fields': <String>[],
            'declaration_badge': null,
            'document_authorized': true,
            'document_authorization_token': 'doc-tok',
            'document_token_expires_in_seconds': 60,
            'eligible_period_ids': ['Y3_SUM'],
            'periods': <Map<String, dynamic>>[],
            'assumptions': <String>[],
            'warnings': <String>[],
            'informational_limits_note': 'Not',
            'commission_guidance': null,
          });
        }
        return http.Response('Not found', 404);
      });

      final api = PublicApiService(
        client: mockClient,
        baseUrl: 'http://localhost:8000',
      );
      final controller = InternshipFlowController(
        apiService: api,
        clock: () => now,
      );
      addTearDown(() {
        controller.dispose();
        api.dispose();
      });

      final analyzed = await controller.analyzeTranscriptPdf(
        bytes: Uint8List.fromList(utf8.encode('%PDF-1.4\n')),
        filename: 't.pdf',
      );
      expect(analyzed, isTrue);

      controller.setStudentConfirmed(true);
      await controller.evaluateCurrentEligibility();
      expect(controller.isDocumentAuthorized, isTrue);
      expect(controller.documentAuthorizationToken, 'doc-tok');

      now = now.add(const Duration(seconds: 61));
      expect(controller.isDocumentAuthorized, isFalse);
      expect(controller.documentAuthorizationToken, isNull);
    });

    test(
      'documents use only document_period_ids and 409 reports rule change',
      () async {
        final mockClient = MockClient((http.Request request) async {
          switch (request.url.path) {
            case '/api/v1/transcript/analyze':
              return _jsonResponse({
                'source_format': 'OBS',
                'parser_snapshot': {'current_class_year': 4},
                'analysis_hash': 'h',
                'transcript_analysis_token': 'ta-tok',
                'token_expires_in_seconds': 900,
              });
            case '/api/v1/eligibility/evaluate':
              return _jsonResponse({
                'rule_version': '2026.2',
                'overall_status': 'ELIGIBLE',
                'active_profile': 'ISG2',
                'student_confirmed': true,
                'document_authorized': true,
                'document_authorization_token': 'doc-tok',
                'document_token_expires_in_seconds': 600,
                'eligible_period_ids': ['Y4_SEM', 'Y4_SUM', 'Y5_SEM'],
                'document_period_ids': ['Y4_SUM'],
              });
            case '/api/v1/documents/generate':
              return _jsonResponse({
                'code': 'RULE_VERSION_CHANGED',
                'message': 'x',
              }, 409);
            case '/api/v1/rules/active':
              return _jsonResponse(_sampleActiveRulesJson());
          }
          return http.Response('Not found', 404);
        });
        final api = PublicApiService(
          client: mockClient,
          baseUrl: 'http://localhost:8000',
        );
        final controller = InternshipFlowController(apiService: api);
        addTearDown(() {
          controller.dispose();
          api.dispose();
        });

        await controller.analyzeTranscriptPdf(
          bytes: Uint8List.fromList(utf8.encode('%PDF-1.4\n')),
          filename: 't.pdf',
        );
        final result = await controller.evaluateCurrentEligibility();
        expect(result!.selectablePeriodIds, ['Y4_SUM']);
        expect(controller.selectedPeriodId, 'Y4_SUM');

        final outcome = await controller.generateAndDownloadDocument(
          template: controller.fillableTemplates.first,
          outputExtension: 'pdf',
          payload: const {'period_id': 'Y4_SUM'},
        );
        expect(outcome.errorCode, 'RULE_VERSION_CHANGED');
        expect(controller.documentAuthorizationExpired, isTrue);
        expect(controller.documentRulesChanged, isTrue);
        expect(controller.eligibilityResult!.documentPeriodIds, ['Y4_SUM']);
      },
    );

    testWidgets('banner separates rule change from expiry', (tester) async {
      Future<void> pump({required bool rulesChanged}) => tester.pumpWidget(
            MaterialApp(
              theme: ErciyesTheme.light(),
              home: Scaffold(
                body: AuthorizationStatusBanner(
                  eligibilityResult: null,
                  isExpired: true,
                  isRulesChanged: rulesChanged,
                  onGoToTranscript: () {},
                ),
              ),
            ),
          );
      await pump(rulesChanged: false);
      expect(find.text('Yetki Süresi Doldu'), findsOneWidget);
      await pump(rulesChanged: true);
      expect(find.text('Staj Kuralları Güncellendi'), findsOneWidget);
      expect(find.text('Yetki Süresi Doldu'), findsNothing);
    });

    testWidgets('generate opens collapsed sections with missing fields', (
      tester,
    ) async {
      final api = PublicApiService(
        client: MockClient((_) async => http.Response('', 404)),
        baseUrl: 'http://localhost:8000',
      );
      final controller = InternshipFlowController(apiService: api);
      addTearDown(() {
        controller.dispose();
        api.dispose();
      });
      await tester.pumpWidget(
        MaterialApp(
          theme: ErciyesTheme.light(),
          home: Scaffold(body: DocumentsScreen(controller: controller)),
        ),
      );
      await tester.pumpAndSettle();
      final cards = tester
          .stateList<SmoothExpandableCardState>(
            find.byType(SmoothExpandableCard, skipOffstage: false),
          )
          .toList();
      final company = cards.last;
      expect(company.isExpanded, isFalse);
      final form = tester.state<DocumentsScreenState>(
        find.byType(DocumentsScreen),
      );
      form.validateAndReveal();
      await tester.pumpAndSettle();
      expect(company.isExpanded, isTrue);
    });

    test('omits blank fields and hides technical validation text', () async {
      Map<String, dynamic>? sent;
      final api = PublicApiService(
        client: MockClient((http.Request request) async {
          sent = jsonDecode(request.body) as Map<String, dynamic>;
          return _jsonResponse({
            'code': 'VALIDATION_ERROR',
            'message': 'İstek verisi doğrulanamadı.',
            'details': {
              'errors': [
                {
                  'loc': ['body', 'phone'],
                  'msg': 'String should have at least 5 characters',
                },
              ],
            },
          }, 422);
        }),
        baseUrl: 'http://localhost:8000',
      );
      final controller = InternshipFlowController(apiService: api);
      addTearDown(() {
        controller.dispose();
        api.dispose();
      });
      final outcome = await controller.generateAndDownloadDocument(
        template: controller.fillableTemplates.first,
        outputExtension: 'pdf',
        payload: const {
          'student_name': 'Test',
          'company_name': '',
          'checklist_docs_completed': false,
        },
        authorizationToken: 'tok',
      );
      expect(sent, containsPair('checklist_docs_completed', false));
      expect(sent, isNot(contains('company_name')));
      expect(
        outcome.message,
        'Form alanlarını kontrol edin: Telefon eksik veya geçersiz',
      );
    });

    test('period codes are shown as readable names', () {
      expect(periodDisplayName('Y3_SUM'), '3. Sınıf Yaz');
      expect(periodDisplayName('Y2_SEM'), '2. Sınıf Sömestr');
      expect(periodDisplayName('özel'), 'özel');
    });

    test('maps NOT_A_TRANSCRIPT and all T-03 generate error codes', () async {
      var codeToReturn = 'NOT_A_TRANSCRIPT';
      Map<String, dynamic>? detailsToReturn;

      final mockClient = MockClient((http.Request request) async {
        return _jsonResponse({
          'code': codeToReturn,
          'message': 'Hata',
          if (detailsToReturn != null) 'details': detailsToReturn,
          'request_id': 'req-1',
        }, 422);
      });

      final api = PublicApiService(
        client: mockClient,
        baseUrl: 'http://localhost:8000',
      );
      final controller = InternshipFlowController(apiService: api);
      addTearDown(() {
        controller.dispose();
        api.dispose();
      });

      await controller.analyzeTranscriptPdf(
        bytes: Uint8List.fromList(utf8.encode('%PDF-1.4\n')),
        filename: 'fatura.pdf',
      );
      expect(
        controller.transcriptErrorMessage,
        'Bu dosya transkripte benzemiyor. e-Devlet veya OBİSİS transkriptinizi yükleyin.',
      );

      final tpl = controller.fillableTemplates.first;
      final expectedCases = <String, String>{
        'DATES_REQUIRED': 'tarihini hesaplayın',
        'DATE_OUTSIDE_PERIOD': 'aralığı dışındadır',
        'START_DATE_NOT_WORKDAY': '22.06.2027',
        'WORK_DAYS_MISMATCH': '19.07.2027',
        'SATURDAY_NOT_ALLOWED': 'Cumartesi',
      };

      for (final entry in expectedCases.entries) {
        codeToReturn = entry.key;
        detailsToReturn = entry.key == 'START_DATE_NOT_WORKDAY'
            ? {'expected_start_date_tr': '22.06.2027'}
            : (entry.key == 'WORK_DAYS_MISMATCH'
                ? {'expected_end_date_tr': '19.07.2027'}
                : null);

        final outcome = await controller.generateAndDownloadDocument(
          template: tpl,
          outputExtension: 'pdf',
          payload: const {'period_id': 'Y3_SUM'},
          authorizationToken: 'tok',
        );
        expect(outcome.succeeded, isFalse);
        expect(outcome.errorCode, entry.key);
        expect(outcome.message, contains(entry.value));
      }
    });

    testWidgets('AppShell shows offline banner when public sync fails', (
      WidgetTester tester,
    ) async {
      final mockClient = MockClient(
        (http.Request request) async => http.Response('Offline', 503),
      );
      final api = PublicApiService(
        client: mockClient,
        baseUrl: 'http://localhost:8000',
      );
      final controller = InternshipFlowController(apiService: api);
      addTearDown(() {
        controller.dispose();
        api.dispose();
      });

      await tester.pumpWidget(
        MaterialApp(
          theme: ErciyesTheme.light(),
          home: AppShell(controller: controller),
        ),
      );
      await tester.pumpAndSettle();

      expect(
        find.text('Çevrimdışı: bilgiler güncel olmayabilir'),
        findsOneWidget,
      );
    });
  });

  group('Mobile file download helpers', () {
    test(
      'sanitizeDownloadFilename removes path separators and leading dots',
      () {
        expect(
          sanitizeDownloadFilename('../../gizli/staj\\formu.pdf'),
          '____gizli_staj_formu.pdf',
        );
        expect(sanitizeDownloadFilename('..'), 'staj_belgesi.bin');
        expect(
          sanitizeDownloadFilename('erciyes_control_form_v3.1.0.pdf'),
          'erciyes_control_form_v3.1.0.pdf',
        );
      },
    );

    test(
      'saveFileBytesToDirectory writes bytes and deduplicates colliding names',
      () async {
        final tempDir = await Directory.systemTemp.createTemp(
          'staj_download_test_',
        );
        addTearDown(() async {
          if (await tempDir.exists()) {
            await tempDir.delete(recursive: true);
          }
        });

        final first = await saveFileBytesToDirectory(
          directory: tempDir,
          locationLabel: 'Test İndirilenler',
          bytes: Uint8List.fromList(<int>[1, 2, 3, 4]),
          filename: 'test.pdf',
        );
        expect(first.saved, isTrue);
        expect(File(first.filePath!).readAsBytesSync(), [1, 2, 3, 4]);

        final second = await saveFileBytesToDirectory(
          directory: tempDir,
          locationLabel: 'Test İndirilenler',
          bytes: Uint8List.fromList(<int>[5, 6, 7]),
          filename: 'test.pdf',
        );
        expect(second.saved, isTrue);
        expect(second.filePath, endsWith('test_1.pdf'));
      },
    );
  });
}

import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:staj_yardimcisi/app/app.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/services/file_download_helper.dart';
import 'package:staj_yardimcisi/core/services/file_download_helper_io.dart';
import 'package:staj_yardimcisi/core/services/public_api_service.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_theme.dart';
import 'package:staj_yardimcisi/features/calendar/calendar_screen.dart';
import 'package:staj_yardimcisi/features/documents/documents_screen.dart';

void main() {
  testWidgets(
      'StajYardimcisiApp renders Erciyes header and switches tabs smoothly',
      (WidgetTester tester) async {
    await tester.pumpWidget(const StajYardimcisiApp());
    await tester.pumpAndSettle();

    expect(find.text('ERCİYES ÜNİVERSİTESİ'), findsOneWidget);
    expect(find.text('Genel Duyurular'), findsOneWidget);
    expect(find.text('Öğrenci Duyuruları'), findsOneWidget);

    await tester.tap(find.text('Öğrenci Duyuruları'));
    await tester.pumpAndSettle();
    expect(
      find.textContaining('10 İş Günü Önceden Teslim'),
      findsOneWidget,
    );

    await tester.tap(find.text('Transkript'));
    await tester.pumpAndSettle();
    expect(find.text('Dijital Transkript PDF Yükle'), findsOneWidget);

    await tester.tap(find.text('Takvim'));
    await tester.pumpAndSettle();
    expect(find.text('Staj İş Günü Hesaplayıcı'), findsOneWidget);

    await tester.tap(find.text('Asistan'));
    await tester.pumpAndSettle();
    expect(find.text('Kural Matrisi (v3.1)'), findsOneWidget);

    await tester.tap(find.text('Kural Matrisi (v3.1)'));
    await tester.pumpAndSettle();
    expect(find.text('Standart Profil Matrisi (v3.1.0)'), findsOneWidget);
  });

  group('PublicApiService & Workday rules', () {
    test('fetches academic periods, calendar days, templates and downloads file',
        () async {
      final requestedPaths = <String>[];
      final mockClient = MockClient((http.Request request) async {
        requestedPaths.add(request.url.path);
        if (request.url.path == '/api/v1/academic-periods') {
          final body = jsonEncode([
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
          return http.Response.bytes(
            utf8.encode(body),
            200,
            headers: const {'content-type': 'application/json; charset=utf-8'},
          );
        }
        if (request.url.path == '/api/v1/calendar-days') {
          final body = jsonEncode([
            {
              'id': 'cal-2027-03-08',
              'date': '2027-03-08',
              'name': 'Ramazan Bayramı Arifesi',
              'day_type': 'RELIGIOUS_HOLIDAY',
              'is_half_day': true,
              'is_workday_override': true,
              'source': 'Komisyon Kararı 2026/03',
            },
          ]);
          return http.Response.bytes(
            utf8.encode(body),
            200,
            headers: const {'content-type': 'application/json; charset=utf-8'},
          );
        }
        if (request.url.path == '/api/v1/documents/templates') {
          final body = jsonEncode([
            {
              'id': 'tpl-erciyes-control-v31',
              'template_key': 'erciyes_control_form',
              'name': 'Erciyes Staj Başvuru Kontrol Formu',
              'version': '3.1.0',
              'file_path': 'assets/templates/staj_basvuru_kontrol_formu.pdf',
              'checksum': 'sha256:abc',
              'placeholders_json': ['student_name', 'student_no'],
              'is_active': true,
              'uploaded_by': 'komisyon.admin@univ.edu.tr',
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
              'placeholders_json': [],
              'is_active': true,
              'uploaded_by': 'komisyon.admin@univ.edu.tr',
              'created_at': '2026-12-14T20:00:00Z',
              'updated_at': '2026-12-14T20:00:00Z',
              'archived_at': null,
              'file_format': 'pdf',
              'is_fillable': false,
              'supports_pdf_overlay': false,
              'category': 'guide',
            },
          ]);
          return http.Response.bytes(
            utf8.encode(body),
            200,
            headers: const {'content-type': 'application/json; charset=utf-8'},
          );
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
      expect(periods.first.periodType, PeriodType.sum);

      final days = await api.fetchCalendarDays();
      expect(days, hasLength(1));
      expect(days.first.name, 'Ramazan Bayramı Arifesi');
      expect(days.first.dayType, DayType.religiousHoliday);
      expect(days.first.isWorkdayOverride, isTrue);
      expect(days.first.countsAsWorkday, isTrue);

      final templates = await api.fetchPublicTemplates();
      expect(templates, hasLength(2));
      expect(templates[0].supportsPdfOverlay, isTrue);
      expect(templates[0].isFillable, isTrue);
      expect(templates[0].fileFormat, TemplateFileFormat.pdf);
      expect(templates[1].category, TemplateCategory.guide);
      expect(templates[1].isFillable, isFalse);

      final downloaded = await api.downloadPublicTemplate(templates[1]);
      expect(downloaded.filename, 'staj_raporu_yazim_kilavuzu.pdf');
      expect(downloaded.contentType, 'application/pdf');
      expect(downloaded.bytes, isNotEmpty);

      expect(requestedPaths, [
        '/api/v1/academic-periods',
        '/api/v1/calendar-days',
        '/api/v1/documents/templates',
        '/api/v1/documents/templates/tpl-erciyes-report-guide-v10/download',
      ]);
    });

    test('calculateWorkdays counts isWorkdayOverride days as workdays', () {
      final result = ErciyesMockData.calculateWorkdays(
        startDate: DateTime(2027, 3, 8),
        targetWorkDays: 5,
        workdayMode: 5,
      );

      expect(result.effectiveStartDate, DateTime(2027, 3, 8));
      expect(result.endDate, DateTime(2027, 3, 12));
      expect(result.countedWorkDays, 5);
      expect(result.halfDayHolidays, hasLength(1));
      expect(result.halfDayHolidays.first.name, 'Ramazan Bayramı Arifesi');
      expect(result.halfDayHolidays.first.countedAsWorkday, isTrue);
    });
  });

  group('Updated Calendar and Documents screens', () {
    testWidgets(
        'CalendarScreen lists all 9 periods and 2027 Ramazan Bayramı Arifesi',
        (WidgetTester tester) async {
      final controller = InternshipFlowController();
      addTearDown(controller.dispose);

      await tester.pumpWidget(
        MaterialApp(
          theme: ErciyesTheme.light(),
          home: Scaffold(
            body: CalendarScreen(controller: controller),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Staj Pencereleri (9)'), findsOneWidget);

      final holidayCard =
          find.textContaining('Resmî Tatil ve Takvim Günleri (8)');
      await tester.scrollUntilVisible(holidayCard, 250);
      await tester.tap(holidayCard);
      await tester.pumpAndSettle();

      await tester.scrollUntilVisible(
        find.text('Ramazan Bayramı Arifesi'),
        150,
      );
      expect(find.text('Ramazan Bayramı Arifesi'), findsOneWidget);
    });

    testWidgets(
        'DocumentsScreen supports fillable forms and anonymous 15-template catalog',
        (WidgetTester tester) async {
      final mockClient = MockClient((http.Request request) async {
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
        return http.Response('[]', 200);
      });
      final api = PublicApiService(client: mockClient);
      final controller = InternshipFlowController(apiService: api);
      addTearDown(() {
        controller.dispose();
        api.dispose();
      });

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
      expect(
        find.text('Erciyes Zorunlu Staj Formu (Resmî Şablon)'),
        findsOneWidget,
      );
      expect(
        find.text('Erciyes Staj Başvuru Kontrol Formu'),
        findsOneWidget,
      );

      await tester.tap(find.text('Resmî Katalog (15)'));
      await tester.pumpAndSettle();

      expect(find.text('Resmî Erciyes Şablon Kataloğu (15)'), findsOneWidget);
      expect(find.text('Dilekçe (2)'), findsOneWidget);
      expect(find.text('Yazım Kılavuzu (1)'), findsOneWidget);
      expect(find.text('Rapor (TR) (5)'), findsOneWidget);
      expect(find.text('Rapor (EN) (5)'), findsOneWidget);

      await tester.tap(find.text('Dilekçe (2)'));
      await tester.pumpAndSettle();

      expect(find.text('Yurtdışı Staj Dilekçesi'), findsOneWidget);
      expect(find.text('Staj Muafiyet Dilekçesi'), findsOneWidget);

      await tester.tap(find.text('İndir (PDF)').first);
      await tester.pumpAndSettle();

      expect(
        find.textContaining('staj_yurtdisi_dilekce.pdf'),
        findsOneWidget,
      );
    });
  });

  group('Mobile file download & generateDocument', () {
    test('sanitizeDownloadFilename removes path separators and leading dots',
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
    });

    test('PublicApiService.generateDocument posts JSON and headers', () async {
      late http.Request capturedRequest;
      final mockClient = MockClient((http.Request request) async {
        capturedRequest = request;
        return http.Response.bytes(
          utf8.encode('%PDF-1.4\nGenerated'),
          200,
          headers: const {
            'content-type': 'application/pdf',
            'content-disposition':
                'attachment; filename="erciyes_zorunlu_1030520145.pdf"',
          },
        );
      });

      final api = PublicApiService(
        client: mockClient,
        baseUrl: 'http://localhost:8000',
      );
      addTearDown(api.dispose);

      final doc = await api.generateDocument(
        payload: const {
          'period_id': 'Y3_SUM',
          'template_key': 'erciyes_mandatory_internship_form',
          'output_format': 'pdf',
        },
        fallbackFilename: 'fallback.pdf',
        fallbackContentType: 'application/pdf',
        authorizationToken: 'hmac-token-123',
      );

      expect(capturedRequest.method, 'POST');
      expect(capturedRequest.url.path, '/api/v1/documents/generate');
      expect(
        capturedRequest.headers['X-Document-Authorization'],
        'hmac-token-123',
      );
      expect(doc.filename, 'erciyes_zorunlu_1030520145.pdf');
      expect(doc.contentType, 'application/pdf');
      expect(doc.bytes, isNotEmpty);
    });

    test(
        'saveFileBytesToDirectory writes bytes and deduplicates colliding names',
        () async {
      final tempDir =
          await Directory.systemTemp.createTemp('staj_download_test_');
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
      expect(first.filePath, isNotNull);
      expect(first.locationLabel, 'Test İndirilenler');
      expect(File(first.filePath!).readAsBytesSync(), [1, 2, 3, 4]);

      final second = await saveFileBytesToDirectory(
        directory: tempDir,
        locationLabel: 'Test İndirilenler',
        bytes: Uint8List.fromList(<int>[5, 6, 7]),
        filename: 'test.pdf',
      );
      expect(second.saved, isTrue);
      expect(second.filePath, endsWith('test_1.pdf'));
      expect(File(second.filePath!).readAsBytesSync(), [5, 6, 7]);
    });
  });
}

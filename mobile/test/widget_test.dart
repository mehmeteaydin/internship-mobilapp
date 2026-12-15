import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:staj_yardimcisi/app/app.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/services/public_api_service.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_theme.dart';
import 'package:staj_yardimcisi/features/calendar/calendar_screen.dart';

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
    test('fetches academic periods and calendar days from public endpoints',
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

      expect(requestedPaths, [
        '/api/v1/academic-periods',
        '/api/v1/calendar-days',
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
}

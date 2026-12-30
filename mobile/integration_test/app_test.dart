import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:staj_yardimcisi/app/app.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('smoke test: app launches and navigates across all tabs',
      (WidgetTester tester) async {
    await tester.pumpWidget(const StajYardimcisiApp());
    await tester.pumpAndSettle();

    expect(find.text('ERCİYES ÜNİVERSİTESİ'), findsOneWidget);
    expect(find.text('Staj Süreci'), findsOneWidget);

    await tester.tap(find.text('Transkript'));
    await tester.pumpAndSettle();
    expect(find.text('Dijital Transkript PDF Yükle'), findsOneWidget);

    await tester.tap(find.text('Takvim'));
    await tester.pumpAndSettle();
    expect(find.text('Staj İş Günü Hesaplayıcı'), findsOneWidget);

    await tester.tap(find.text('Belgeler'));
    await tester.pumpAndSettle();
    expect(find.text('Resmî Katalog (15)'), findsOneWidget);

    await tester.tap(find.text('Asistan'));
    await tester.pumpAndSettle();
    expect(find.text('Staj Asistanı'), findsOneWidget);

    expect(tester.takeException(), isNull);
    expect(find.byType(Scaffold), findsWidgets);
  });
}

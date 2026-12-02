import 'package:flutter_test/flutter_test.dart';
import 'package:staj_yardimcisi/app/app.dart';

void main() {
  testWidgets('StajYardimcisiApp renders Erciyes header and switches tabs smoothly',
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
}

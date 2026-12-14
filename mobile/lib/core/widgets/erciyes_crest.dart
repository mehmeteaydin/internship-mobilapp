import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';

/// ReferansUI üst çubuğundaki Erciyes Üniversitesi vektörel arması.
class ErciyesCrest extends StatelessWidget {
  const ErciyesCrest({super.key, this.size = 40});

  final double size;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: size,
      height: size,
      child: CustomPaint(painter: _ErciyesCrestPainter()),
    );
  }
}

class _ErciyesCrestPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height * 0.48);
    final outerRadius = size.width * 0.40;

    // Dış kırmızı halka
    final crimsonRing = Paint()
      ..color = ErciyesColors.crestCrimson
      ..style = PaintingStyle.stroke
      ..strokeWidth = size.width * 0.085;
    canvas.drawCircle(center, outerRadius, crimsonRing);

    // İç beyaz zemin
    final innerFill = Paint()..color = ErciyesColors.surface;
    canvas.drawCircle(center, outerRadius - size.width * 0.04, innerFill);

    // Mavi gökyüzü yarım küresi
    final skyPaint = Paint()..color = ErciyesColors.crestBlue;
    canvas.drawCircle(center, outerRadius * 0.72, skyPaint);

    // Erciyes Dağı zirve silueti
    final mountainPath = Path()
      ..moveTo(center.dx - outerRadius * 0.62, center.dy + outerRadius * 0.36)
      ..lineTo(center.dx - outerRadius * 0.14, center.dy - outerRadius * 0.44)
      ..lineTo(center.dx + outerRadius * 0.08, center.dy - outerRadius * 0.18)
      ..lineTo(center.dx + outerRadius * 0.24, center.dy - outerRadius * 0.34)
      ..lineTo(center.dx + outerRadius * 0.62, center.dy + outerRadius * 0.36)
      ..close();
    canvas.drawPath(mountainPath, Paint()..color = ErciyesColors.surface);

    // Karlı zirve vurgusu
    final peakPath = Path()
      ..moveTo(center.dx - outerRadius * 0.14, center.dy - outerRadius * 0.44)
      ..lineTo(center.dx - outerRadius * 0.29, center.dy - outerRadius * 0.16)
      ..lineTo(center.dx - outerRadius * 0.06, center.dy - outerRadius * 0.14)
      ..lineTo(center.dx + outerRadius * 0.08, center.dy - outerRadius * 0.18)
      ..close();
    canvas.drawPath(
      peakPath,
      Paint()..color = const Color(0xFFDCE8F9),
    );

    // Alt lacivert kurdele şeridi
    final ribbonRect = RRect.fromRectAndRadius(
      Rect.fromCenter(
        center: Offset(size.width / 2, size.height * 0.84),
        width: size.width * 0.84,
        height: size.height * 0.20,
      ),
      Radius.circular(size.width * 0.08),
    );
    canvas.drawRRect(ribbonRect, Paint()..color = ErciyesColors.navyDeep);

    // Kurdele iç ince çizgi
    final ribbonHighlight = Paint()
      ..color = const Color(0x66FFFFFF)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1;
    canvas.drawRRect(ribbonRect.deflate(1.2), ribbonHighlight);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// ReferansUI'daki hero kartları için kurumsal mavi katmanlı dalga arka planı.
class ErciyesWaveBannerPainter extends CustomPainter {
  const ErciyesWaveBannerPainter({
    this.baseColor = ErciyesColors.navyDeep,
    this.accentColor = ErciyesColors.crestBlue,
  });

  final Color baseColor;
  final Color accentColor;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    final bgPaint = Paint()
      ..shader = LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [baseColor, accentColor],
      ).createShader(rect);
    canvas.drawRect(rect, bgPaint);

    // Sağ üstte Erciyes zirvesi silueti
    final peakPath = Path()
      ..moveTo(size.width * 0.54, size.height)
      ..lineTo(size.width * 0.78, size.height * 0.28)
      ..lineTo(size.width * 0.88, size.height * 0.48)
      ..lineTo(size.width * 0.96, size.height * 0.36)
      ..lineTo(size.width * 1.05, size.height)
      ..close();
    canvas.drawPath(
      peakPath,
      Paint()..color = const Color(0x1EFFFFFF),
    );

    // Üst dalga katmanı
    final wave1 = Path()
      ..moveTo(0, size.height * 0.74)
      ..quadraticBezierTo(
        size.width * 0.30,
        size.height * 0.58,
        size.width * 0.62,
        size.height * 0.78,
      )
      ..quadraticBezierTo(
        size.width * 0.84,
        size.height * 0.90,
        size.width,
        size.height * 0.72,
      )
      ..lineTo(size.width, size.height)
      ..lineTo(0, size.height)
      ..close();
    canvas.drawPath(wave1, Paint()..color = const Color(0x24FFFFFF));

    // Alt ince dalga şeridi
    final wave2 = Path()
      ..moveTo(0, size.height * 0.86)
      ..quadraticBezierTo(
        size.width * 0.38,
        size.height * 0.96,
        size.width * 0.74,
        size.height * 0.84,
      )
      ..quadraticBezierTo(
        size.width * 0.90,
        size.height * 0.79,
        size.width,
        size.height * 0.86,
      )
      ..lineTo(size.width, size.height)
      ..lineTo(0, size.height)
      ..close();
    canvas.drawPath(wave2, Paint()..color = const Color(0x330B182E));
  }

  @override
  bool shouldRepaint(covariant ErciyesWaveBannerPainter oldDelegate) {
    return oldDelegate.baseColor != baseColor || oldDelegate.accentColor != accentColor;
  }
}

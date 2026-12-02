import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';

/// ReferansUI alt gezinme çubuğu: koyu Erciyes laciverti + ortada yüzen daire Ana Sayfa butonu.
class ErciyesBottomNavBar extends StatelessWidget {
  const ErciyesBottomNavBar({
    super.key,
    required this.selectedIndex,
    required this.onSelect,
  });

  final int selectedIndex;
  final ValueChanged<int> onSelect;

  static const double _barHeight = 68;
  static const double _centerButtonSize = 62;

  @override
  Widget build(BuildContext context) {
    final bottomInset = MediaQuery.of(context).padding.bottom;
    final totalHeight = _barHeight + bottomInset + 22;

    return SizedBox(
      height: totalHeight,
      child: Stack(
        clipBehavior: Clip.none,
        alignment: Alignment.bottomCenter,
        children: [
          // Çentikli lacivert arka plan
          Positioned(
            left: 0,
            right: 0,
            bottom: 0,
            height: _barHeight + bottomInset,
            child: CustomPaint(
              painter: _NotchedNavPainter(),
              child: Padding(
                padding: EdgeInsets.only(bottom: bottomInset),
                child: Row(
                  children: [
                    Expanded(
                      child: _NavBarItem(
                        icon: Icons.fact_check_outlined,
                        activeIcon: Icons.fact_check_rounded,
                        label: 'Transkript',
                        isSelected: selectedIndex == 0,
                        onTap: () => _triggerSelect(0),
                      ),
                    ),
                    Expanded(
                      child: _NavBarItem(
                        icon: Icons.calendar_month_outlined,
                        activeIcon: Icons.calendar_month_rounded,
                        label: 'Takvim',
                        isSelected: selectedIndex == 1,
                        onTap: () => _triggerSelect(1),
                      ),
                    ),
                    const SizedBox(width: 78),
                    Expanded(
                      child: _NavBarItem(
                        icon: Icons.description_outlined,
                        activeIcon: Icons.description_rounded,
                        label: 'Belgeler',
                        isSelected: selectedIndex == 3,
                        onTap: () => _triggerSelect(3),
                      ),
                    ),
                    Expanded(
                      child: _NavBarItem(
                        icon: Icons.forum_outlined,
                        activeIcon: Icons.forum_rounded,
                        label: 'Asistan',
                        isSelected: selectedIndex == 4,
                        onTap: () => _triggerSelect(4),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),

          // Ortadaki dairesel Ana Sayfa butonu
          Positioned(
            bottom: bottomInset + _barHeight - (_centerButtonSize * 0.56),
            child: _CenterHomeButton(
              isSelected: selectedIndex == 2,
              size: _centerButtonSize,
              onTap: () => _triggerSelect(2),
            ),
          ),
        ],
      ),
    );
  }

  void _triggerSelect(int index) {
    if (selectedIndex != index) {
      HapticFeedback.selectionClick();
    } else {
      HapticFeedback.lightImpact();
    }
    onSelect(index);
  }
}

class _NavBarItem extends StatefulWidget {
  const _NavBarItem({
    required this.icon,
    required this.activeIcon,
    required this.label,
    required this.isSelected,
    required this.onTap,
  });

  final IconData icon;
  final IconData activeIcon;
  final String label;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  State<_NavBarItem> createState() => _NavBarItemState();
}

class _NavBarItemState extends State<_NavBarItem> {
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    final activeColor = ErciyesColors.surface;
    final inactiveColor = const Color(0xFFB5C4DB);

    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTapDown: (_) => setState(() => _pressed = true),
      onTapUp: (_) => setState(() => _pressed = false),
      onTapCancel: () => setState(() => _pressed = false),
      onTap: widget.onTap,
      child: AnimatedScale(
        scale: _pressed ? 0.90 : 1.0,
        duration: _pressed ? ErciyesMotion.press : ErciyesMotion.release,
        curve: _pressed ? ErciyesMotion.standard : ErciyesMotion.springOut,
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            AnimatedContainer(
              duration: ErciyesMotion.normal,
              curve: ErciyesMotion.standard,
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: widget.isSelected
                    ? const Color(0x24FFFFFF)
                    : Colors.transparent,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(
                widget.isSelected ? widget.activeIcon : widget.icon,
                size: 22,
                color: widget.isSelected ? activeColor : inactiveColor,
              ),
            ),
            const SizedBox(height: 3),
            AnimatedDefaultTextStyle(
              duration: ErciyesMotion.fast,
              style: TextStyle(
                fontSize: 10.5,
                fontWeight: widget.isSelected ? FontWeight.w700 : FontWeight.w500,
                color: widget.isSelected ? activeColor : inactiveColor,
              ),
              child: Text(
                widget.label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _CenterHomeButton extends StatefulWidget {
  const _CenterHomeButton({
    required this.isSelected,
    required this.size,
    required this.onTap,
  });

  final bool isSelected;
  final double size;
  final VoidCallback onTap;

  @override
  State<_CenterHomeButton> createState() => _CenterHomeButtonState();
}

class _CenterHomeButtonState extends State<_CenterHomeButton> {
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTapDown: (_) => setState(() => _pressed = true),
      onTapUp: (_) => setState(() => _pressed = false),
      onTapCancel: () => setState(() => _pressed = false),
      onTap: widget.onTap,
      child: AnimatedScale(
        scale: _pressed ? 0.91 : (widget.isSelected ? 1.03 : 1.0),
        duration: _pressed ? ErciyesMotion.press : ErciyesMotion.release,
        curve: _pressed ? ErciyesMotion.standard : ErciyesMotion.springOut,
        child: Container(
          width: widget.size,
          height: widget.size,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: ErciyesColors.surface,
            boxShadow: const [
              BoxShadow(
                color: ErciyesColors.navShadow,
                blurRadius: 16,
                offset: Offset(0, 5),
              ),
            ],
          ),
          padding: const EdgeInsets.all(4),
          child: AnimatedContainer(
            duration: ErciyesMotion.normal,
            curve: ErciyesMotion.standard,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: widget.isSelected
                  ? ErciyesColors.navyDeep
                  : ErciyesColors.crestBlue,
              border: Border.all(
                color: const Color(0x66FFFFFF),
                width: 1.8,
              ),
            ),
            child: const Icon(
              Icons.home_rounded,
              size: 28,
              color: ErciyesColors.surface,
            ),
          ),
        ),
      ),
    );
  }
}

class _NotchedNavPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    const notchRadius = 37.0;
    final centerX = size.width / 2;

    final path = Path()
      ..moveTo(0, 0)
      ..lineTo(centerX - notchRadius - 14, 0)
      ..cubicTo(
        centerX - notchRadius - 2,
        0,
        centerX - notchRadius + 2,
        28,
        centerX,
        28,
      )
      ..cubicTo(
        centerX + notchRadius - 2,
        28,
        centerX + notchRadius + 2,
        0,
        centerX + notchRadius + 14,
        0,
      )
      ..lineTo(size.width, 0)
      ..lineTo(size.width, size.height)
      ..lineTo(0, size.height)
      ..close();

    canvas.drawShadow(path, ErciyesColors.navShadow, 14, false);
    canvas.drawPath(path, Paint()..color = ErciyesColors.navyDeep);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

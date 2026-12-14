import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// ReferansUI sağ alt köşedeki dairesel bağlantı merkezinden esinlenen akıcı hızlı erişim butonu.
class QuickHubFab extends StatefulWidget {
  const QuickHubFab({
    super.key,
    required this.onSelectTab,
  });

  final ValueChanged<int> onSelectTab;

  @override
  State<QuickHubFab> createState() => _QuickHubFabState();
}

class _QuickHubFabState extends State<QuickHubFab> {
  bool _open = false;

  void _toggle() {
    HapticFeedback.lightImpact();
    setState(() => _open = !_open);
  }

  void _go(int tabIndex) {
    setState(() => _open = false);
    widget.onSelectTab(tabIndex);
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.end,
      children: [
        AnimatedSwitcher(
          duration: ErciyesMotion.normal,
          switchInCurve: ErciyesMotion.standard,
          switchOutCurve: Curves.easeInCubic,
          transitionBuilder: (child, anim) {
            final slide = Tween<Offset>(
              begin: const Offset(0, 0.16),
              end: Offset.zero,
            ).animate(anim);
            return FadeTransition(
              opacity: anim,
              child: SlideTransition(position: slide, child: child),
            );
          },
          child: _open
              ? Padding(
                  key: const ValueKey('hub-items'),
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      _HubPillAction(
                        icon: Icons.fact_check_rounded,
                        label: 'Transkript Kontrol',
                        onTap: () => _go(0),
                      ),
                      const SizedBox(height: 8),
                      _HubPillAction(
                        icon: Icons.calendar_month_rounded,
                        label: 'Tarih Hesapla',
                        onTap: () => _go(1),
                      ),
                      const SizedBox(height: 8),
                      _HubPillAction(
                        icon: Icons.forum_rounded,
                        label: 'Asistana Sor',
                        onTap: () => _go(4),
                      ),
                    ],
                  ),
                )
              : const SizedBox.shrink(key: ValueKey('hub-closed')),
        ),
        TactileScale(
          onTap: _toggle,
          pressedScale: 0.90,
          borderRadius: BorderRadius.circular(28),
          child: Container(
            width: 54,
            height: 54,
            decoration: BoxDecoration(
              color: ErciyesColors.surface,
              shape: BoxShape.circle,
              border: Border.all(color: ErciyesColors.border, width: 1.5),
              boxShadow: const [
                BoxShadow(
                  color: ErciyesColors.cardShadow,
                  blurRadius: 16,
                  offset: Offset(0, 6),
                ),
              ],
            ),
            child: AnimatedRotation(
              turns: _open ? 0.125 : 0.0,
              duration: ErciyesMotion.normal,
              curve: ErciyesMotion.standard,
              child: Icon(
                _open ? Icons.close_rounded : Icons.hub_outlined,
                color: ErciyesColors.navyDeep,
                size: 26,
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _HubPillAction extends StatelessWidget {
  const _HubPillAction({
    required this.icon,
    required this.label,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return TactileScale(
      onTap: onTap,
      pressedScale: 0.95,
      borderRadius: BorderRadius.circular(999),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
        decoration: BoxDecoration(
          color: ErciyesColors.surface,
          borderRadius: BorderRadius.circular(999),
          border: Border.all(color: ErciyesColors.border),
          boxShadow: const [
            BoxShadow(
              color: ErciyesColors.cardShadow,
              blurRadius: 12,
              offset: Offset(0, 4),
            ),
          ],
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 17, color: ErciyesColors.crestBlue),
            const SizedBox(width: 8),
            Text(
              label,
              style: const TextStyle(
                fontSize: 12.5,
                fontWeight: FontWeight.w700,
                color: ErciyesColors.navyDeep,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

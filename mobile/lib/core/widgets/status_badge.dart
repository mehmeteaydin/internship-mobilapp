import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';

/// Uygunluk, güven seviyesi veya kaynak önceliği gösteren kurumsal durum rozeti.
class StatusBadge extends StatelessWidget {
  const StatusBadge({
    super.key,
    required this.label,
    required this.foreground,
    required this.background,
    this.icon,
    this.compact = false,
  });

  factory StatusBadge.eligibility(EligibilityStatus status, {bool compact = false}) {
    switch (status) {
      case EligibilityStatus.eligible:
        return StatusBadge(
          label: 'UYGUN',
          foreground: ErciyesColors.eligibleFg,
          background: ErciyesColors.eligibleBg,
          icon: Icons.check_circle_rounded,
          compact: compact,
        );
      case EligibilityStatus.conditionalEligible:
        return StatusBadge(
          label: 'KOŞULLU UYGUN',
          foreground: ErciyesColors.infoFg,
          background: ErciyesColors.infoBg,
          icon: Icons.hourglass_top_rounded,
          compact: compact,
        );
      case EligibilityStatus.reviewRequired:
        return StatusBadge(
          label: 'KOMİSYON İNCELEMESİ',
          foreground: ErciyesColors.reviewFg,
          background: ErciyesColors.reviewBg,
          icon: Icons.pending_actions_rounded,
          compact: compact,
        );
      case EligibilityStatus.notEligible:
        return StatusBadge(
          label: 'UYGUN DEĞİL',
          foreground: ErciyesColors.notEligibleFg,
          background: ErciyesColors.notEligibleBg,
          icon: Icons.cancel_rounded,
          compact: compact,
        );
    }
  }

  factory StatusBadge.confidence(ConfidenceLevel level) {
    switch (level) {
      case ConfidenceLevel.high:
        return const StatusBadge(
          label: 'Yüksek Güven',
          foreground: ErciyesColors.eligibleFg,
          background: ErciyesColors.eligibleBg,
          icon: Icons.verified_rounded,
          compact: true,
        );
      case ConfidenceLevel.medium:
        return const StatusBadge(
          label: 'Orta Güven',
          foreground: ErciyesColors.reviewFg,
          background: ErciyesColors.reviewBg,
          icon: Icons.info_outline_rounded,
          compact: true,
        );
      case ConfidenceLevel.low:
        return const StatusBadge(
          label: 'Kontrol Gerekli',
          foreground: ErciyesColors.notEligibleFg,
          background: ErciyesColors.notEligibleBg,
          icon: Icons.warning_amber_rounded,
          compact: true,
        );
    }
  }

  factory StatusBadge.priority(int priority) {
    switch (priority) {
      case 1:
        return const StatusBadge(
          label: 'Öncelik 1 · Yönerge',
          foreground: ErciyesColors.navyDeep,
          background: ErciyesColors.infoBg,
          compact: true,
        );
      case 2:
        return const StatusBadge(
          label: 'Öncelik 2 · Komisyon Esasları',
          foreground: ErciyesColors.reviewFg,
          background: ErciyesColors.reviewBg,
          compact: true,
        );
      default:
        return const StatusBadge(
          label: 'Öncelik 3 · Bölüm SSS',
          foreground: ErciyesColors.inkBody,
          background: ErciyesColors.surfaceSoft,
          compact: true,
        );
    }
  }

  final String label;
  final Color foreground;
  final Color background;
  final IconData? icon;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: compact ? 8 : 11,
        vertical: compact ? 4 : 6,
      ),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: foreground.withAlpha(45)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: compact ? 13 : 15, color: foreground),
            const SizedBox(width: 5),
          ],
          Text(
            label,
            style: TextStyle(
              fontSize: compact ? 11 : 12,
              fontWeight: FontWeight.w700,
              letterSpacing: 0.2,
              color: foreground,
            ),
          ),
        ],
      ),
    );
  }
}

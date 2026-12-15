import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// HMAC belge yetkilendirme durumunu gösteren üst bilgi kartı.
class AuthorizationStatusBanner extends StatelessWidget {
  const AuthorizationStatusBanner({
    super.key,
    required this.eligibilityResult,
    required this.onGoToTranscript,
  });

  final EligibilityResultModel? eligibilityResult;
  final VoidCallback onGoToTranscript;

  @override
  Widget build(BuildContext context) {
    final authorized = eligibilityResult?.documentAuthorized ?? false;

    return SectionCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: authorized
                      ? ErciyesColors.eligibleBg
                      : ErciyesColors.reviewBg,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Icon(
                  authorized
                      ? Icons.verified_user_rounded
                      : Icons.lock_outline_rounded,
                  color: authorized
                      ? ErciyesColors.eligibleFg
                      : ErciyesColors.reviewFg,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      authorized
                          ? 'Belge Üretimi Yetkilendirildi'
                          : 'Belge Üretimi Yetki Bekliyor',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    Text(
                      authorized
                          ? 'Kural ${eligibilityResult!.ruleVersion} · HS256 HMAC aktif · Zero-Retention'
                          : 'Otomatik form doldurma için Transkript onayı gerekir; Resmî Katalog sekmesinden boş şablon, dilekçe, kılavuz ve raporları girişsiz indirebilirsiniz.',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
            ],
          ),
          if (authorized) ...[
            const SizedBox(height: 12),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final pid in eligibilityResult!.eligiblePeriodIds)
                  StatusBadge(
                    label: 'Yetkili Dönem: $pid',
                    foreground: ErciyesColors.eligibleFg,
                    background: ErciyesColors.eligibleBg,
                    compact: true,
                  ),
                const StatusBadge(
                  label: 'Cache-Control: no-store',
                  foreground: ErciyesColors.crestBlue,
                  background: ErciyesColors.infoBg,
                  compact: true,
                ),
              ],
            ),
          ] else ...[
            const SizedBox(height: 12),
            ErciyesButton(
              label: 'Transkript Analizine Git',
              icon: Icons.fact_check_outlined,
              variant: ErciyesButtonVariant.secondary,
              compact: true,
              onPressed: onGoToTranscript,
            ),
          ],
        ],
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/remaining_time_text.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Belge yetkilendirme durumunu gösteren üst bilgi kartı.
class AuthorizationStatusBanner extends StatelessWidget {
  const AuthorizationStatusBanner({
    super.key,
    required this.eligibilityResult,
    required this.onGoToTranscript,
    this.isAuthorized = false,
    this.isExpired = false,
    this.isRulesChanged = false,
    this.remainingDuration,
    this.onReEvaluate,
  });

  final EligibilityResultModel? eligibilityResult;
  final VoidCallback onGoToTranscript;
  final bool isAuthorized;
  final bool isExpired;
  final bool isRulesChanged;
  final Duration? remainingDuration;
  final VoidCallback? onReEvaluate;

  @override
  Widget build(BuildContext context) {
    final result = eligibilityResult;
    final authorized = isAuthorized && result != null;
    final remaining = remainingDuration;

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
                      : (isExpired
                          ? Icons.timer_off_outlined
                          : Icons.lock_outline_rounded),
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
                          : (isExpired
                              ? (isRulesChanged
                                  ? 'Staj Kuralları Güncellendi'
                                  : 'Yetki Süresi Doldu')
                              : 'Belge Üretimi Yetki Bekliyor'),
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    if (authorized && remaining != null)
                      RemainingTimeText(
                        remaining: remaining,
                        builder: (time) =>
                            '${result.ruleVersion.isNotEmpty ? 'Kural ${result.ruleVersion} · ' : ''}Kalan süre: $time',
                        style: Theme.of(context).textTheme.bodySmall,
                      )
                    else if (!authorized)
                      Text(
                        isExpired
                            ? (isRulesChanged
                                ? 'Komisyon yeni bir kural sürümü yayınladı. Belge oluşturmak için uygunluğunuzu yeniden değerlendirin.'
                                : 'Güvenliğiniz için belge üretim yetkisinin süresi doldu. Devam etmek için yeniden değerlendirin.')
                            : 'Otomatik form doldurma için Transkript onayı gerekir; Resmî Katalog sekmesinden boş şablon, dilekçe, kılavuz ve raporları indirebilirsiniz.',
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
                for (final pid in result.documentPeriodIds)
                  StatusBadge(
                    label: 'Yetkili Dönem: ${periodDisplayName(pid)}',
                    foreground: ErciyesColors.eligibleFg,
                    background: ErciyesColors.eligibleBg,
                    compact: true,
                  ),
                const StatusBadge(
                  label: 'Belgeniz sunucuda saklanmaz',
                  foreground: ErciyesColors.crestBlue,
                  background: ErciyesColors.infoBg,
                  compact: true,
                ),
              ],
            ),
          ] else if (isExpired && onReEvaluate != null) ...[
            const SizedBox(height: 12),
            ErciyesButton(
              label: 'Yeniden Değerlendir',
              icon: Icons.refresh_rounded,
              variant: ErciyesButtonVariant.secondary,
              compact: true,
              onPressed: onReEvaluate,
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

import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/remaining_time_text.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Deterministik uygunluk değerlendirmesi ve belge yetkilendirme sonuç kartı.
class EligibilityResultCard extends StatelessWidget {
  const EligibilityResultCard({
    super.key,
    required this.result,
    required this.isAuthorized,
    required this.isExpired,
    required this.onGoToCalendar,
    required this.onGoToDocuments,
    required this.onReEvaluate,
    required this.onReEvaluateExpired,
    this.remainingDuration,
    this.isRulesChanged = false,
  });

  final EligibilityResultModel result;
  final bool isAuthorized;
  final bool isExpired;
  final Duration? remainingDuration;
  final bool isRulesChanged;
  final VoidCallback onGoToCalendar;
  final VoidCallback onGoToDocuments;
  final VoidCallback onReEvaluate;
  final VoidCallback onReEvaluateExpired;

  @override
  Widget build(BuildContext context) {
    final remaining = remainingDuration;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  StatusBadge.eligibility(result.overallStatus),
                  const Spacer(),
                  if (result.ruleVersion.trim().isNotEmpty)
                    Text(
                      'Kural ${result.ruleVersion}',
                      style: Theme.of(context).textTheme.labelMedium,
                    ),
                ],
              ),
              const SizedBox(height: 12),
              Text(
                result.activeProfileLabel,
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: 6),
              Text(
                result.informationalLimitsNote,
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              if (result.declarationBadge != null) ...[
                const SizedBox(height: 10),
                StatusBadge(
                  label: result.declarationBadge!,
                  foreground: ErciyesColors.reviewFg,
                  background: ErciyesColors.reviewBg,
                  icon: Icons.edit_note_rounded,
                ),
              ],
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: isAuthorized
                      ? ErciyesColors.eligibleBg
                      : (isExpired
                          ? ErciyesColors.reviewBg
                          : ErciyesColors.surfaceSoft),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(
                    color: isAuthorized
                        ? ErciyesColors.eligibleFg.withAlpha(65)
                        : (isExpired
                            ? ErciyesColors.reviewFg.withAlpha(70)
                            : ErciyesColors.border),
                  ),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(
                          isAuthorized
                              ? Icons.verified_user_rounded
                              : (isExpired
                                  ? Icons.timer_off_outlined
                                  : Icons.lock_outline_rounded),
                          color: isAuthorized
                              ? ErciyesColors.eligibleFg
                              : (isExpired
                                  ? ErciyesColors.reviewFg
                                  : ErciyesColors.inkMuted),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                isAuthorized
                                    ? 'Belge Üretimi Yetkilendirildi'
                                    : (isExpired
                                        ? (isRulesChanged
                                            ? 'Staj Kuralları Güncellendi'
                                            : 'Belge Üretim Yetkisinin Süresi Doldu')
                                        : 'Otomatik Belge Üretimi Kapalı'),
                                style: TextStyle(
                                  fontSize: 13,
                                  fontWeight: FontWeight.w700,
                                  color: isAuthorized
                                      ? ErciyesColors.eligibleFg
                                      : (isExpired
                                          ? ErciyesColors.reviewFg
                                          : ErciyesColors.inkPrimary),
                                ),
                              ),
                              const SizedBox(height: 2),
                              if (isAuthorized && remaining != null)
                                RemainingTimeText(
                                  remaining: remaining,
                                  builder: (time) =>
                                      'Kalan süre: $time. Belge Üretici ekranına geçebilirsiniz.',
                                  style: Theme.of(context).textTheme.bodySmall,
                                )
                              else
                                Text(
                                  isExpired
                                      ? 'Belge üretebilmek için uygunluk değerlendirmenizi yenileyin.'
                                      : (result.commissionGuidance ??
                                          'Yalnızca doğrulanmış uygun dönemler için otomatik belge üretilebilir. Koşullu, inceleme gerektiren veya elle değiştirilen sonuçlar için Bölüm Staj Komisyonuna başvurun.'),
                                  style: Theme.of(context).textTheme.bodySmall,
                                ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    if (isExpired) ...[
                      const SizedBox(height: 10),
                      ErciyesButton(
                        label: 'Yeniden Değerlendir',
                        icon: Icons.refresh_rounded,
                        variant: ErciyesButtonVariant.secondary,
                        compact: true,
                        onPressed: onReEvaluateExpired,
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
        if (result.assumptions.isNotEmpty) ...[
          const SizedBox(height: 12),
          SectionCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Değerlendirme Varsayımları',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                const SizedBox(height: 8),
                for (final assumption in result.assumptions)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Icon(
                          Icons.hourglass_top_rounded,
                          size: 16,
                          color: ErciyesColors.infoFg,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            assumption,
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
          ),
        ],
        if (result.warnings.isNotEmpty) ...[
          const SizedBox(height: 12),
          SectionCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Sistem Uyarıları',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                const SizedBox(height: 8),
                for (final w in result.warnings)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Icon(
                          Icons.info_outline_rounded,
                          size: 16,
                          color: ErciyesColors.reviewFg,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            w,
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
          ),
        ],
        const SizedBox(height: 12),
        SectionCard(
          title: 'Dönem Bazlı Uygunluk Sonuçları',
          child: Column(
            children: [
              for (var i = 0; i < result.periods.length; i++) ...[
                _PeriodEvaluationTile(item: result.periods[i]),
                if (i < result.periods.length - 1) const SizedBox(height: 10),
              ],
            ],
          ),
        ),
        const SizedBox(height: 14),
        Row(
          children: [
            Expanded(
              child: ErciyesButton(
                label: 'Tarih Hesapla',
                icon: Icons.calendar_month_outlined,
                variant: ErciyesButtonVariant.outline,
                onPressed: onGoToCalendar,
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: ErciyesButton(
                label: 'Belge Oluştur',
                icon: Icons.description_outlined,
                onPressed: isAuthorized ? onGoToDocuments : null,
              ),
            ),
          ],
        ),
        const SizedBox(height: 10),
        ErciyesButton(
          label: 'Özeti Düzenle / Yeniden Kontrol Et',
          variant: ErciyesButtonVariant.ghost,
          onPressed: onReEvaluate,
        ),
      ],
    );
  }
}

class _PeriodEvaluationTile extends StatelessWidget {
  const _PeriodEvaluationTile({required this.item});

  final PeriodEvaluationModel item;

  @override
  Widget build(BuildContext context) {
    final typeLabel = item.periodType == PeriodType.sem ? 'Sömestr' : 'Yaz';
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: ErciyesColors.surfaceSoft,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: ErciyesColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(
                '${item.academicYearIndex}. Sınıf $typeLabel',
                style: Theme.of(context).textTheme.titleSmall,
              ),
              const Spacer(),
              StatusBadge.eligibility(item.status, compact: true),
            ],
          ),
          const SizedBox(height: 6),
          Text(item.reason, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 6),
          Row(
            children: [
              Text(
                'Azami staj hakkı: ${item.maxCountInfo}',
                style: const TextStyle(
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                  color: ErciyesColors.crestBlue,
                ),
              ),
              if (item.overriddenBy != null) ...[
                const SizedBox(width: 10),
                const Expanded(
                  child: Text(
                    'Komisyon istisnası',
                    textAlign: TextAlign.end,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      color: ErciyesColors.reviewFg,
                    ),
                  ),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}

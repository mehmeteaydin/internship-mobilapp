import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Deterministik uygunluk değerlendirmesi ve HMAC belge yetkilendirme sonuç kartı.
class EligibilityResultCard extends StatelessWidget {
  const EligibilityResultCard({
    super.key,
    required this.result,
    required this.onGoToCalendar,
    required this.onGoToDocuments,
    required this.onReEvaluate,
  });

  final EligibilityResultModel result;
  final VoidCallback onGoToCalendar;
  final VoidCallback onGoToDocuments;
  final VoidCallback onReEvaluate;

  bool get _canGenerateDocument {
    final token = result.documentAuthorizationToken;
    return result.documentAuthorized &&
        result.overallStatus == EligibilityStatus.eligible &&
        !result.studentDeclared &&
        token != null &&
        token.trim().isNotEmpty;
  }

  @override
  Widget build(BuildContext context) {
    final expirySeconds = result.documentTokenExpiresInSeconds;
    final expiryMinutes =
        expirySeconds != null ? (expirySeconds / 60).round() : 10;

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
                  color: _canGenerateDocument
                      ? ErciyesColors.eligibleBg
                      : ErciyesColors.surfaceSoft,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(
                    color: _canGenerateDocument
                        ? ErciyesColors.eligibleFg.withAlpha(65)
                        : ErciyesColors.border,
                  ),
                ),
                child: Row(
                  children: [
                    Icon(
                      _canGenerateDocument
                          ? Icons.verified_user_rounded
                          : Icons.lock_outline_rounded,
                      color: _canGenerateDocument
                          ? ErciyesColors.eligibleFg
                          : ErciyesColors.inkMuted,
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            _canGenerateDocument
                                ? 'Belge Üretimi Yetkilendirildi (HS256 HMAC)'
                                : 'Otomatik Belge Üretimi Kapalı',
                            style: TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w700,
                              color: _canGenerateDocument
                                  ? ErciyesColors.eligibleFg
                                  : ErciyesColors.inkPrimary,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            _canGenerateDocument
                                ? '$expiryMinutes dakikalık (${expirySeconds ?? 600} sn) yetkilendirme jetonu RAM üzerinde aktif. Belge Üretici ekranına geçebilirsiniz.'
                                : (result.commissionGuidance ??
                                    'Yalnızca doğrulanmış ELIGIBLE dönemler için belge jetonu verilir. Koşullu, inceleme gerektiren veya beyana dayalı sonuçlar için Bölüm Staj Komisyonuna başvurun.'),
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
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
                onPressed: _canGenerateDocument ? onGoToDocuments : null,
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
                '${item.academicYearIndex}. Sınıf $typeLabel (${item.periodId})',
                style: Theme.of(context).textTheme.titleSmall,
              ),
              const Spacer(),
              StatusBadge.eligibility(item.status, compact: true),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            item.reason,
            style: Theme.of(context).textTheme.bodySmall,
          ),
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
                Expanded(
                  child: Text(
                    item.overriddenBy!,
                    textAlign: TextAlign.end,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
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

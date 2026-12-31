import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Canlı sunucudan alınan standart uygunluk matrisi ve aktif istisnalar.
class RulesMatrixView extends StatelessWidget {
  const RulesMatrixView({super.key, required this.controller});

  final InternshipFlowController controller;

  @override
  Widget build(BuildContext context) {
    final ruleSet = controller.activeRuleSet;

    if (controller.isSyncingRules && ruleSet == null) {
      return SectionCard(
        child: Row(
          children: [
            const SizedBox(
              width: 22,
              height: 22,
              child: CircularProgressIndicator(
                strokeWidth: 2.5,
                color: ErciyesColors.crestBlue,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                'Güncel kural matrisi yükleniyor...',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
          ],
        ),
      );
    }

    if (ruleSet == null) {
      return SectionCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Row(
              children: [
                Icon(Icons.cloud_off_rounded, color: ErciyesColors.reviewFg),
                SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Güncel kural matrisine şu anda ulaşılamıyor. Lütfen bağlantınızı kontrol edip yenileyin.',
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w500,
                      color: ErciyesColors.inkPrimary,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            ErciyesButton(
              label: 'Yenile',
              icon: Icons.refresh_rounded,
              variant: ErciyesButtonVariant.outline,
              compact: true,
              onPressed: controller.refreshActiveRules,
            ),
          ],
        ),
      );
    }

    final matrix = ruleSet.standardMatrix;
    final overrides = ruleSet.periodOverrides;
    final versionTag = ruleSet.versionTag.trim();
    final matrixTitle = versionTag.isNotEmpty
        ? 'Standart Profil Matrisi ($versionTag)'
        : 'Standart Profil Matrisi';
    final isg1Years = ruleSet.globalToggles.isg1ValidityAcademicYears;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (overrides.isNotEmpty) ...[
          for (final ov in overrides) ...[
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: ErciyesColors.reviewBg,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: ErciyesColors.reviewFg.withAlpha(70)),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(
                    Icons.gavel_rounded,
                    color: ErciyesColors.reviewFg,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Aktif İstisna: ${ov.sourceReference} (${periodDisplayName(ov.periodId)})',
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w700,
                            color: ErciyesColors.reviewFg,
                          ),
                        ),
                        const SizedBox(height: 3),
                        Text(
                          ov.reason,
                          style: const TextStyle(
                            fontSize: 12,
                            color: ErciyesColors.reviewFg,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),
          ],
        ],
        SectionCard(
          title: matrixTitle,
          trailing: IconButton(
            tooltip: 'Kuralları Yenile',
            visualDensity: VisualDensity.compact,
            onPressed: controller.isSyncingRules
                ? null
                : controller.refreshActiveRules,
            icon: controller.isSyncingRules
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(
                    Icons.refresh_rounded,
                    size: 18,
                    color: ErciyesColors.crestBlue,
                  ),
          ),
          child: matrix.isEmpty
              ? Text(
                  'Aktif kural setinde gösterilecek matris satırı bulunmuyor.',
                  style: Theme.of(context).textTheme.bodySmall,
                )
              : Column(
                  children: [
                    for (var i = 0; i < matrix.length; i++) ...[
                      _MatrixRowCard(row: matrix[i]),
                      if (i < matrix.length - 1) const SizedBox(height: 10),
                    ],
                  ],
                ),
        ),
        const SizedBox(height: 12),
        SectionCard(
          title: 'İSG Geçerlilik Politikaları',
          child: Column(
            children: [
              _PolicyTile(
                title: 'İSG-1 (YZ 108) · $isg1Years Akademik Yıl',
                body:
                    'Güz döneminde geçilirse aynı akademik yıl sömestrde, Bahar döneminde geçilirse aynı yıl yazında başlar; takip eden akademik yılın yaz sonunda sona erer.',
                icon: Icons.looks_one_outlined,
              ),
              const SizedBox(height: 10),
              const _PolicyTile(
                title: 'İSG-2 (YZ 310) · Süresiz (İleriye Dönük)',
                body:
                    'Geçildiği dönemden sonraki ilk uygun staj döneminden itibaren süresiz geçerlilik sağlar; geriye dönük stajlar için kullanılamaz.',
                icon: Icons.looks_two_outlined,
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _MatrixRowCard extends StatelessWidget {
  const _MatrixRowCard({required this.row});

  final RuleMatrixRowModel row;

  @override
  Widget build(BuildContext context) {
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
              Expanded(
                child: Text(
                  row.profileLabel,
                  style: Theme.of(context).textTheme.titleSmall,
                ),
              ),
              StatusBadge.eligibility(row.overallStatus, compact: true),
            ],
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final p in row.periods)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 6,
                  ),
                  decoration: BoxDecoration(
                    color: ErciyesColors.surface,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: ErciyesColors.border),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        '${periodDisplayName(p.periodId)}: ',
                        style: const TextStyle(
                          fontSize: 11.5,
                          fontWeight: FontWeight.w700,
                          color: ErciyesColors.inkPrimary,
                        ),
                      ),
                      StatusBadge.eligibility(p.status, compact: true),
                    ],
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _PolicyTile extends StatelessWidget {
  const _PolicyTile({
    required this.title,
    required this.body,
    required this.icon,
  });

  final String title;
  final String body;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: ErciyesColors.surfaceSoft,
        borderRadius: BorderRadius.circular(13),
        border: Border.all(color: ErciyesColors.border),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 34,
            height: 34,
            decoration: BoxDecoration(
              color: ErciyesColors.infoBg,
              borderRadius: BorderRadius.circular(9),
            ),
            child: Icon(icon, size: 19, color: ErciyesColors.crestBlue),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: Theme.of(context).textTheme.titleSmall),
                const SizedBox(height: 3),
                Text(body, style: Theme.of(context).textTheme.bodySmall),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

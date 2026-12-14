import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Ayrıştırılan transkript özetinin öğrenci tarafından onaylanıp gerektiğinde düzeltildiği kart.
class SnapshotConfirmationCard extends StatelessWidget {
  const SnapshotConfirmationCard({
    super.key,
    required this.fileName,
    required this.sourceFormat,
    required this.parsed,
    required this.confirmed,
    required this.studentConfirmed,
    required this.assumeInProgressPassed,
    required this.onUpdateSnapshot,
    required this.onToggleStudentConfirmed,
    required this.onToggleAssumeInProgress,
    required this.onEvaluate,
    required this.onReset,
  });

  final String fileName;
  final TranscriptSourceFormat sourceFormat;
  final TranscriptSnapshotModel parsed;
  final TranscriptSnapshotModel confirmed;
  final bool studentConfirmed;
  final bool assumeInProgressPassed;
  final ValueChanged<TranscriptSnapshotModel> onUpdateSnapshot;
  final ValueChanged<bool> onToggleStudentConfirmed;
  final ValueChanged<bool> onToggleAssumeInProgress;
  final VoidCallback onEvaluate;
  final VoidCallback onReset;

  bool get _hasManualChanges =>
      parsed.currentClassYear != confirmed.currentClassYear ||
      parsed.isg1.grade != confirmed.isg1.grade ||
      parsed.isg1.detected != confirmed.isg1.detected ||
      parsed.isg2.grade != confirmed.isg2.grade ||
      parsed.isg2.detected != confirmed.isg2.detected ||
      parsed.onlyInternshipRemaining != confirmed.onlyInternshipRemaining;

  String _formatLabel(TranscriptSourceFormat format) {
    switch (format) {
      case TranscriptSourceFormat.eDevlet:
        return 'e-Devlet Barkodlu PDF';
      case TranscriptSourceFormat.obs:
        return 'OBİSİS Dijital PDF';
      case TranscriptSourceFormat.unknown:
        return 'Bilinmeyen PDF';
    }
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Ayrıştırılan Transkript Özeti',
                          style: Theme.of(context).textTheme.titleMedium,
                        ),
                        const SizedBox(height: 2),
                        Text(
                          '$fileName · ${_formatLabel(sourceFormat)}',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                  ErciyesButton(
                    label: 'Değiştir',
                    variant: ErciyesButtonVariant.ghost,
                    expanded: false,
                    compact: true,
                    onPressed: onReset,
                  ),
                ],
              ),
              const SizedBox(height: 14),

              // Sınıf seçici
              _FieldHeader(
                title: 'Mevcut Sınıf Düzeyi',
                badge: StatusBadge.confidence(confirmed.classYearConfidence),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (var year = 1; year <= 5; year++)
                    _ChoiceChipPill(
                      label: '$year. Sınıf',
                      selected: confirmed.currentClassYear == year,
                      onTap: () {
                        HapticFeedback.selectionClick();
                        onUpdateSnapshot(
                          confirmed.copyWith(currentClassYear: year),
                        );
                      },
                    ),
                ],
              ),
              const SizedBox(height: 16),
              const Divider(height: 1),
              const SizedBox(height: 14),

              // İSG-1 Kartı
              _CourseEditorBlock(
                label: 'İSG-1 (YZ 108 · İş Sağlığı ve Güvenliği I)',
                course: confirmed.isg1,
                onGradeSelected: (grade) {
                  final detected = grade != 'YOK';
                  onUpdateSnapshot(
                    confirmed.copyWith(
                      isg1: confirmed.isg1.copyWith(
                        detected: detected,
                        courseCode: detected ? 'YZ 108' : null,
                        grade: detected ? grade : null,
                      ),
                    ),
                  );
                },
              ),
              const SizedBox(height: 14),

              // İSG-2 Kartı
              _CourseEditorBlock(
                label: 'İSG-2 (YZ 310 · İş Sağlığı ve Güvenliği II)',
                course: confirmed.isg2,
                onGradeSelected: (grade) {
                  final detected = grade != 'YOK';
                  onUpdateSnapshot(
                    confirmed.copyWith(
                      isg2: confirmed.isg2.copyWith(
                        detected: detected,
                        courseCode: detected ? 'YZ 310' : null,
                        grade: detected ? grade : null,
                      ),
                    ),
                  );
                },
              ),

              const SizedBox(height: 14),
              const Divider(height: 1),
              const SizedBox(height: 8),

              SwitchListTile.adaptive(
                contentPadding: EdgeInsets.zero,
                activeTrackColor: ErciyesColors.navyDeep,
                title: Text(
                  'Yalnızca stajı kalan öğrenci (Karar 2026/07)',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                subtitle: Text(
                  'Tüm derslerini tamamlayıp yalnızca stajı kalanlar komisyon incelemesine yönlendirilir.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                value: confirmed.onlyInternshipRemaining,
                onChanged: (val) => onUpdateSnapshot(
                  confirmed.copyWith(onlyInternshipRemaining: val),
                ),
              ),
              SwitchListTile.adaptive(
                contentPadding: EdgeInsets.zero,
                activeTrackColor: ErciyesColors.navyDeep,
                title: Text(
                  'Devam eden İSG dersini geçmiş varsay',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                subtitle: Text(
                  'Simülasyon amaçlıdır; kesin belge için final notu gereklidir.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                value: assumeInProgressPassed,
                onChanged: onToggleAssumeInProgress,
              ),
            ],
          ),
        ),
        if (_hasManualChanges) ...[
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: ErciyesColors.reviewBg,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: ErciyesColors.reviewFg.withAlpha(70)),
            ),
            child: const Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.edit_note_rounded,
                  color: ErciyesColors.reviewFg,
                ),
                SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Sunucu Diff Uyarısı (student_declared): Ayrıştırılan veride değişiklik yaptınız. Uygunluk hesaplanır ancak otomatik belge üretimi komisyon incelemesine kapanır.',
                    style: TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w500,
                      color: ErciyesColors.reviewFg,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
        const SizedBox(height: 12),
        SectionCard(
          child: Column(
            children: [
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                activeColor: ErciyesColors.navyDeep,
                value: studentConfirmed,
                onChanged: (v) => onToggleStudentConfirmed(v ?? false),
                title: Text(
                  'Yukarıdaki transkript özetinin doğruluğunu onaylıyorum.',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                subtitle: Text(
                  'HMAC belge yetkilendirme jetonu için onay gereklidir.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
              const SizedBox(height: 10),
              ErciyesButton(
                label: 'Uygunluğu Değerlendir (v3.1.0)',
                icon: Icons.verified_outlined,
                onPressed: studentConfirmed ? onEvaluate : null,
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _FieldHeader extends StatelessWidget {
  const _FieldHeader({
    required this.title,
    required this.badge,
  });

  final String title;
  final Widget badge;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: Text(title, style: Theme.of(context).textTheme.titleSmall),
        ),
        badge,
      ],
    );
  }
}

class _ChoiceChipPill extends StatelessWidget {
  const _ChoiceChipPill({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return TactileScale(
      onTap: onTap,
      pressedScale: 0.94,
      borderRadius: BorderRadius.circular(10),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: selected ? ErciyesColors.navyDeep : ErciyesColors.surfaceSoft,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(
            color: selected ? ErciyesColors.navyDeep : ErciyesColors.border,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 12.5,
            fontWeight: FontWeight.w600,
            color: selected ? ErciyesColors.surface : ErciyesColors.inkPrimary,
          ),
        ),
      ),
    );
  }
}

class _CourseEditorBlock extends StatelessWidget {
  const _CourseEditorBlock({
    required this.label,
    required this.course,
    required this.onGradeSelected,
  });

  final String label;
  final CourseSnapshotModel course;
  final ValueChanged<String> onGradeSelected;

  @override
  Widget build(BuildContext context) {
    final currentGrade =
        course.detected ? (course.grade ?? 'CC').toUpperCase() : 'YOK';
    const grades = ['AA', 'BA', 'CC', 'MU', 'FF', 'YOK'];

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
                  label,
                  style: Theme.of(context).textTheme.titleSmall,
                ),
              ),
              StatusBadge.confidence(course.confidence),
            ],
          ),
          if (course.termLabel != null) ...[
            const SizedBox(height: 4),
            Text(
              'Tespit edilen dönem: ${course.termLabel}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
          if (course.retakeNote != null) ...[
            const SizedBox(height: 4),
            Text(
              course.retakeNote!,
              style: const TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: ErciyesColors.notEligibleFg,
              ),
            ),
          ],
          const SizedBox(height: 10),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              for (final g in grades)
                _ChoiceChipPill(
                  label: g == 'YOK' ? 'Alınmadı' : g,
                  selected: currentGrade == g,
                  onTap: () {
                    HapticFeedback.selectionClick();
                    onGradeSelected(g);
                  },
                ),
            ],
          ),
        ],
      ),
    );
  }
}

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
    this.lowConfidenceFields = const [],
    this.warnings = const [],
    this.isEvaluating = false,
    this.errorMessage,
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
  final List<String> lowConfidenceFields;
  final List<String> warnings;
  final bool isEvaluating;
  final String? errorMessage;

  static const List<String> _standardGrades = [
    'AA',
    'BA',
    'BB',
    'CB',
    'CC',
    'G',
    'DC',
    'DD',
    'FD',
    'FF',
    'DZ',
    'GR',
    'MU',
    'ET',
    'DEVAM',
    'YOK',
  ];

  bool get _hasManualChanges =>
      parsed.currentClassYear != confirmed.currentClassYear ||
      parsed.isg1.detected != confirmed.isg1.detected ||
      _normalizeGrade(parsed.isg1.grade) !=
          _normalizeGrade(confirmed.isg1.grade) ||
      parsed.isg2.detected != confirmed.isg2.detected ||
      _normalizeGrade(parsed.isg2.grade) !=
          _normalizeGrade(confirmed.isg2.grade) ||
      parsed.onlyInternshipRemaining != confirmed.onlyInternshipRemaining;

  bool get _hasMissingDetectedGrade {
    final isg1Missing = confirmed.isg1.detected &&
        (confirmed.isg1.grade == null || confirmed.isg1.grade!.trim().isEmpty);
    final isg2Missing = confirmed.isg2.detected &&
        (confirmed.isg2.grade == null || confirmed.isg2.grade!.trim().isEmpty);
    return isg1Missing || isg2Missing;
  }

  static String? _normalizeGrade(String? grade) {
    final trimmed = grade?.trim().toUpperCase();
    if (trimmed == null || trimmed.isEmpty) return null;
    return trimmed;
  }

  static String _turkishFieldLabel(String rawKey) {
    switch (rawKey.trim()) {
      case 'current_class_year':
        return 'Sınıf düzeyi';
      case 'class_year_confidence':
        return 'Sınıf düzeyi güveni';
      case 'isg1':
        return 'İSG-1 dersi';
      case 'isg1.grade':
        return 'İSG-1 notu';
      case 'isg1.term_label':
        return 'İSG-1 dönemi';
      case 'isg1.passed_term':
        return 'İSG-1 yarıyılı';
      case 'isg1.passed_academic_year_index':
        return 'İSG-1 sınıf yılı';
      case 'isg1.course_code':
        return 'İSG-1 ders kodu';
      case 'isg2':
        return 'İSG-2 dersi';
      case 'isg2.grade':
        return 'İSG-2 notu';
      case 'isg2.term_label':
        return 'İSG-2 dönemi';
      case 'isg2.passed_term':
        return 'İSG-2 yarıyılı';
      case 'isg2.passed_academic_year_index':
        return 'İSG-2 sınıf yılı';
      case 'isg2.course_code':
        return 'İSG-2 ders kodu';
      case 'only_internship_remaining':
        return 'Yalnızca stajı kalan durumu';
      default:
        return rawKey;
    }
  }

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
    final mappedLowConfidence =
        lowConfidenceFields.map(_turkishFieldLabel).toList();
    final canEvaluate =
        studentConfirmed && !isEvaluating && !_hasMissingDetectedGrade;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (mappedLowConfidence.isNotEmpty) ...[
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
                  Icons.warning_amber_rounded,
                  color: ErciyesColors.reviewFg,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Düşük güvenli alanlar tespit edildi (${mappedLowConfidence.join(', ')}). Onaylamadan önce lütfen değerleri dikkatle kontrol edin.',
                    style: const TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w500,
                      color: ErciyesColors.reviewFg,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
        ],
        if (warnings.isNotEmpty) ...[
          SectionCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Ayrıştırma Uyarıları',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                const SizedBox(height: 6),
                for (final warning in warnings)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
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
                            warning,
                            style: Theme.of(context).textTheme.bodySmall,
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
                    onPressed: isEvaluating ? null : onReset,
                  ),
                ],
              ),
              const SizedBox(height: 14),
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
              _CourseEditorBlock(
                label: 'İSG-1 (YZ 108 · İş Sağlığı ve Güvenliği I)',
                parsedCourse: parsed.isg1,
                confirmedCourse: confirmed.isg1,
                standardGrades: _standardGrades,
                onGradeSelected: (grade) {
                  final detected = grade != 'YOK';
                  onUpdateSnapshot(
                    confirmed.copyWith(
                      isg1: detected
                          ? confirmed.isg1.copyWith(
                              detected: true,
                              courseCode:
                                  confirmed.isg1.courseCode ?? 'YZ 108',
                              grade: grade,
                            )
                          : confirmed.isg1.copyWith(
                              detected: false,
                              clearCourseFields: true,
                            ),
                    ),
                  );
                },
              ),
              const SizedBox(height: 14),
              _CourseEditorBlock(
                label: 'İSG-2 (YZ 310 · İş Sağlığı ve Güvenliği II)',
                parsedCourse: parsed.isg2,
                confirmedCourse: confirmed.isg2,
                standardGrades: _standardGrades,
                onGradeSelected: (grade) {
                  final detected = grade != 'YOK';
                  onUpdateSnapshot(
                    confirmed.copyWith(
                      isg2: detected
                          ? confirmed.isg2.copyWith(
                              detected: true,
                              courseCode:
                                  confirmed.isg2.courseCode ?? 'YZ 310',
                              grade: grade,
                            )
                          : confirmed.isg2.copyWith(
                              detected: false,
                              clearCourseFields: true,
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
                  'Yalnızca stajı kalan öğrenci',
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
                  'Bilgilendirme amaçlıdır; koşullu sonuçla otomatik belge üretilmez.',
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
                    'Elle değiştirilen bilgiyle otomatik belge üretilemez.',
                    style: TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w600,
                      color: ErciyesColors.reviewFg,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
        if (_hasMissingDetectedGrade) ...[
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: ErciyesColors.notEligibleBg,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(
                color: ErciyesColors.notEligibleFg.withAlpha(70),
              ),
            ),
            child: const Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.error_outline_rounded,
                  size: 18,
                  color: ErciyesColors.notEligibleFg,
                ),
                SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Notu okunamayan ders bulunuyor. Devam etmek için lütfen not seçimi yapın.',
                    style: TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w500,
                      color: ErciyesColors.notEligibleFg,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
        if (errorMessage != null && errorMessage!.isNotEmpty) ...[
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: ErciyesColors.notEligibleBg,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(
                color: ErciyesColors.notEligibleFg.withAlpha(70),
              ),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(
                  Icons.error_outline_rounded,
                  size: 18,
                  color: ErciyesColors.notEligibleFg,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    errorMessage!,
                    style: const TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w500,
                      color: ErciyesColors.notEligibleFg,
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
                  'Otomatik belge üretimi için onay gereklidir.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
              const SizedBox(height: 10),
              ErciyesButton(
                label: 'Uygunluğu Değerlendir',
                icon: Icons.verified_outlined,
                isLoading: isEvaluating,
                onPressed: canEvaluate ? onEvaluate : null,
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
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 7),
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
            fontSize: 12,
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
    required this.parsedCourse,
    required this.confirmedCourse,
    required this.standardGrades,
    required this.onGradeSelected,
  });

  final String label;
  final CourseSnapshotModel parsedCourse;
  final CourseSnapshotModel confirmedCourse;
  final List<String> standardGrades;
  final ValueChanged<String> onGradeSelected;

  String _gradeLabel(String code) {
    switch (code) {
      case 'DEVAM':
        return 'Devam ediyor';
      case 'YOK':
        return 'Alınmadı';
      default:
        return code;
    }
  }

  String _parsedReadSummary() {
    if (!parsedCourse.detected) {
      return 'Alınmadı';
    }
    final rawGrade = parsedCourse.grade?.trim().toUpperCase();
    if (rawGrade == null || rawGrade.isEmpty) {
      return 'Not okunamadı';
    }
    return _gradeLabel(rawGrade);
  }

  @override
  Widget build(BuildContext context) {
    final parsedGrade = parsedCourse.detected
        ? parsedCourse.grade?.trim().toUpperCase()
        : null;
    final currentGrade = confirmedCourse.detected
        ? confirmedCourse.grade?.trim().toUpperCase()
        : 'YOK';
    final missingGrade = confirmedCourse.detected &&
        (currentGrade == null || currentGrade.isEmpty);

    final grades = <String>[...standardGrades];
    if (parsedGrade != null &&
        parsedGrade.isNotEmpty &&
        !grades.contains(parsedGrade)) {
      grades.insert(grades.length - 1, parsedGrade);
    }
    if (currentGrade != null &&
        currentGrade.isNotEmpty &&
        !grades.contains(currentGrade)) {
      grades.insert(grades.length - 1, currentGrade);
    }

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: ErciyesColors.surfaceSoft,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: missingGrade
              ? ErciyesColors.notEligibleFg.withAlpha(110)
              : ErciyesColors.border,
        ),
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
              StatusBadge.confidence(confirmedCourse.confidence),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            'Transkriptte okunan not: ${_parsedReadSummary()}',
            style: const TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: ErciyesColors.crestBlue,
            ),
          ),
          if (missingGrade) ...[
            const SizedBox(height: 4),
            const Text(
              'Not okunamadı — lütfen aşağıdaki seçeneklerden notunuzu seçin.',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: ErciyesColors.notEligibleFg,
              ),
            ),
          ],
          if (confirmedCourse.termLabel != null) ...[
            const SizedBox(height: 4),
            Text(
              'Tespit edilen dönem: ${confirmedCourse.termLabel}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
          if (confirmedCourse.retakeNote != null) ...[
            const SizedBox(height: 4),
            Text(
              confirmedCourse.retakeNote!,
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
                  label: _gradeLabel(g),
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

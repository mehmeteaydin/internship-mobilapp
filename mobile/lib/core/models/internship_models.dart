import 'package:flutter/material.dart';

enum EligibilityStatus {
  eligible,
  conditionalEligible,
  reviewRequired,
  notEligible;

  static EligibilityStatus fromApiValue(String? raw) {
    switch ((raw ?? '').trim().toUpperCase()) {
      case 'ELIGIBLE':
        return EligibilityStatus.eligible;
      case 'CONDITIONAL_ELIGIBLE':
        return EligibilityStatus.conditionalEligible;
      case 'REVIEW_REQUIRED':
        return EligibilityStatus.reviewRequired;
      case 'NOT_ELIGIBLE':
      default:
        return EligibilityStatus.notEligible;
    }
  }
}

enum ConfidenceLevel {
  high,
  medium,
  low;

  String get apiValue => name.toUpperCase();

  static ConfidenceLevel fromApiValue(String? raw) {
    switch ((raw ?? '').trim().toUpperCase()) {
      case 'HIGH':
        return ConfidenceLevel.high;
      case 'MEDIUM':
        return ConfidenceLevel.medium;
      case 'LOW':
      default:
        return ConfidenceLevel.low;
    }
  }
}

enum TranscriptSourceFormat {
  eDevlet,
  obs,
  unknown;

  static TranscriptSourceFormat fromApiValue(String? raw) {
    switch ((raw ?? '').trim().toUpperCase()) {
      case 'E_DEVLET':
        return TranscriptSourceFormat.eDevlet;
      case 'OBS':
        return TranscriptSourceFormat.obs;
      case 'UNKNOWN':
      default:
        return TranscriptSourceFormat.unknown;
    }
  }
}

enum CourseTerm {
  fall,
  spring,
  unknown;

  String? get apiValue {
    switch (this) {
      case CourseTerm.fall:
        return 'FALL';
      case CourseTerm.spring:
        return 'SPRING';
      case CourseTerm.unknown:
        return null;
    }
  }

  static CourseTerm? fromApiValue(String? raw) {
    switch ((raw ?? '').trim().toUpperCase()) {
      case 'FALL':
        return CourseTerm.fall;
      case 'SPRING':
        return CourseTerm.spring;
      case '':
        return null;
      default:
        return CourseTerm.unknown;
    }
  }
}

enum PeriodType { sem, sum }

enum DayType { publicHoliday, religiousHoliday, universityAdminHoliday }

enum TemplateFileFormat {
  docx,
  pdf;

  static TemplateFileFormat fromApiValue(String? raw, {String? filePath}) {
    final normalized = (raw ?? '').trim().toLowerCase();
    if (normalized == 'pdf') return TemplateFileFormat.pdf;
    if (normalized == 'docx') return TemplateFileFormat.docx;
    if ((filePath ?? '').trim().toLowerCase().endsWith('.pdf')) {
      return TemplateFileFormat.pdf;
    }
    return TemplateFileFormat.docx;
  }
}

enum TemplateCategory {
  applicationForm,
  petition,
  guide,
  reportTr,
  reportEn,
  other;

  String get apiValue {
    switch (this) {
      case TemplateCategory.applicationForm:
        return 'application_form';
      case TemplateCategory.petition:
        return 'petition';
      case TemplateCategory.guide:
        return 'guide';
      case TemplateCategory.reportTr:
        return 'report_tr';
      case TemplateCategory.reportEn:
        return 'report_en';
      case TemplateCategory.other:
        return 'other';
    }
  }

  String get displayLabel {
    switch (this) {
      case TemplateCategory.applicationForm:
        return 'Başvuru Formu';
      case TemplateCategory.petition:
        return 'Dilekçe';
      case TemplateCategory.guide:
        return 'Yazım Kılavuzu';
      case TemplateCategory.reportTr:
        return 'Rapor (TR)';
      case TemplateCategory.reportEn:
        return 'Rapor (EN)';
      case TemplateCategory.other:
        return 'Diğer';
    }
  }

  static TemplateCategory fromApiValue(String? raw) {
    final normalized = (raw ?? '').trim().toLowerCase();
    for (final cat in TemplateCategory.values) {
      if (cat.apiValue == normalized) return cat;
    }
    return TemplateCategory.other;
  }
}

enum AssistantStatus {
  answered,
  conflictDetected,
  outOfScope,
  eligibilityRedirect,
  promptInjectionBlocked,
}

class HeroBannerItem {
  const HeroBannerItem({
    required this.id,
    required this.badge,
    required this.title,
    required this.subtitle,
    required this.ctaLabel,
    required this.targetTabIndex,
    this.isCrimsonAccent = false,
  });

  final String id;
  final String badge;
  final String title;
  final String subtitle;
  final String ctaLabel;
  final int targetTabIndex;
  final bool isCrimsonAccent;
}

class AnnouncementItem {
  const AnnouncementItem({
    required this.id,
    required this.title,
    required this.summary,
    required this.dateLabel,
    required this.referenceTag,
    required this.isStudentCategory,
  });

  final String id;
  final String title;
  final String summary;
  final String dateLabel;
  final String referenceTag;
  final bool isStudentCategory;
}

class ProcessStepItem {
  const ProcessStepItem({
    required this.stepNumber,
    required this.title,
    required this.subtitle,
    required this.tag,
    required this.icon,
    required this.targetTabIndex,
    required this.accentColor,
  });

  final int stepNumber;
  final String title;
  final String subtitle;
  final String tag;
  final IconData icon;
  final int targetTabIndex;
  final Color accentColor;
}

class RuleHighlightItem {
  const RuleHighlightItem({
    required this.id,
    required this.title,
    required this.shortLine,
    required this.detailText,
    required this.decisionRef,
    required this.icon,
  });

  final String id;
  final String title;
  final String shortLine;
  final String detailText;
  final String decisionRef;
  final IconData icon;
}

class CourseSnapshotModel {
  const CourseSnapshotModel({
    required this.detected,
    this.courseCode,
    this.courseName,
    this.grade,
    this.passedAcademicYearIndex,
    this.passedTerm,
    this.termLabel,
    this.confidence = ConfidenceLevel.low,
    this.retakeDetected = false,
    this.retakeNote,
  });

  final bool detected;
  final String? courseCode;
  final String? courseName;
  final String? grade;
  final int? passedAcademicYearIndex;
  final CourseTerm? passedTerm;
  final String? termLabel;
  final ConfidenceLevel confidence;
  final bool retakeDetected;
  final String? retakeNote;

  factory CourseSnapshotModel.fromJson(Map<String, dynamic> json) {
    return CourseSnapshotModel(
      detected: json['detected'] as bool? ?? false,
      courseCode: json['course_code'] as String?,
      courseName: json['course_name'] as String?,
      grade: json['grade'] as String?,
      passedAcademicYearIndex:
          (json['passed_academic_year_index'] as num?)?.toInt(),
      passedTerm: CourseTerm.fromApiValue(json['passed_term'] as String?),
      termLabel: json['term_label'] as String?,
      confidence:
          ConfidenceLevel.fromApiValue(json['confidence'] as String?),
      retakeDetected: json['retake_detected'] as bool? ?? false,
      retakeNote: json['retake_note'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return <String, dynamic>{
      'detected': detected,
      'course_code': courseCode,
      'course_name': courseName,
      'grade': grade,
      'passed_academic_year_index': passedAcademicYearIndex,
      'passed_term': passedTerm?.apiValue,
      'term_label': termLabel,
      'confidence': confidence.apiValue,
      'retake_detected': retakeDetected,
      'retake_note': retakeNote,
    };
  }

  CourseSnapshotModel copyWith({
    bool? detected,
    String? courseCode,
    String? courseName,
    String? grade,
    int? passedAcademicYearIndex,
    CourseTerm? passedTerm,
    String? termLabel,
    ConfidenceLevel? confidence,
    bool? retakeDetected,
    String? retakeNote,
    bool clearCourseFields = false,
  }) {
    return CourseSnapshotModel(
      detected: detected ?? this.detected,
      courseCode: clearCourseFields ? null : (courseCode ?? this.courseCode),
      courseName: clearCourseFields ? null : (courseName ?? this.courseName),
      grade: clearCourseFields ? null : (grade ?? this.grade),
      passedAcademicYearIndex: clearCourseFields
          ? null
          : (passedAcademicYearIndex ?? this.passedAcademicYearIndex),
      passedTerm: clearCourseFields ? null : (passedTerm ?? this.passedTerm),
      termLabel: clearCourseFields ? null : (termLabel ?? this.termLabel),
      confidence: confidence ?? this.confidence,
      retakeDetected:
          clearCourseFields ? false : (retakeDetected ?? this.retakeDetected),
      retakeNote: clearCourseFields ? null : (retakeNote ?? this.retakeNote),
    );
  }
}

class TranscriptSnapshotModel {
  const TranscriptSnapshotModel({
    required this.currentClassYear,
    required this.classYearConfidence,
    required this.isg1,
    required this.isg2,
    this.onlyInternshipRemaining = false,
  });

  factory TranscriptSnapshotModel.fromJson(Map<String, dynamic> json) {
    return TranscriptSnapshotModel(
      currentClassYear: (json['current_class_year'] as num?)?.toInt() ?? 1,
      classYearConfidence: ConfidenceLevel.fromApiValue(
        json['class_year_confidence'] as String?,
      ),
      isg1: CourseSnapshotModel.fromJson(
        (json['isg1'] as Map<String, dynamic>?) ?? const <String, dynamic>{},
      ),
      isg2: CourseSnapshotModel.fromJson(
        (json['isg2'] as Map<String, dynamic>?) ?? const <String, dynamic>{},
      ),
      onlyInternshipRemaining:
          json['only_internship_remaining'] as bool? ?? false,
    );
  }

  Map<String, dynamic> toJson() {
    return <String, dynamic>{
      'current_class_year': currentClassYear,
      'class_year_confidence': classYearConfidence.apiValue,
      'isg1': isg1.toJson(),
      'isg2': isg2.toJson(),
      'only_internship_remaining': onlyInternshipRemaining,
    };
  }

  final int currentClassYear;
  final ConfidenceLevel classYearConfidence;
  final CourseSnapshotModel isg1;
  final CourseSnapshotModel isg2;
  final bool onlyInternshipRemaining;

  TranscriptSnapshotModel copyWith({
    int? currentClassYear,
    ConfidenceLevel? classYearConfidence,
    CourseSnapshotModel? isg1,
    CourseSnapshotModel? isg2,
    bool? onlyInternshipRemaining,
  }) {
    return TranscriptSnapshotModel(
      currentClassYear: currentClassYear ?? this.currentClassYear,
      classYearConfidence: classYearConfidence ?? this.classYearConfidence,
      isg1: isg1 ?? this.isg1,
      isg2: isg2 ?? this.isg2,
      onlyInternshipRemaining:
          onlyInternshipRemaining ?? this.onlyInternshipRemaining,
    );
  }
}

class TranscriptAnalyzeResultModel {
  const TranscriptAnalyzeResultModel({
    required this.fileName,
    required this.sourceFormat,
    required this.parserSnapshot,
    required this.rawParserSnapshotJson,
    required this.analysisHash,
    required this.transcriptAnalysisToken,
    required this.tokenExpiresInSeconds,
    required this.requiresStudentConfirmation,
    required this.lowConfidenceFields,
    required this.warnings,
  });

  factory TranscriptAnalyzeResultModel.fromJson(
    Map<String, dynamic> json, {
    required String fileName,
  }) {
    final rawSnapshot = Map<String, dynamic>.from(
      (json['parser_snapshot'] as Map<String, dynamic>?) ??
          const <String, dynamic>{},
    );
    final lowConfidenceRaw =
        json['low_confidence_fields'] as List<dynamic>? ?? const [];
    final warningsRaw = json['warnings'] as List<dynamic>? ?? const [];

    return TranscriptAnalyzeResultModel(
      fileName: fileName,
      sourceFormat:
          TranscriptSourceFormat.fromApiValue(json['source_format'] as String?),
      parserSnapshot: TranscriptSnapshotModel.fromJson(rawSnapshot),
      rawParserSnapshotJson: rawSnapshot,
      analysisHash: json['analysis_hash'] as String? ?? '',
      transcriptAnalysisToken:
          json['transcript_analysis_token'] as String? ?? '',
      tokenExpiresInSeconds:
          (json['token_expires_in_seconds'] as num?)?.toInt() ?? 900,
      requiresStudentConfirmation:
          json['requires_student_confirmation'] as bool? ?? true,
      lowConfidenceFields: lowConfidenceRaw.map((e) => e.toString()).toList(),
      warnings: warningsRaw.map((e) => e.toString()).toList(),
    );
  }

  final String fileName;
  final TranscriptSourceFormat sourceFormat;
  final TranscriptSnapshotModel parserSnapshot;
  final Map<String, dynamic> rawParserSnapshotJson;
  final String analysisHash;
  final String transcriptAnalysisToken;
  final int tokenExpiresInSeconds;
  final bool requiresStudentConfirmation;
  final List<String> lowConfidenceFields;
  final List<String> warnings;
}

class TranscriptSampleProfile {
  const TranscriptSampleProfile({
    required this.id,
    required this.label,
    required this.subtitle,
    required this.sourceFormat,
    required this.fileName,
    required this.fileSizeKb,
    required this.snapshot,
    required this.warnings,
  });

  final String id;
  final String label;
  final String subtitle;
  final TranscriptSourceFormat sourceFormat;
  final String fileName;
  final int fileSizeKb;
  final TranscriptSnapshotModel snapshot;
  final List<String> warnings;
}

class PeriodEvaluationModel {
  const PeriodEvaluationModel({
    required this.periodId,
    required this.academicYearIndex,
    required this.periodType,
    required this.status,
    required this.maxCountInfo,
    required this.reason,
    this.overriddenBy,
  });

  factory PeriodEvaluationModel.fromJson(Map<String, dynamic> json) {
    final rawType = (json['period_type'] as String?)?.trim().toUpperCase();
    return PeriodEvaluationModel(
      periodId: json['period_id'] as String? ?? '',
      academicYearIndex: (json['academic_year_index'] as num?)?.toInt() ?? 0,
      periodType: rawType == 'SEM' ? PeriodType.sem : PeriodType.sum,
      status: EligibilityStatus.fromApiValue(json['status'] as String?),
      maxCountInfo: (json['max_count_info'] as num?)?.toInt() ?? 0,
      reason: json['reason'] as String? ?? '',
      overriddenBy: json['overridden_by'] as String?,
    );
  }

  final String periodId;
  final int academicYearIndex;
  final PeriodType periodType;
  final EligibilityStatus status;
  final int maxCountInfo;
  final String reason;
  final String? overriddenBy;
}

class EligibilityResultModel {
  const EligibilityResultModel({
    required this.ruleVersion,
    required this.overallStatus,
    required this.activeProfileLabel,
    required this.studentConfirmed,
    required this.studentDeclared,
    required this.modifiedFields,
    required this.documentAuthorized,
    required this.eligiblePeriodIds,
    required this.periods,
    required this.warnings,
    required this.informationalLimitsNote,
    this.ruleSetId,
    this.activeProfile,
    this.declarationBadge,
    this.documentAuthorizationToken,
    this.documentTokenExpiresInSeconds,
    this.assumptions = const [],
    this.commissionGuidance,
  });

  factory EligibilityResultModel.fromJson(Map<String, dynamic> json) {
    final rawProfile = (json['active_profile'] as String? ?? 'NONE').trim().toUpperCase();
    final modifiedRaw = json['modified_fields'] as List<dynamic>? ?? const [];
    final eligibleIdsRaw =
        json['eligible_period_ids'] as List<dynamic>? ?? const [];
    final periodsRaw = json['periods'] as List<dynamic>? ?? const [];
    final assumptionsRaw = json['assumptions'] as List<dynamic>? ?? const [];
    final warningsRaw = json['warnings'] as List<dynamic>? ?? const [];

    return EligibilityResultModel(
      ruleSetId: json['rule_set_id'] as String?,
      ruleVersion: json['rule_version'] as String? ?? '',
      overallStatus:
          EligibilityStatus.fromApiValue(json['overall_status'] as String?),
      activeProfile: rawProfile,
      activeProfileLabel: _profileLabel(rawProfile),
      studentConfirmed: json['student_confirmed'] as bool? ?? false,
      studentDeclared: json['student_declared'] as bool? ?? false,
      modifiedFields: modifiedRaw.map((e) => e.toString()).toList(),
      declarationBadge: json['declaration_badge'] as String?,
      documentAuthorized: json['document_authorized'] as bool? ?? false,
      documentAuthorizationToken:
          json['document_authorization_token'] as String?,
      documentTokenExpiresInSeconds:
          (json['document_token_expires_in_seconds'] as num?)?.toInt(),
      eligiblePeriodIds: eligibleIdsRaw.map((e) => e.toString()).toList(),
      periods: periodsRaw
          .map((e) => PeriodEvaluationModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      assumptions: assumptionsRaw.map((e) => e.toString()).toList(),
      warnings: warningsRaw.map((e) => e.toString()).toList(),
      informationalLimitsNote:
          json['informational_limits_note'] as String? ?? '',
      commissionGuidance: json['commission_guidance'] as String?,
    );
  }

  static String _profileLabel(String profile) {
    switch (profile) {
      case 'ISG2':
        return 'İSG-1 + İSG-2 Tam Profili';
      case 'ISG1':
        return 'Yalnızca İSG-1 Profili';
      case 'CONDITIONAL_ISG2':
        return 'Koşullu İSG-2 Profili (Devam Eden Ders)';
      case 'CONDITIONAL_ISG1':
        return 'Koşullu İSG-1 Profili (Devam Eden Ders)';
      case 'REVIEW_REQUIRED':
        return 'Komisyon İncelemesi Gerekli';
      case 'NONE':
      default:
        return 'İSG Şartı Sağlanmadı';
    }
  }

  final String? ruleSetId;
  final String ruleVersion;
  final EligibilityStatus overallStatus;
  final String? activeProfile;
  final String activeProfileLabel;
  final bool studentConfirmed;
  final bool studentDeclared;
  final List<String> modifiedFields;
  final String? declarationBadge;
  final bool documentAuthorized;
  final String? documentAuthorizationToken;
  final int? documentTokenExpiresInSeconds;
  final List<String> eligiblePeriodIds;
  final List<PeriodEvaluationModel> periods;
  final List<String> assumptions;
  final List<String> warnings;
  final String informationalLimitsNote;
  final String? commissionGuidance;
}

class AcademicPeriodModel {
  const AcademicPeriodModel({
    required this.id,
    required this.academicYear,
    required this.academicYearIndex,
    required this.periodType,
    required this.startDate,
    required this.endDate,
    required this.internshipStartDate,
    required this.internshipEndDate,
  });

  factory AcademicPeriodModel.fromJson(Map<String, dynamic> json) {
    final rawType = (json['period_type'] as String? ?? 'SUM').trim().toUpperCase();
    return AcademicPeriodModel(
      id: json['id'] as String,
      academicYear: json['academic_year'] as String,
      academicYearIndex: (json['academic_year_index'] as num).toInt(),
      periodType: rawType == 'SEM' ? PeriodType.sem : PeriodType.sum,
      startDate: DateTime.parse(json['start_date'] as String),
      endDate: DateTime.parse(json['end_date'] as String),
      internshipStartDate: DateTime.parse(json['internship_start_date'] as String),
      internshipEndDate: DateTime.parse(json['internship_end_date'] as String),
    );
  }

  final String id;
  final String academicYear;
  final int academicYearIndex;
  final PeriodType periodType;
  final DateTime startDate;
  final DateTime endDate;
  final DateTime internshipStartDate;
  final DateTime internshipEndDate;

  String get displayLabel {
    final typeText = periodType == PeriodType.sem ? 'Sömestr' : 'Yaz';
    return '$academicYearIndex. Sınıf $typeText ($id)';
  }
}

class CalendarHolidayModel {
  const CalendarHolidayModel({
    required this.id,
    required this.date,
    required this.name,
    required this.dayType,
    required this.isHalfDay,
    this.isWorkdayOverride = false,
    required this.source,
  });

  factory CalendarHolidayModel.fromJson(Map<String, dynamic> json) {
    final rawDayType = (json['day_type'] as String? ?? 'PUBLIC_HOLIDAY')
        .trim()
        .toUpperCase();
    final DayType parsedDayType;
    switch (rawDayType) {
      case 'RELIGIOUS_HOLIDAY':
        parsedDayType = DayType.religiousHoliday;
      case 'UNIVERSITY_ADMIN_HOLIDAY':
        parsedDayType = DayType.universityAdminHoliday;
      case 'PUBLIC_HOLIDAY':
      default:
        parsedDayType = DayType.publicHoliday;
    }
    return CalendarHolidayModel(
      id: json['id'] as String,
      date: DateTime.parse(json['date'] as String),
      name: json['name'] as String,
      dayType: parsedDayType,
      isHalfDay: json['is_half_day'] as bool? ?? false,
      isWorkdayOverride: json['is_workday_override'] as bool? ?? false,
      source: json['source'] as String? ?? '',
    );
  }

  final String id;
  final DateTime date;
  final String name;
  final DayType dayType;
  final bool isHalfDay;
  final bool isWorkdayOverride;
  final String source;

  bool get countsAsWorkday => isHalfDay || isWorkdayOverride;

  String get dayTypeLabel {
    switch (dayType) {
      case DayType.publicHoliday:
        return 'Resmî Tatil';
      case DayType.religiousHoliday:
        return 'Dinî Tatil';
      case DayType.universityAdminHoliday:
        return 'Üniversite Tatili';
    }
  }
}

class HolidayImpactModel {
  const HolidayImpactModel({
    required this.date,
    required this.name,
    required this.isHalfDay,
    required this.countedAsWorkday,
    required this.note,
  });

  factory HolidayImpactModel.fromJson(Map<String, dynamic> json) {
    return HolidayImpactModel(
      date: DateTime.parse(json['date'] as String),
      name: json['name'] as String,
      isHalfDay: json['is_half_day'] as bool? ?? false,
      countedAsWorkday: json['counted_as_workday'] as bool? ?? false,
      note: json['note'] as String? ?? '',
    );
  }

  final DateTime date;
  final String name;
  final bool isHalfDay;
  final bool countedAsWorkday;
  final String note;
}

class DateCalculationResultModel {
  const DateCalculationResultModel({
    required this.startDate,
    required this.effectiveStartDate,
    required this.endDate,
    required this.targetWorkDays,
    required this.countedWorkDays,
    required this.calendarDaysSpan,
    required this.workdayMode,
    required this.excludedHolidays,
    required this.halfDayHolidays,
    required this.outsideOfficialWindow,
    required this.warnings,
    this.periodId,
  });

  factory DateCalculationResultModel.fromJson(Map<String, dynamic> json) {
    final excludedRaw = json['excluded_holidays'] as List<dynamic>? ?? const [];
    final halfDayRaw = json['half_day_holidays'] as List<dynamic>? ?? const [];
    final warningsRaw = json['warnings'] as List<dynamic>? ?? const [];
    return DateCalculationResultModel(
      startDate: DateTime.parse(json['start_date'] as String),
      effectiveStartDate: DateTime.parse(json['effective_start_date'] as String),
      endDate: DateTime.parse(json['end_date'] as String),
      targetWorkDays: (json['target_work_days'] as num).toInt(),
      countedWorkDays: (json['counted_work_days'] as num).toInt(),
      calendarDaysSpan: (json['calendar_days_span'] as num).toInt(),
      workdayMode: (json['workday_mode_requested'] as num?)?.toInt() ?? 5,
      excludedHolidays: excludedRaw
          .map((e) => HolidayImpactModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      halfDayHolidays: halfDayRaw
          .map((e) => HolidayImpactModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      periodId: json['period_id'] as String?,
      outsideOfficialWindow: json['outside_official_window'] as bool? ?? false,
      warnings: warningsRaw.map((e) => e.toString()).toList(),
    );
  }

  final DateTime startDate;
  final DateTime effectiveStartDate;
  final DateTime endDate;
  final int targetWorkDays;
  final int countedWorkDays;
  final int calendarDaysSpan;
  final int workdayMode;
  final List<HolidayImpactModel> excludedHolidays;
  final List<HolidayImpactModel> halfDayHolidays;
  final String? periodId;
  final bool outsideOfficialWindow;
  final List<String> warnings;
}

class DocumentTemplateOption {
  const DocumentTemplateOption({
    required this.id,
    required this.templateKey,
    required this.name,
    required this.version,
    required this.filePath,
    required this.fileFormat,
    required this.isFillable,
    required this.supportsPdfOverlay,
    required this.category,
    required this.description,
    this.placeholders = const [],
    this.checksum,
    this.sourceUrl,
  });

  factory DocumentTemplateOption.fromJson(
    Map<String, dynamic> json, {
    String? fallbackDescription,
  }) {
    final filePath = json['file_path'] as String? ?? '';
    final templateKey = json['template_key'] as String;
    final category = TemplateCategory.fromApiValue(json['category'] as String?);
    final fileFormat = TemplateFileFormat.fromApiValue(
      json['file_format'] as String?,
      filePath: filePath,
    );
    final placeholdersRaw =
        json['placeholders_json'] as List<dynamic>? ?? const [];
    final rawDescription = (json['description'] as String?)?.trim();
    final description = (rawDescription != null && rawDescription.isNotEmpty)
        ? rawDescription
        : (fallbackDescription ??
            '${category.displayLabel} resmî şablon belgesi.');

    return DocumentTemplateOption(
      id: json['id'] as String,
      templateKey: templateKey,
      name: json['name'] as String,
      version: json['version'] as String? ?? '1.0.0',
      filePath: filePath,
      fileFormat: fileFormat,
      isFillable: json['is_fillable'] as bool? ?? false,
      supportsPdfOverlay: json['supports_pdf_overlay'] as bool? ?? false,
      category: category,
      description: description,
      placeholders: placeholdersRaw.map((e) => e.toString()).toList(),
      checksum: json['checksum'] as String?,
      sourceUrl: json['source_url'] as String?,
    );
  }

  final String id;
  final String templateKey;
  final String name;
  final String version;
  final String filePath;
  final TemplateFileFormat fileFormat;
  final bool isFillable;
  final bool supportsPdfOverlay;
  final TemplateCategory category;
  final String description;
  final List<String> placeholders;
  final String? checksum;
  final String? sourceUrl;

  int get placeholdersCount => placeholders.length;

  String get versionLabel =>
      version.startsWith('v') ? version : 'v$version';

  String get formatLabel {
    if (supportsPdfOverlay) return 'PDF Overlay';
    if (isFillable && fileFormat == TemplateFileFormat.docx) return 'DOCX / PDF';
    return fileFormat == TemplateFileFormat.pdf ? 'PDF' : 'DOCX';
  }

  String get fileExtension =>
      fileFormat == TemplateFileFormat.pdf ? 'pdf' : 'docx';

  String get downloadFileName =>
      '${templateKey}_v${version.replaceFirst(RegExp('^v'), '')}.$fileExtension';
}

class CitationModel {
  const CitationModel({
    required this.sourceTitle,
    required this.articleNo,
    required this.priority,
    required this.sourceVersion,
  });

  final String sourceTitle;
  final String articleNo;
  final int priority;
  final String sourceVersion;
}

class AssistantMessageModel {
  const AssistantMessageModel({
    required this.id,
    required this.isUser,
    required this.text,
    required this.status,
    this.citations = const [],
    this.conflictDetected = false,
    this.redirectToTranscript = false,
  });

  final String id;
  final bool isUser;
  final String text;
  final AssistantStatus status;
  final List<CitationModel> citations;
  final bool conflictDetected;
  final bool redirectToTranscript;
}

class RuleMatrixRowModel {
  const RuleMatrixRowModel({
    required this.profileId,
    required this.profileLabel,
    required this.overallStatus,
    required this.periods,
  });

  final String profileId;
  final String profileLabel;
  final EligibilityStatus overallStatus;
  final List<PeriodEvaluationModel> periods;
}

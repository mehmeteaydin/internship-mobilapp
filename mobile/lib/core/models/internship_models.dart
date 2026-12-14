import 'package:flutter/material.dart';

enum EligibilityStatus { eligible, reviewRequired, notEligible }

enum ConfidenceLevel { high, medium, low }

enum TranscriptSourceFormat { eDevlet, obs, unknown }

enum CourseTerm { fall, spring, unknown }

enum PeriodType { sem, sum }

enum DayType { publicHoliday, religiousHoliday, universityAdminHoliday }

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
  }) {
    return CourseSnapshotModel(
      detected: detected ?? this.detected,
      courseCode: courseCode ?? this.courseCode,
      courseName: courseName ?? this.courseName,
      grade: grade ?? this.grade,
      passedAcademicYearIndex:
          passedAcademicYearIndex ?? this.passedAcademicYearIndex,
      passedTerm: passedTerm ?? this.passedTerm,
      termLabel: termLabel ?? this.termLabel,
      confidence: confidence ?? this.confidence,
      retakeDetected: retakeDetected ?? this.retakeDetected,
      retakeNote: retakeNote ?? this.retakeNote,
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
    this.declarationBadge,
    this.documentTokenExpiresInSeconds,
    this.commissionGuidance,
  });

  final String ruleVersion;
  final EligibilityStatus overallStatus;
  final String activeProfileLabel;
  final bool studentConfirmed;
  final bool studentDeclared;
  final List<String> modifiedFields;
  final String? declarationBadge;
  final bool documentAuthorized;
  final int? documentTokenExpiresInSeconds;
  final List<String> eligiblePeriodIds;
  final List<PeriodEvaluationModel> periods;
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
    required this.source,
  });

  final String id;
  final DateTime date;
  final String name;
  final DayType dayType;
  final bool isHalfDay;
  final String source;
}

class HolidayImpactModel {
  const HolidayImpactModel({
    required this.date,
    required this.name,
    required this.isHalfDay,
    required this.countedAsWorkday,
    required this.note,
  });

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
    required this.templateKey,
    required this.name,
    required this.version,
    required this.formatLabel,
    required this.description,
    required this.placeholdersCount,
    required this.supportsPdfOverlay,
  });

  final String templateKey;
  final String name;
  final String version;
  final String formatLabel;
  final String description;
  final int placeholdersCount;
  final bool supportsPdfOverlay;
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

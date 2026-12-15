import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';

/// Erciyes Üniversitesi Mühendislik Fakültesi v3.1.0 resmî verileri ve örnek akışları.
abstract final class ErciyesMockData {
  static const List<HeroBannerItem> heroBanners = [
    HeroBannerItem(
      id: 'hero-1',
      badge: 'KURAL SETİ v3.1.0 · AKTİF',
      title: '2026–2027 Staj Uygunluk ve Başvuru Rehberi',
      subtitle:
          'e-Devlet veya OBİSİS transkriptinizi yalnızca RAM üzerinde analiz edin; uygun dönemlerinizi saniyeler içinde görün.',
      ctaLabel: 'Transkript Analiz Et',
      targetTabIndex: 0,
    ),
    HeroBannerItem(
      id: 'hero-2',
      badge: 'KARAR 2026/02 · KRİTİK SÜRE',
      title: 'SGK Girişi İçin En Az 10 İş Günü Önce Başvurun',
      subtitle:
          'Resmî ve dinî tatilleri otomatik düşen iş günü hesaplayıcı ile bitiş tarihinizi ve son teslim gününüzü doğrulayın.',
      ctaLabel: 'İş Günü Hesapla',
      targetTabIndex: 1,
      isCrimsonAccent: true,
    ),
    HeroBannerItem(
      id: 'hero-3',
      badge: 'ZERO-RETENTION GÜVENCESİ',
      title: 'Tek Tıkla Resmi Erciyes Staj Formlarını Üretin',
      subtitle:
          'Uygunluk onayı sonrası Zorunlu Staj Formu ve Kontrol Formunu üretin; ayrıca tüm 15 resmî dilekçe, kılavuz ve TR/EN rapor şablonlarını indirin.',
      ctaLabel: 'Belgeleri Görüntüle',
      targetTabIndex: 3,
    ),
  ];

  static const List<AnnouncementItem> generalAnnouncements = [
    AnnouncementItem(
      id: 'gen-1',
      title: '2026–2027 Yaz ve Sömestr Staj Pencereleri İlan Edildi',
      summary:
          'Mühendislik Fakültesi 2026–2027 akademik yılı sömestr stajı 18 Ocak – 12 Şubat 2027, yaz stajı ise 21 Haziran – 04 Eylül 2027 tarihleri arasında yapılacaktır. Aktif ders ve sınav haftalarında staj yapılamaz.',
      dateLabel: '24 Kasım 2026',
      referenceTag: 'Karar 2026/08',
      isStudentCategory: false,
    ),
    AnnouncementItem(
      id: 'gen-2',
      title: 'Dijital Transkript Doğrulama ve Zero-Retention İlkesi',
      summary:
          'Uygunluk kontrolünde yalnızca e-Devlet barkodlu dijital PDF veya OBİSİS metin katmanlı transkript PDF dosyaları kabul edilir. Taranmış fotoğraf veya kâğıt çıktılar sistem tarafından reddedilir.',
      dateLabel: '18 Kasım 2026',
      referenceTag: 'Karar 2026/01',
      isStudentCategory: false,
    ),
    AnnouncementItem(
      id: 'gen-3',
      title: 'Yarım Gün Tatiller (Arefe ve 28 Ekim) İş Günü Hesabı',
      summary:
          'Komisyon kararı uyarınca Ramazan/Kurban Bayramı Arefe günleri ve 28 Ekim Cumhuriyet Bayramı arifesi staj iş günü hesabında 1 tam iş günü olarak sayılmaktadır.',
      dateLabel: '15 Ekim 2026',
      referenceTag: 'Karar 2026/03',
      isStudentCategory: false,
    ),
  ];

  static const List<AnnouncementItem> studentAnnouncements = [
    AnnouncementItem(
      id: 'stu-1',
      title: 'Başvuru Evrakları İçin 10 İş Günü Önceden Teslim Şartı',
      summary:
          'SGK sigorta giriş işlemlerinin yetişebilmesi için onaylı başvuru ve kontrol formlarının staj başlangıç tarihinden en az 10 iş günü önce bölüm sekreterliğine teslim edilmesi zorunludur.',
      dateLabel: '28 Kasım 2026',
      referenceTag: 'Karar 2026/02',
      isStudentCategory: true,
    ),
    AnnouncementItem(
      id: 'stu-2',
      title: 'Cumartesi Çalışma Modu İçin Ön Onaylı Firma Yazısı Gerekir',
      summary:
          'Varsayılan staj düzeni haftada 5 iş günüdür (Pazartesi–Cuma). Cumartesi günlerinin sayılabilmesi için firmanın kaşeli/imzalı Cumartesi çalışma yazısı ve komisyon ön onayı şarttır.',
      dateLabel: '20 Kasım 2026',
      referenceTag: 'Karar 2026/04',
      isStudentCategory: true,
    ),
    AnnouncementItem(
      id: 'stu-3',
      title: 'Staj Defteri ve Kapalı Zarf Değerlendirme Teslim Takvimi',
      summary:
          'Tamamlanan stajlara ait defterler ve işyeri değerlendirme formları, yeni akademik dönemin başlamasını takip eden ilk 10 iş günü içinde staj komisyonuna teslim edilmelidir.',
      dateLabel: '10 Kasım 2026',
      referenceTag: 'Karar 2026/06',
      isStudentCategory: true,
    ),
  ];

  static const List<ProcessStepItem> processSteps = [
    ProcessStepItem(
      stepNumber: 1,
      title: 'Transkripti Yükle',
      subtitle: 'e-Devlet / OBİSİS dijital PDF (≤ 5 MB) RAM içinde analiz edilir.',
      tag: 'ADIM 1 · ANALİZ',
      icon: Icons.upload_file_rounded,
      targetTabIndex: 0,
      accentColor: ErciyesColors.navyDeep,
    ),
    ProcessStepItem(
      stepNumber: 2,
      title: 'İş Gününü Hesapla',
      subtitle: 'Resmî tatilleri düşerek başlangıç, bitiş ve 10 gün kuralını kontrol et.',
      tag: 'ADIM 2 · TAKVİM',
      icon: Icons.event_available_rounded,
      targetTabIndex: 1,
      accentColor: ErciyesColors.crestBlue,
    ),
    ProcessStepItem(
      stepNumber: 3,
      title: 'Resmî Formu Üret',
      subtitle: 'HMAC yetkili Zorunlu Staj Formu ve Kontrol Formunu anında indir.',
      tag: 'ADIM 3 · BELGE',
      icon: Icons.description_rounded,
      targetTabIndex: 3,
      accentColor: Color(0xFF1F4E79),
    ),
    ProcessStepItem(
      stepNumber: 4,
      title: 'Mevzuatı Danış',
      subtitle: 'Yönerge ve Komisyon Kararlarına dayalı kaynaklı yanıtlar al.',
      tag: 'ADIM 4 · ASİSTAN',
      icon: Icons.menu_book_rounded,
      targetTabIndex: 4,
      accentColor: Color(0xFF234B6E),
    ),
  ];

  static const List<RuleHighlightItem> ruleHighlights = [
    RuleHighlightItem(
      id: 'rule-isg',
      title: 'İSG-1 ve İSG-2 Geçerlilik',
      shortLine: 'YZ 108 iki akademik yıl; YZ 310 süresiz geçerlidir.',
      detailText:
          'İSG-1 (YZ 108) geçildiği akademik yıl dahil toplam 2 akademik yıl boyunca geçerlidir. İSG-2 (YZ 310) geçildiği dönemi izleyen ilk uygun staj döneminden itibaren süresiz geçerlilik sağlar; geriye dönük uygulanmaz.',
      decisionRef: 'Staj Uygulama İlkeleri v3.1',
      icon: Icons.health_and_safety_rounded,
    ),
    RuleHighlightItem(
      id: 'rule-deadline',
      title: '10 İş Günü Kuralı',
      shortLine: 'Evraklar stajdan en az 10 iş günü önce teslim edilmelidir.',
      detailText:
          'SGK sigorta giriş işlemlerinin zamanında tamamlanabilmesi için zorunlu staj formu, kontrol formu ve ekleri staj başlangıç tarihinden en az 10 iş günü önce bölüm sekreterliğine teslim edilmelidir.',
      decisionRef: 'Karar 2026/02',
      icon: Icons.schedule_rounded,
    ),
    RuleHighlightItem(
      id: 'rule-engineer',
      title: 'Danışman Mühendis Şartı',
      shortLine: 'Kurumda en az 1 lisans mezunu mühendis bulunmalıdır.',
      detailText:
          'Staj yapılacak işletmede öğrenciye rehberlik edecek en az 1 lisans mezunu Bilgisayar, Yazılım, Elektrik-Elektronik veya Endüstri Mühendisi bulunması zorunludur.',
      decisionRef: 'Karar 2026/05',
      icon: Icons.engineering_rounded,
    ),
    RuleHighlightItem(
      id: 'rule-zero',
      title: 'Zero-Retention Gizlilik',
      shortLine: 'PDF dosyaları diske ve veritabanına kaydedilmez.',
      detailText:
          'Yüklenen transkript PDF dosyaları ve üretilen başvuru formları yalnızca sunucu belleğinde (RAM / tmpfs) işlenir; veritabanına kaydedilmez ve loglarda maskelenir.',
      decisionRef: 'Güvenlik Mimarisi',
      icon: Icons.verified_user_rounded,
    ),
  ];

  static const List<TranscriptSampleProfile> transcriptSamples = [
    TranscriptSampleProfile(
      id: 'sample-eligible-y3',
      label: '3. Sınıf · İSG-1 & İSG-2 Tam (Uygun)',
      subtitle: 'OBİSİS · YZ 108 (AA) ve YZ 310 (BA) geçilmiş',
      sourceFormat: TranscriptSourceFormat.obs,
      fileName: 'obisis_transkript_3sinif_2026.pdf',
      fileSizeKb: 412,
      snapshot: TranscriptSnapshotModel(
        currentClassYear: 3,
        classYearConfidence: ConfidenceLevel.high,
        isg1: CourseSnapshotModel(
          detected: true,
          courseCode: 'YZ 108',
          courseName: 'İş Sağlığı ve Güvenliği I',
          grade: 'AA',
          passedAcademicYearIndex: 1,
          passedTerm: CourseTerm.spring,
          termLabel: '2024-2025 Bahar',
          confidence: ConfidenceLevel.high,
        ),
        isg2: CourseSnapshotModel(
          detected: true,
          courseCode: 'YZ 310',
          courseName: 'İş Sağlığı ve Güvenliği II',
          grade: 'BA',
          passedAcademicYearIndex: 3,
          passedTerm: CourseTerm.fall,
          termLabel: '2026-2027 Güz',
          confidence: ConfidenceLevel.high,
        ),
        onlyInternshipRemaining: false,
      ),
      warnings: [],
    ),
    TranscriptSampleProfile(
      id: 'sample-review-y2',
      label: '2. Sınıf · İSG-1 + Komisyon İncelemesi',
      subtitle: 'e-Devlet · YZ 108 (CC), İSG-2 alınmamış',
      sourceFormat: TranscriptSourceFormat.eDevlet,
      fileName: 'edevlet_transkript_2sinif.pdf',
      fileSizeKb: 648,
      snapshot: TranscriptSnapshotModel(
        currentClassYear: 2,
        classYearConfidence: ConfidenceLevel.high,
        isg1: CourseSnapshotModel(
          detected: true,
          courseCode: 'YZ 108',
          courseName: 'İş Sağlığı ve Güvenliği I',
          grade: 'CC',
          passedAcademicYearIndex: 1,
          passedTerm: CourseTerm.spring,
          termLabel: '2025-2026 Bahar',
          confidence: ConfidenceLevel.high,
        ),
        isg2: CourseSnapshotModel(
          detected: false,
          confidence: ConfidenceLevel.medium,
        ),
        onlyInternshipRemaining: false,
      ),
      warnings: [
        'Y2_SUM dönemi Komisyon Kararı No: 2026/01 kapsamında inceleme gerektirir.',
      ],
    ),
    TranscriptSampleProfile(
      id: 'sample-not-eligible-y1',
      label: '1. Sınıf · İSG-1 Alınmamış (Uygun Değil)',
      subtitle: 'OBİSİS · İSG-1 (DD/Alınmadı) · Dönem kapalı',
      sourceFormat: TranscriptSourceFormat.obs,
      fileName: 'obisis_transkript_1sinif.pdf',
      fileSizeKb: 295,
      snapshot: TranscriptSnapshotModel(
        currentClassYear: 1,
        classYearConfidence: ConfidenceLevel.medium,
        isg1: CourseSnapshotModel(
          detected: true,
          courseCode: 'YZ 108',
          courseName: 'İş Sağlığı ve Güvenliği I',
          grade: 'FF',
          passedAcademicYearIndex: 1,
          passedTerm: CourseTerm.fall,
          termLabel: '2026-2027 Güz',
          confidence: ConfidenceLevel.high,
          retakeDetected: true,
          retakeNote: 'Ders başarısız (FF), tekrar gerekiyor.',
        ),
        isg2: CourseSnapshotModel(
          detected: false,
          confidence: ConfidenceLevel.high,
        ),
        onlyInternshipRemaining: false,
      ),
      warnings: [
        '1. sınıf güz/sömestr döneminde zorunlu staj yapılamaz.',
        'İSG-1 dersi başarıyla tamamlanmadan yaz stajı açılamaz.',
      ],
    ),
  ];

  static final List<AcademicPeriodModel> academicPeriods = [
    AcademicPeriodModel(
      id: 'Y1_SEM',
      academicYear: '2026-2027',
      academicYearIndex: 1,
      periodType: PeriodType.sem,
      startDate: DateTime(2027, 1, 18),
      endDate: DateTime(2027, 2, 12),
      internshipStartDate: DateTime(2027, 1, 18),
      internshipEndDate: DateTime(2027, 2, 12),
    ),
    AcademicPeriodModel(
      id: 'Y1_SUM',
      academicYear: '2026-2027',
      academicYearIndex: 1,
      periodType: PeriodType.sum,
      startDate: DateTime(2027, 6, 14),
      endDate: DateTime(2027, 9, 10),
      internshipStartDate: DateTime(2027, 6, 21),
      internshipEndDate: DateTime(2027, 9, 4),
    ),
    AcademicPeriodModel(
      id: 'Y2_SEM',
      academicYear: '2026-2027',
      academicYearIndex: 2,
      periodType: PeriodType.sem,
      startDate: DateTime(2027, 1, 18),
      endDate: DateTime(2027, 2, 12),
      internshipStartDate: DateTime(2027, 1, 18),
      internshipEndDate: DateTime(2027, 2, 12),
    ),
    AcademicPeriodModel(
      id: 'Y2_SUM',
      academicYear: '2026-2027',
      academicYearIndex: 2,
      periodType: PeriodType.sum,
      startDate: DateTime(2027, 6, 14),
      endDate: DateTime(2027, 9, 10),
      internshipStartDate: DateTime(2027, 6, 21),
      internshipEndDate: DateTime(2027, 9, 4),
    ),
    AcademicPeriodModel(
      id: 'Y3_SEM',
      academicYear: '2026-2027',
      academicYearIndex: 3,
      periodType: PeriodType.sem,
      startDate: DateTime(2027, 1, 18),
      endDate: DateTime(2027, 2, 12),
      internshipStartDate: DateTime(2027, 1, 18),
      internshipEndDate: DateTime(2027, 2, 12),
    ),
    AcademicPeriodModel(
      id: 'Y3_SUM',
      academicYear: '2026-2027',
      academicYearIndex: 3,
      periodType: PeriodType.sum,
      startDate: DateTime(2027, 6, 14),
      endDate: DateTime(2027, 9, 10),
      internshipStartDate: DateTime(2027, 6, 21),
      internshipEndDate: DateTime(2027, 9, 4),
    ),
    AcademicPeriodModel(
      id: 'Y4_SEM',
      academicYear: '2026-2027',
      academicYearIndex: 4,
      periodType: PeriodType.sem,
      startDate: DateTime(2027, 1, 18),
      endDate: DateTime(2027, 2, 12),
      internshipStartDate: DateTime(2027, 1, 18),
      internshipEndDate: DateTime(2027, 2, 12),
    ),
    AcademicPeriodModel(
      id: 'Y4_SUM',
      academicYear: '2026-2027',
      academicYearIndex: 4,
      periodType: PeriodType.sum,
      startDate: DateTime(2027, 6, 14),
      endDate: DateTime(2027, 9, 10),
      internshipStartDate: DateTime(2027, 6, 21),
      internshipEndDate: DateTime(2027, 9, 4),
    ),
    AcademicPeriodModel(
      id: 'Y5_SUM',
      academicYear: '2026-2027',
      academicYearIndex: 5,
      periodType: PeriodType.sum,
      startDate: DateTime(2027, 6, 14),
      endDate: DateTime(2027, 9, 10),
      internshipStartDate: DateTime(2027, 6, 21),
      internshipEndDate: DateTime(2027, 9, 4),
    ),
  ];

  static final List<CalendarHolidayModel> officialHolidays2027 = [
    CalendarHolidayModel(
      id: 'cal-2027-01-01',
      date: DateTime(2027, 1, 1),
      name: 'Yılbaşı',
      dayType: DayType.publicHoliday,
      isHalfDay: false,
      isWorkdayOverride: false,
      source: 'Resmî Gazete',
    ),
    CalendarHolidayModel(
      id: 'cal-2027-03-08',
      date: DateTime(2027, 3, 8),
      name: 'Ramazan Bayramı Arifesi',
      dayType: DayType.religiousHoliday,
      isHalfDay: true,
      isWorkdayOverride: true,
      source: 'Komisyon Kararı 2026/03',
    ),
    CalendarHolidayModel(
      id: 'cal-2027-04-23',
      date: DateTime(2027, 4, 23),
      name: 'Ulusal Egemenlik ve Çocuk Bayramı',
      dayType: DayType.publicHoliday,
      isHalfDay: false,
      isWorkdayOverride: false,
      source: 'Resmî Gazete',
    ),
    CalendarHolidayModel(
      id: 'cal-2027-05-19',
      date: DateTime(2027, 5, 19),
      name: "Atatürk'ü Anma, Gençlik ve Spor Bayramı",
      dayType: DayType.publicHoliday,
      isHalfDay: false,
      isWorkdayOverride: false,
      source: 'Resmî Gazete',
    ),
    CalendarHolidayModel(
      id: 'cal-2027-07-15',
      date: DateTime(2027, 7, 15),
      name: 'Demokrasi ve Millî Birlik Günü',
      dayType: DayType.publicHoliday,
      isHalfDay: false,
      isWorkdayOverride: false,
      source: 'Resmî Gazete',
    ),
    CalendarHolidayModel(
      id: 'cal-2027-08-30',
      date: DateTime(2027, 8, 30),
      name: 'Zafer Bayramı',
      dayType: DayType.publicHoliday,
      isHalfDay: false,
      isWorkdayOverride: false,
      source: 'Resmî Gazete',
    ),
    CalendarHolidayModel(
      id: 'cal-2027-10-28',
      date: DateTime(2027, 10, 28),
      name: 'Cumhuriyet Bayramı Arifesi',
      dayType: DayType.publicHoliday,
      isHalfDay: true,
      isWorkdayOverride: true,
      source: 'Komisyon Kararı 2026/03',
    ),
    CalendarHolidayModel(
      id: 'cal-2027-10-29',
      date: DateTime(2027, 10, 29),
      name: 'Cumhuriyet Bayramı',
      dayType: DayType.publicHoliday,
      isHalfDay: false,
      isWorkdayOverride: false,
      source: 'Resmî Gazete',
    ),
  ];

  static const List<DocumentTemplateOption> documentTemplates = [
    DocumentTemplateOption(
      id: 'tpl-erciyes-mandatory-v31',
      templateKey: 'erciyes_mandatory_internship_form',
      name: 'Erciyes Zorunlu Staj Formu (Resmî Şablon)',
      version: '3.1.0',
      filePath: 'assets/templates/erciyes_zorunlu_staj_formu_template.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: true,
      supportsPdfOverlay: false,
      category: TemplateCategory.applicationForm,
      checksum:
          'sha256:076c6c08649f6474d8bb76407435293cced3ef223dd06931dd9c7a0e4af4ab64',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/3f4e5c31-8120-4883-9041-bb15fd2aed36-1.docx',
      placeholders: [
        'academic_year',
        'address',
        'company_activity_area',
        'company_address',
        'company_email',
        'company_name',
        'company_phone',
        'email',
        'end_date',
        'phone',
        'start_date',
        'student_name',
        'student_no',
        'supervisor_email',
        'supervisor_name',
        'supervisor_phone',
        'supervisor_title',
        'weekly_work_days',
        'work_days',
      ],
      description:
          'Öğrenci ve kurum bilgilerini otomatik doldurarak DOCX/PDF üretilebilen resmî Erciyes Zorunlu Staj Formu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-control-v31',
      templateKey: 'erciyes_control_form',
      name: 'Erciyes Staj Başvuru Kontrol Formu',
      version: '3.1.0',
      filePath: 'assets/templates/staj_basvuru_kontrol_formu.pdf',
      fileFormat: TemplateFileFormat.pdf,
      isFillable: true,
      supportsPdfOverlay: true,
      category: TemplateCategory.applicationForm,
      checksum:
          'sha256:52fe8c7ee3b065ee519244ff7e620459e701c1db3827f47afdea5558350217ad',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/staj-basvuru-kontrol-formuu.pdf',
      placeholders: [
        'application_date',
        'checklist_company_agreement_box',
        'checklist_docs_box',
        'checklist_engineer_box',
        'checklist_rejected_resubmission_box',
        'checklist_same_company_approval_box',
        'has_previous_internship_no_box',
        'has_previous_internship_yes_box',
        'prev_internship_1_company',
        'prev_internship_1_days',
        'prev_internship_2_company',
        'prev_internship_2_days',
        'student_name',
        'student_no',
      ],
      description:
          'Önceki staj bilgisi, kontrol kutucukları ve öğrenci imzası alanları PDF overlay ile doldurulan resmî kontrol formu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-abroad-petition-v10',
      templateKey: 'erciyes_abroad_petition',
      name: 'Yurtdışı Staj Dilekçesi',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/staj_yurtdisi_dilekce.pdf',
      fileFormat: TemplateFileFormat.pdf,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.petition,
      checksum:
          'sha256:236b15c454c2a46d83e81b02dcd110e0faec29bd37a27e7938e9a3e06aab42ed',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/staj-yurtdisi-dilekce.pdf',
      description:
          'Yurtdışında staj yapacak öğrencilerin bölüm başkanlığına sunması gereken resmî dilekçe örneği.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-exemption-petition-v10',
      templateKey: 'erciyes_exemption_petition',
      name: 'Staj Muafiyet Dilekçesi',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/staj_muafiyet_dilekce.pdf',
      fileFormat: TemplateFileFormat.pdf,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.petition,
      checksum:
          'sha256:2cdbb59199d184d086b35841927a0bcd28cf68c4f1da1ae7c29540897c649fca',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/staj-muafiyet-dilekce.pdf',
      description:
          'Önceki çalışmaya dayalı staj muafiyeti başvuruları için resmî dilekçe formu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-report-guide-v10',
      templateKey: 'erciyes_report_writing_guide',
      name: 'Staj Raporu Yazım Kılavuzu',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/staj_raporu_yazim_kilavuzu.pdf',
      fileFormat: TemplateFileFormat.pdf,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.guide,
      checksum:
          'sha256:c569a2567cf478cea5376f6c7a4bec976b277504a1651e0843c6c28cc155801b',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/stajraporuyazimkilavuzu.pdf',
      description:
          'Yazılım Mühendisliği bölümü resmî staj raporu biçimlendirme ve yazım kuralları kılavuzu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-report-sample-tr-v10',
      templateKey: 'erciyes_report_sample_tr',
      name: 'Rapor Örneği (Türkçe)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/rapor_ornegi_tr.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportTr,
      checksum:
          'sha256:29d82e524f71533b886c26d5af2e2553611e25eb36e4a0b2441830f82e0be562',
      sourceUrl: 'https://ym.erciyes.edu.tr/Dosya/MainContent/rapor.docx',
      description: 'Türkçe staj defteri / raporu ana içerik şablonu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-cover-tr-v10',
      templateKey: 'erciyes_cover_tr',
      name: 'Dış Kapak (Türkçe)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/dis_kapak_tr.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportTr,
      checksum:
          'sha256:23efcefbf02e25b1e1a007656db52e06526762f3f25854946ce2a045826c82ae',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/f2d160d2-6e78-4389-b584-7872ddf5979d.docx',
      description: 'Türkçe staj raporu resmî dış kapak sayfası şablonu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-first-page-tr-v10',
      templateKey: 'erciyes_first_page_tr',
      name: 'Birinci Sayfa (Türkçe)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/birinci_sayfa_tr.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportTr,
      checksum:
          'sha256:7d503ae7f8588dd884c92c8447b1367f7df4cfaca4e6ef94e864f27bd918dcce',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/birinci-sayfa.docx',
      description:
          'Türkçe staj raporu birinci sayfa (öğrenci ve staj özeti) şablonu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-second-page-tr-v10',
      templateKey: 'erciyes_second_page_tr',
      name: 'İkinci Sayfa (Türkçe)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/ikinci_sayfa_tr.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportTr,
      checksum:
          'sha256:3f39f6d282eba292691541f1cc540fd29da3589c46cb368e2eef77aba131a845',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/49f59c10-89fa-4f73-9073-b45d7f4a164c.docx',
      description:
          'Türkçe staj raporu ikinci sayfa (devam ve değerlendirme) şablonu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-third-page-tr-v10',
      templateKey: 'erciyes_third_page_tr',
      name: 'Üçüncü Sayfa (Türkçe)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/ucuncu_sayfa_tr.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportTr,
      checksum:
          'sha256:3f399ae5d7c0a078ec522021674091e8318086255cda41bfbd9c95d632633399',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/ucuncu-sayfa.docx',
      description:
          'Türkçe staj raporu üçüncü sayfa (kurum onay ve sicil) şablonu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-report-sample-en-v10',
      templateKey: 'erciyes_report_sample_en',
      name: 'Rapor Örneği (İngilizce)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/rapor_ornegi_en.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportEn,
      checksum:
          'sha256:72853fdb2b71469e99ff1a2af80d46d2be3e2f882b4c33e125ccbb788dd03d98',
      sourceUrl: 'https://ym.erciyes.edu.tr/Dosya/MainContent/raporen.docx',
      description: 'İngilizce staj raporu ana içerik şablonu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-cover-en-v10',
      templateKey: 'erciyes_cover_en',
      name: 'Dış Kapak (İngilizce)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/dis_kapak_en.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportEn,
      checksum:
          'sha256:15ddf3cabcdb07a572063799efb3c4505920a9c5294181da63071872de623a5b',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/dis-kapaken.docx',
      description: 'İngilizce staj raporu dış kapak sayfası şablonu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-first-page-en-v10',
      templateKey: 'erciyes_first_page_en',
      name: 'Birinci Sayfa (İngilizce)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/birinci_sayfa_en.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportEn,
      checksum:
          'sha256:1e85ac7ce77ff7ef994edfa04da6f62f971a56c2979f4f74f7183f160eaa4b74',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/birinci-sayfaen.docx',
      description: 'İngilizce staj raporu birinci sayfa şablonu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-second-page-en-v10',
      templateKey: 'erciyes_second_page_en',
      name: 'İkinci Sayfa (İngilizce)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/ikinci_sayfa_en.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportEn,
      checksum:
          'sha256:a12ad3943e1a8c67fb8b21c3753438ffc33458b402e4be3fd00cdf85ca5f3ffd',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/ikinci-sayfaen.docx',
      description: 'İngilizce staj raporu ikinci sayfa şablonu.',
    ),
    DocumentTemplateOption(
      id: 'tpl-erciyes-third-page-en-v10',
      templateKey: 'erciyes_third_page_en',
      name: 'Üçüncü Sayfa (İngilizce)',
      version: '1.0.0',
      filePath: 'assets/templates/erciyes/ucuncu_sayfa_en.docx',
      fileFormat: TemplateFileFormat.docx,
      isFillable: false,
      supportsPdfOverlay: false,
      category: TemplateCategory.reportEn,
      checksum:
          'sha256:fa049fdf5099d7e2d82353265462455dde29df81ab792e715d20f23c5b25b8e0',
      sourceUrl:
          'https://ym.erciyes.edu.tr/Dosya/MainContent/ucuncu-sayfaen.docx',
      description: 'İngilizce staj raporu üçüncü sayfa şablonu.',
    ),
  ];

  static String descriptionForTemplateKey(
    String templateKey,
    TemplateCategory category,
  ) {
    for (final item in documentTemplates) {
      if (item.templateKey == templateKey) {
        return item.description;
      }
    }
    return '${category.displayLabel} kategorisindeki resmî Erciyes staj belgesi.';
  }

  static const List<String> quickQuestions = [
    'Başvuru evraklarını en geç kaç gün önce teslim etmeliyim?',
    'Cumartesi günleri staj iş günü olarak sayılıyor mu?',
    'İSG-1 ve İSG-2 derslerinin staj geçerlilik süresi nedir?',
    'Arefe ve yarım gün tatiller iş gününden düşülür mü?',
    '3. sınıfta sömestr ve yaz stajı uygunluğum nedir?',
  ];

  static const List<RuleMatrixRowModel> standardMatrix = [
    RuleMatrixRowModel(
      profileId: 'NO_ISG',
      profileLabel: 'İSG-1 Yok / Başarısız',
      overallStatus: EligibilityStatus.notEligible,
      periods: [
        PeriodEvaluationModel(
          periodId: 'Y1_SUM',
          academicYearIndex: 1,
          periodType: PeriodType.sum,
          status: EligibilityStatus.notEligible,
          maxCountInfo: 0,
          reason: 'İSG-1 tamamlanmadan staj yapılamaz.',
        ),
        PeriodEvaluationModel(
          periodId: 'Y2_SUM',
          academicYearIndex: 2,
          periodType: PeriodType.sum,
          status: EligibilityStatus.notEligible,
          maxCountInfo: 0,
          reason: 'İSG-1 tamamlanmadan staj yapılamaz.',
        ),
        PeriodEvaluationModel(
          periodId: 'Y3_SUM',
          academicYearIndex: 3,
          periodType: PeriodType.sum,
          status: EligibilityStatus.notEligible,
          maxCountInfo: 0,
          reason: 'İSG-1/İSG-2 şartı sağlanmadı.',
        ),
      ],
    ),
    RuleMatrixRowModel(
      profileId: 'ISG1_ONLY',
      profileLabel: 'Yalnızca İSG-1 (YZ 108)',
      overallStatus: EligibilityStatus.eligible,
      periods: [
        PeriodEvaluationModel(
          periodId: 'Y1_SUM',
          academicYearIndex: 1,
          periodType: PeriodType.sum,
          status: EligibilityStatus.eligible,
          maxCountInfo: 1,
          reason: '1. sınıf yazında en fazla 1 staj yapılabilir.',
        ),
        PeriodEvaluationModel(
          periodId: 'Y2_SEM',
          academicYearIndex: 2,
          periodType: PeriodType.sem,
          status: EligibilityStatus.eligible,
          maxCountInfo: 1,
          reason: 'İSG-1 2 akademik yıl geçerliliği dahilinde.',
        ),
        PeriodEvaluationModel(
          periodId: 'Y2_SUM',
          academicYearIndex: 2,
          periodType: PeriodType.sum,
          status: EligibilityStatus.reviewRequired,
          maxCountInfo: 2,
          reason: 'Komisyon kararıyla özel inceleme.',
          overriddenBy: 'Komisyon Kararı No: 2026/01',
        ),
      ],
    ),
    RuleMatrixRowModel(
      profileId: 'ISG1_AND_ISG2',
      profileLabel: 'İSG-1 + İSG-2 Tamamlandı',
      overallStatus: EligibilityStatus.eligible,
      periods: [
        PeriodEvaluationModel(
          periodId: 'Y3_SEM',
          academicYearIndex: 3,
          periodType: PeriodType.sem,
          status: EligibilityStatus.eligible,
          maxCountInfo: 1,
          reason: 'Sömestr döneminde 1 staj yapılabilir.',
        ),
        PeriodEvaluationModel(
          periodId: 'Y3_SUM',
          academicYearIndex: 3,
          periodType: PeriodType.sum,
          status: EligibilityStatus.eligible,
          maxCountInfo: 2,
          reason: 'İSG-2 ile yaz döneminde en fazla 2 staj yapılabilir.',
        ),
        PeriodEvaluationModel(
          periodId: 'Y4_SUM',
          academicYearIndex: 4,
          periodType: PeriodType.sum,
          status: EligibilityStatus.eligible,
          maxCountInfo: 2,
          reason: 'İSG-2 süresiz geçerlilik kapsamında uygun.',
        ),
      ],
    ),
  ];

  /// Deterministik kural değerlendiricisi (backend rules_engine v3.1 mantığı ile uyumlu).
  static EligibilityResultModel evaluateSnapshot({
    required TranscriptSnapshotModel parsed,
    required TranscriptSnapshotModel confirmed,
    required bool studentConfirmed,
    required bool assumeInProgressPassed,
  }) {
    final modifiedFields = <String>[];
    if (parsed.currentClassYear != confirmed.currentClassYear) {
      modifiedFields.add('current_class_year');
    }
    if (parsed.isg1.grade != confirmed.isg1.grade ||
        parsed.isg1.detected != confirmed.isg1.detected) {
      modifiedFields.add('isg1');
    }
    if (parsed.isg2.grade != confirmed.isg2.grade ||
        parsed.isg2.detected != confirmed.isg2.detected) {
      modifiedFields.add('isg2');
    }
    if (parsed.onlyInternshipRemaining != confirmed.onlyInternshipRemaining) {
      modifiedFields.add('only_internship_remaining');
    }

    final studentDeclared = modifiedFields.isNotEmpty;
    final hasIsg1 = _isPassed(confirmed.isg1, assumeInProgressPassed);
    final hasIsg2 = _isPassed(confirmed.isg2, assumeInProgressPassed);
    final isExempt =
        (confirmed.isg1.grade == 'MU') || (confirmed.isg2.grade == 'MU');

    final periods = <PeriodEvaluationModel>[];
    final cls = confirmed.currentClassYear;

    if (!hasIsg1) {
      periods.add(
        PeriodEvaluationModel(
          periodId: 'Y${cls}_SUM',
          academicYearIndex: cls,
          periodType: PeriodType.sum,
          status: EligibilityStatus.notEligible,
          maxCountInfo: 0,
          reason: 'İSG-1 (YZ 108) geçer notu bulunmadığından staj yapılamaz.',
        ),
      );
    } else if (cls == 1) {
      periods.addAll([
        const PeriodEvaluationModel(
          periodId: 'Y1_SEM',
          academicYearIndex: 1,
          periodType: PeriodType.sem,
          status: EligibilityStatus.notEligible,
          maxCountInfo: 0,
          reason: '1. sınıf sömestr döneminde zorunlu staj yapılamaz.',
        ),
        const PeriodEvaluationModel(
          periodId: 'Y1_SUM',
          academicYearIndex: 1,
          periodType: PeriodType.sum,
          status: EligibilityStatus.eligible,
          maxCountInfo: 1,
          reason: 'İSG-1 geçerli; 1. sınıf yazında en fazla 1 staj yapılabilir.',
        ),
      ]);
    } else if (!hasIsg2) {
      periods.addAll([
        PeriodEvaluationModel(
          periodId: 'Y${cls}_SEM',
          academicYearIndex: cls,
          periodType: PeriodType.sem,
          status: EligibilityStatus.eligible,
          maxCountInfo: 1,
          reason: 'İSG-1 2 akademik yıl geçerliliği kapsamında sömestr uygun.',
        ),
        PeriodEvaluationModel(
          periodId: 'Y${cls}_SUM',
          academicYearIndex: cls,
          periodType: PeriodType.sum,
          status: cls == 2
              ? EligibilityStatus.reviewRequired
              : EligibilityStatus.notEligible,
          maxCountInfo: cls == 2 ? 2 : 0,
          reason: cls == 2
              ? 'Komisyon kararıyla özel inceleme.'
              : '3. sınıf ve sonrasında staj için İSG-2 (YZ 310) gereklidir.',
          overriddenBy: cls == 2 ? 'Komisyon Kararı No: 2026/01' : null,
        ),
      ]);
    } else {
      periods.addAll([
        PeriodEvaluationModel(
          periodId: 'Y${cls}_SEM',
          academicYearIndex: cls,
          periodType: PeriodType.sem,
          status: isExempt || confirmed.onlyInternshipRemaining
              ? EligibilityStatus.reviewRequired
              : EligibilityStatus.eligible,
          maxCountInfo: 1,
          reason: isExempt || confirmed.onlyInternshipRemaining
              ? 'MU muafiyeti veya sadece stajı kalan öğrenci komisyon incelemesi gerektirir (Karar 2026/07).'
              : 'İSG-1 ve İSG-2 tamamlandı; sömestr döneminde 1 staj yapılabilir.',
        ),
        PeriodEvaluationModel(
          periodId: 'Y${cls}_SUM',
          academicYearIndex: cls,
          periodType: PeriodType.sum,
          status: isExempt || confirmed.onlyInternshipRemaining
              ? EligibilityStatus.reviewRequired
              : EligibilityStatus.eligible,
          maxCountInfo: 2,
          reason: isExempt || confirmed.onlyInternshipRemaining
              ? 'Komisyon intibak incelemesi sonrası onaylanır.'
              : 'İSG-2 süresiz geçerliliği ile yaz döneminde en fazla 2 staj yapılabilir.',
        ),
      ]);
    }

    final eligibleIds = periods
        .where((p) => p.status == EligibilityStatus.eligible)
        .map((p) => p.periodId)
        .toList();

    final hasReview =
        periods.any((p) => p.status == EligibilityStatus.reviewRequired);
    final overall = eligibleIds.isNotEmpty
        ? EligibilityStatus.eligible
        : (hasReview
            ? EligibilityStatus.reviewRequired
            : EligibilityStatus.notEligible);

    final authorized = studentConfirmed &&
        !studentDeclared &&
        overall == EligibilityStatus.eligible &&
        eligibleIds.isNotEmpty;

    final warnings = <String>[];
    if (studentDeclared) {
      warnings.add(
        'Transkript verisinde manuel değişiklik tespit edildi (${modifiedFields.join(', ')}). Otomatik belge üretimi kapatıldı.',
      );
    }
    if (assumeInProgressPassed) {
      warnings.add(
        'Devam eden ders varsayımı açıktır; kesin belge onayı için dönem sonu notları esas alınır.',
      );
    }

    return EligibilityResultModel(
      ruleVersion: 'v3.1.0',
      overallStatus: overall,
      activeProfileLabel: hasIsg2
          ? 'İSG-1 + İSG-2 Tam ($cls. Sınıf)'
          : (hasIsg1 ? 'Yalnızca İSG-1 ($cls. Sınıf)' : 'İSG Eksik ($cls. Sınıf)'),
      studentConfirmed: studentConfirmed,
      studentDeclared: studentDeclared,
      modifiedFields: modifiedFields,
      declarationBadge:
          studentDeclared ? 'Öğrenci Beyanı · Komisyon Onayı Gerekli' : null,
      documentAuthorized: authorized,
      documentTokenExpiresInSeconds: authorized ? 600 : null,
      eligiblePeriodIds: eligibleIds,
      periods: periods,
      warnings: warnings,
      informationalLimitsNote:
          'Sömestr döneminde en fazla 1, yaz döneminde en fazla 2 staj yapılabilir (1. sınıf yazında en fazla 1).',
      commissionGuidance: studentDeclared || overall == EligibilityStatus.reviewRequired
          ? 'Kesin onay için transkriptiniz ile birlikte Bölüm Staj Komisyonuna başvurunuz.'
          : null,
    );
  }

  static bool _isPassed(CourseSnapshotModel c, bool assumeInProgress) {
    if (!c.detected) return false;
    final g = (c.grade ?? '').toUpperCase().trim();
    if (g.isEmpty || g == 'FF' || g == 'FD' || g == 'DZ' || g == 'YZ') {
      return false;
    }
    if (g == 'DEVAM' || g == 'IN_PROGRESS') {
      return assumeInProgress;
    }
    return true;
  }

  /// İş günü hesaplayıcı (Karar 2026/02, Karar 2026/03 ve 2027 tatilleri ile).
  static DateCalculationResultModel calculateWorkdays({
    required DateTime startDate,
    required int targetWorkDays,
    required int workdayMode,
    AcademicPeriodModel? selectedPeriod,
    List<CalendarHolidayModel>? holidays,
  }) {
    final normalizedStart = DateTime(startDate.year, startDate.month, startDate.day);
    final activeHolidays = holidays ?? officialHolidays2027;
    final holidayMap = <String, CalendarHolidayModel>{
      for (final h in activeHolidays) _dateKey(h.date): h,
    };

    var cursor = normalizedStart;
    DateTime? effectiveStart;
    DateTime endDate = normalizedStart;
    var counted = 0;
    final excluded = <HolidayImpactModel>[];
    final halfDays = <HolidayImpactModel>[];
    final seenExcluded = <String>{};
    final seenHalf = <String>{};

    var safety = 0;
    while (counted < targetWorkDays && safety < 365) {
      safety++;
      final weekday = cursor.weekday;
      final key = _dateKey(cursor);
      final holiday = holidayMap[key];

      final isWeekend = weekday == DateTime.sunday ||
          (workdayMode == 5 && weekday == DateTime.saturday);

      if (isWeekend) {
        cursor = cursor.add(const Duration(days: 1));
        continue;
      }

      if (holiday != null && !holiday.countsAsWorkday) {
        if (seenExcluded.add(key)) {
          excluded.add(
            HolidayImpactModel(
              date: cursor,
              name: holiday.name,
              isHalfDay: false,
              countedAsWorkday: false,
              note: 'Resmî tatil · İş gününden düşüldü',
            ),
          );
        }
        cursor = cursor.add(const Duration(days: 1));
        continue;
      }

      if (holiday != null && holiday.countsAsWorkday && seenHalf.add(key)) {
        halfDays.add(
          HolidayImpactModel(
            date: cursor,
            name: holiday.name,
            isHalfDay: holiday.isHalfDay,
            countedAsWorkday: true,
            note: '${holiday.source} · Tam iş günü sayıldı',
          ),
        );
      }

      effectiveStart ??= cursor;
      counted++;
      endDate = cursor;
      if (counted < targetWorkDays) {
        cursor = cursor.add(const Duration(days: 1));
      }
    }

    final eff = effectiveStart ?? normalizedStart;
    final span = endDate.difference(eff).inDays + 1;

    var outsideWindow = false;
    final warnings = <String>[];
    if (selectedPeriod != null) {
      if (eff.isBefore(selectedPeriod.internshipStartDate) ||
          endDate.isAfter(selectedPeriod.internshipEndDate)) {
        outsideWindow = true;
        warnings.add(
          'Hesaplanan tarih aralığı ${selectedPeriod.id} resmî staj penceresi dışına taşıyor (Karar 2026/08).',
        );
      }
    }
    if (workdayMode == 6) {
      warnings.add(
        '6 gün (Cumartesi dahil) modu için işletmeden kaşeli/imzalı Cumartesi çalışma yazısı ve komisyon ön onayı gerekir (Karar 2026/04).',
      );
    }

    final today = DateTime.now();
    final daysBeforeStart = eff.difference(DateTime(today.year, today.month, today.day)).inDays;
    if (daysBeforeStart < 14) {
      warnings.add(
        'Başvuru belgeleri staj başlangıcından en az 10 iş günü önce teslim edilmelidir (Karar 2026/02).',
      );
    }

    return DateCalculationResultModel(
      startDate: normalizedStart,
      effectiveStartDate: eff,
      endDate: endDate,
      targetWorkDays: targetWorkDays,
      countedWorkDays: counted,
      calendarDaysSpan: span,
      workdayMode: workdayMode,
      excludedHolidays: excluded,
      halfDayHolidays: halfDays,
      periodId: selectedPeriod?.id,
      outsideOfficialWindow: outsideWindow,
      warnings: warnings,
    );
  }

  static String _dateKey(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  /// RAG Asistan yanıt üretici (kaynak önceliği ve yönlendirme kurallı).
  static AssistantMessageModel buildAssistantReply(String rawQuestion) {
    final q = rawQuestion.toLowerCase();

    if (q.contains('uygun muyum') ||
        q.contains('yapabilir miyim') ||
        q.contains('transkript')) {
      return const AssistantMessageModel(
        id: 'msg-redirect',
        isUser: false,
        status: AssistantStatus.eligibilityRedirect,
        text:
            'Kişisel staj uygunluğunuz sınıfınız, İSG-1 (YZ 108) ve İSG-2 (YZ 310) ders durumunuza göre deterministik kural motoru tarafından hesaplanır. Net sonucunuzu görmek için Transkript Analiz ekranına geçebilirsiniz.',
        redirectToTranscript: true,
        citations: [
          CitationModel(
            sourceTitle: 'Erciyes Mühendislik Fakültesi Staj Yönergesi',
            articleNo: 'Madde 6 · Uygunluk',
            priority: 1,
            sourceVersion: '2026.1',
          ),
        ],
      );
    }

    if (q.contains('cumartesi') || q.contains('6 gün')) {
      return const AssistantMessageModel(
        id: 'msg-sat',
        isUser: false,
        status: AssistantStatus.conflictDetected,
        conflictDetected: true,
        text:
            'Fakülte genel yönergesinde Cumartesi çalışması işletme beyanına bırakılmış olsa da Bölüm Komisyonu Esasları (Öncelik 2 · Karar 2026/04) uyarınca varsayılan düzen haftada 5 iş günüdür. Cumartesi günlerinin sayılabilmesi için işletmeden kaşeli/imzalı resmi Cumartesi çalışma yazısı ve komisyon ön onayı zorunludur.',
        citations: [
          CitationModel(
            sourceTitle: 'Bölüm Staj Komisyonu Esasları ve Duyuruları',
            articleNo: 'Karar 2026/04',
            priority: 2,
            sourceVersion: '2026.2',
          ),
          CitationModel(
            sourceTitle: 'Üniversite / Fakülte Staj Yönergesi',
            articleNo: 'Madde 9 · Çalışma Günleri',
            priority: 1,
            sourceVersion: '2026.1',
          ),
        ],
      );
    }

    if (q.contains('10') || q.contains('kaç gün önce') || q.contains('teslim')) {
      return const AssistantMessageModel(
        id: 'msg-deadline',
        isUser: false,
        status: AssistantStatus.answered,
        text:
            'SGK sigorta giriş işlemlerinin zamanında tamamlanabilmesi için zorunlu staj başvuru formu, kontrol formu ve ekleri staj başlangıç tarihinden en az 10 (on) iş günü önce bölüm sekreterliğine teslim edilmelidir. Geç başvurular işleme alınmaz.',
        citations: [
          CitationModel(
            sourceTitle: 'Bölüm Staj Komisyonu Esasları ve Duyuruları',
            articleNo: 'Karar 2026/02',
            priority: 2,
            sourceVersion: '2026.2',
          ),
        ],
      );
    }

    if (q.contains('isg') || q.contains('108') || q.contains('310')) {
      return const AssistantMessageModel(
        id: 'msg-isg',
        isUser: false,
        status: AssistantStatus.answered,
        text:
            'İSG-1 (YZ 108) dersi geçildiği akademik yıl dahil toplam 2 akademik yıl boyunca geçerlidir (Güz geçişi aynı yıl sömestrden, Bahar geçişi aynı yıl yazından başlar). İSG-2 (YZ 310) ise geçildiği dönemi izleyen ilk uygun staj döneminden itibaren süresiz geçerlidir; geriye dönük işletilmez.',
        citations: [
          CitationModel(
            sourceTitle: 'Bölüm Staj Uygulama İlkeleri (v3.1.0)',
            articleNo: 'İSG-1 / İSG-2 Matrisi',
            priority: 2,
            sourceVersion: '3.1.0',
          ),
        ],
      );
    }

    if (q.contains('arefe') || q.contains('yarım') || q.contains('tatil')) {
      return const AssistantMessageModel(
        id: 'msg-halfday',
        isUser: false,
        status: AssistantStatus.answered,
        text:
            'Tam gün resmî ve dinî tatiller staj iş gününe dahil edilmez. Ancak Ramazan/Kurban Bayramı Arefe günleri ve 28 Ekim Cumhuriyet Bayramı arifesi Karar 2026/03 uyarınca 1 tam iş günü olarak hesaplanır.',
        citations: [
          CitationModel(
            sourceTitle: 'Bölüm Staj Komisyonu Esasları ve Duyuruları',
            articleNo: 'Karar 2026/03',
            priority: 2,
            sourceVersion: '2026.2',
          ),
        ],
      );
    }

    return const AssistantMessageModel(
      id: 'msg-default',
      isUser: false,
      status: AssistantStatus.answered,
      text:
          'Erciyes Üniversitesi Staj Uygulama İlkeleri (v3.1.0) kapsamında başvurular stajdan en az 10 iş günü önce yapılmalı, haftalık 5 iş günü esas alınmalı ve yalnızca onaylı akademik staj pencereleri içinde kalınmalıdır. Detaylı madde sormak için yukarıdaki hazır başlıklardan birini seçebilirsiniz.',
      citations: [
        CitationModel(
          sourceTitle: 'Bölüm Staj Komisyonu Esasları ve Duyuruları',
          articleNo: 'Karar 2026/01 – 2026/08',
          priority: 2,
          sourceVersion: '2026.2',
        ),
        CitationModel(
          sourceTitle: 'Bölüm Web Sitesi Staj SSS',
          articleNo: 'Genel Başvuru Rehberi',
          priority: 3,
          sourceVersion: '2026.1',
        ),
      ],
    );
  }
}

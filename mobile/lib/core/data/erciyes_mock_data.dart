import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';

/// Erciyes Üniversitesi Mühendislik Fakültesi statik arayüz metinleri ve varsayılan katalog verileri.
abstract final class ErciyesMockData {
  static const List<HeroBannerItem> heroBanners = [
    HeroBannerItem(
      id: 'hero-1',
      badge: 'STAJ UYGUNLUK REHBERİ',
      title: '2026–2027 Staj Uygunluk ve Başvuru Rehberi',
      subtitle:
          'e-Devlet veya OBİSİS transkriptinizi yükleyin; belgeniz sunucuda saklanmadan uygun dönemlerinizi görün.',
      ctaLabel: 'Transkript Analiz Et',
      targetTabIndex: 0,
    ),
    HeroBannerItem(
      id: 'hero-2',
      badge: 'BAŞVURU TAKVİMİ',
      title: 'SGK Girişi İçin En Az 10 İş Günü Önce Başvurun',
      subtitle:
          'Resmî ve dinî tatilleri otomatik düşen iş günü hesaplayıcı ile bitiş tarihinizi doğrulayın.',
      ctaLabel: 'İş Günü Hesapla',
      targetTabIndex: 1,
      isCrimsonAccent: true,
    ),
    HeroBannerItem(
      id: 'hero-3',
      badge: 'GİZLİLİK GÜVENCESİ',
      title: 'Tek Tıkla Resmi Erciyes Staj Formlarını Üretin',
      subtitle:
          'Uygunluk onayı sonrası Zorunlu Staj Formu ve Kontrol Formunu üretin; ayrıca tüm 15 resmî dilekçe, kılavuz ve TR/EN rapor şablonlarını indirin.',
      ctaLabel: 'Belgeleri Görüntüle',
      targetTabIndex: 3,
    ),
  ];

  static const List<ProcessStepItem> processSteps = [
    ProcessStepItem(
      stepNumber: 1,
      title: 'Transkripti Yükle',
      subtitle: 'e-Devlet / OBİSİS dijital PDF (≤ 5 MB) analiz edilir.',
      tag: 'ADIM 1 · ANALİZ',
      icon: Icons.upload_file_rounded,
      targetTabIndex: 0,
      accentColor: ErciyesColors.navyDeep,
    ),
    ProcessStepItem(
      stepNumber: 2,
      title: 'İş Gününü Hesapla',
      subtitle: 'Resmî tatilleri düşerek başlangıç ve bitiş tarihini doğrula.',
      tag: 'ADIM 2 · TAKVİM',
      icon: Icons.event_available_rounded,
      targetTabIndex: 1,
      accentColor: ErciyesColors.crestBlue,
    ),
    ProcessStepItem(
      stepNumber: 3,
      title: 'Resmî Formu Üret',
      subtitle: 'Uygunluk sonrası Zorunlu Staj Formu ve Kontrol Formunu indir.',
      tag: 'ADIM 3 · BELGE',
      icon: Icons.description_rounded,
      targetTabIndex: 3,
      accentColor: Color(0xFF1F4E79),
    ),
    ProcessStepItem(
      stepNumber: 4,
      title: 'Mevzuatı Danış',
      subtitle: 'Yönerge ve komisyon esaslarına dayalı kaynaklı yanıtlar al.',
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
      decisionRef: 'Staj Uygulama İlkeleri',
      icon: Icons.health_and_safety_rounded,
    ),
    RuleHighlightItem(
      id: 'rule-deadline',
      title: '10 İş Günü Kuralı',
      shortLine: 'Evraklar stajdan en az 10 iş günü önce teslim edilmelidir.',
      detailText:
          'SGK sigorta giriş işlemlerinin zamanında tamamlanabilmesi için zorunlu staj formu, kontrol formu ve ekleri staj başlangıç tarihinden en az 10 iş günü önce bölüm sekreterliğine teslim edilmelidir.',
      decisionRef: 'SGK Başvuru Süresi',
      icon: Icons.schedule_rounded,
    ),
    RuleHighlightItem(
      id: 'rule-engineer',
      title: 'Danışman Mühendis Şartı',
      shortLine: 'Kurumda en az 1 lisans mezunu mühendis bulunmalıdır.',
      detailText:
          'Staj yapılacak işletmede öğrenciye rehberlik edecek en az 1 lisans mezunu Bilgisayar, Yazılım, Elektrik-Elektronik veya Endüstri Mühendisi bulunması zorunludur.',
      decisionRef: 'İşyeri Koşulu',
      icon: Icons.engineering_rounded,
    ),
    RuleHighlightItem(
      id: 'rule-privacy',
      title: 'Gizlilik Güvencesi',
      shortLine: 'Belgeniz sunucuda saklanmaz.',
      detailText:
          'Yüklenen transkript PDF dosyaları ve üretilen başvuru formları sunucuda kalıcı olarak saklanmaz ve işlem tamamlandıktan sonra temizlenir.',
      decisionRef: 'Veri Güvenliği',
      icon: Icons.verified_user_rounded,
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
      source: 'Resmî Staj Takvimi',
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
      source: 'Resmî Staj Takvimi',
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
          'Önceki staj bilgisi, kontrol kutucukları ve öğrenci imzası alanları doldurulan resmî kontrol formu.',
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
}

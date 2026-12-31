import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/smooth_tab_bar.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Seçili şablona (Zorunlu Staj Formu veya Kontrol Formu) uygun dinamik form bölümleri.
class DocumentFormSections extends StatelessWidget {
  const DocumentFormSections({
    super.key,
    required this.selectedTemplate,
    required this.outputFormatIndex,
    required this.onChangeOutputFormat,
    required this.hasCalculatedDates,
    required this.onGoToCalendar,
    this.eligiblePeriods = const [],
    this.selectedPeriodId,
    this.onChangePeriod,
    required this.studentNameController,
    required this.studentNoController,
    required this.academicYearController,
    required this.phoneController,
    required this.emailController,
    required this.studentAddressController,
    required this.companyNameController,
    required this.companyActivityAreaController,
    required this.companyPhoneController,
    required this.companyEmailController,
    required this.companyAddressController,
    required this.supervisorNameController,
    required this.supervisorTitleController,
    required this.supervisorPhoneController,
    required this.supervisorEmailController,
    required this.startDateText,
    required this.endDateText,
    required this.workDaysText,
    required this.workdayModeText,
    required this.applicationDateText,
    required this.hasPreviousInternship,
    required this.onToggleHasPreviousInternship,
    required this.prevInternship1CompanyController,
    required this.prevInternship1DaysController,
    required this.prevInternship2CompanyController,
    required this.prevInternship2DaysController,
    required this.docsCompleted,
    required this.companyAgreement,
    required this.engineerPresent,
    required this.rejectedResubmission,
    required this.sameCompanyApproval,
    required this.onToggleDocsCompleted,
    required this.onToggleCompanyAgreement,
    required this.onToggleEngineerPresent,
    required this.onToggleRejectedResubmission,
    required this.onToggleSameCompanyApproval,
    required this.isAuthorized,
    required this.isGenerating,
    required this.onGenerate,
  });

  final DocumentTemplateOption selectedTemplate;
  final int outputFormatIndex; // 0: PDF, 1: DOCX
  final ValueChanged<int> onChangeOutputFormat;
  final bool hasCalculatedDates;
  final VoidCallback onGoToCalendar;
  final List<AcademicPeriodModel> eligiblePeriods;
  final String? selectedPeriodId;
  final ValueChanged<String>? onChangePeriod;

  final TextEditingController studentNameController;
  final TextEditingController studentNoController;
  final TextEditingController academicYearController;
  final TextEditingController phoneController;
  final TextEditingController emailController;
  final TextEditingController studentAddressController;

  final TextEditingController companyNameController;
  final TextEditingController companyActivityAreaController;
  final TextEditingController companyPhoneController;
  final TextEditingController companyEmailController;
  final TextEditingController companyAddressController;

  final TextEditingController supervisorNameController;
  final TextEditingController supervisorTitleController;
  final TextEditingController supervisorPhoneController;
  final TextEditingController supervisorEmailController;

  final String startDateText;
  final String endDateText;
  final String workDaysText;
  final String workdayModeText;
  final String applicationDateText;

  final bool hasPreviousInternship;
  final ValueChanged<bool> onToggleHasPreviousInternship;
  final TextEditingController prevInternship1CompanyController;
  final TextEditingController prevInternship1DaysController;
  final TextEditingController prevInternship2CompanyController;
  final TextEditingController prevInternship2DaysController;

  final bool docsCompleted;
  final bool companyAgreement;
  final bool engineerPresent;
  final bool rejectedResubmission;
  final bool sameCompanyApproval;
  final ValueChanged<bool> onToggleDocsCompleted;
  final ValueChanged<bool> onToggleCompanyAgreement;
  final ValueChanged<bool> onToggleEngineerPresent;
  final ValueChanged<bool> onToggleRejectedResubmission;
  final ValueChanged<bool> onToggleSameCompanyApproval;

  final bool isAuthorized;
  final bool isGenerating;
  final VoidCallback onGenerate;

  bool get _isControlForm =>
      selectedTemplate.templateKey == 'erciyes_control_form';

  @override
  Widget build(BuildContext context) {
    final needsDates = !_isControlForm && !hasCalculatedDates;
    final canGenerate = isAuthorized && !needsDates;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (eligiblePeriods.isNotEmpty) ...[
          SectionCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Staj Dönemi',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                const SizedBox(height: 8),
                DropdownButtonFormField<String>(
                  key: ValueKey<String?>(selectedPeriodId),
                  initialValue: selectedPeriodId != null &&
                          eligiblePeriods.any((p) => p.id == selectedPeriodId)
                      ? selectedPeriodId
                      : eligiblePeriods.first.id,
                  isExpanded: true,
                  decoration: const InputDecoration(
                    prefixIcon: Icon(
                      Icons.school_outlined,
                      color: ErciyesColors.crestBlue,
                    ),
                  ),
                  items: [
                    for (final AcademicPeriodModel p in eligiblePeriods)
                      DropdownMenuItem<String>(
                        value: p.id,
                        child: Text(
                          p.displayLabel,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                  ],
                  onChanged: (val) {
                    if (val != null && onChangePeriod != null) {
                      onChangePeriod!(val);
                    }
                  },
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
        ],
        if (_isControlForm) ..._buildControlFormSections(context),
        if (!_isControlForm) ..._buildMandatoryFormSections(context),
        const SizedBox(height: 14),
        SectionCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Çıktı Dosya Biçimi',
                style: Theme.of(context).textTheme.titleSmall,
              ),
              const SizedBox(height: 8),
              if (selectedTemplate.supportsPdfOverlay)
                Container(
                  padding: const EdgeInsets.all(11),
                  decoration: BoxDecoration(
                    color: ErciyesColors.infoBg,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Row(
                    children: [
                      Icon(
                        Icons.picture_as_pdf_rounded,
                        size: 18,
                        color: ErciyesColors.crestBlue,
                      ),
                      SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'Erciyes Kontrol Formu doğrudan orijinal PDF şablonu üzerine üretilir.',
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                            color: ErciyesColors.crestBlue,
                          ),
                        ),
                      ),
                    ],
                  ),
                )
              else
                SmoothSegmentedControl(
                  options: const ['PDF (Tavsiye)', 'DOCX (Düzenlenebilir)'],
                  selectedIndex: outputFormatIndex,
                  onChanged: onChangeOutputFormat,
                ),
              if (needsDates) ...[
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: ErciyesColors.reviewBg,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: ErciyesColors.reviewFg.withAlpha(70),
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Row(
                        children: [
                          Icon(
                            Icons.event_busy_outlined,
                            size: 18,
                            color: ErciyesColors.reviewFg,
                          ),
                          SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'Önce staj tarihini hesaplayın.',
                              style: TextStyle(
                                fontSize: 12.5,
                                fontWeight: FontWeight.w700,
                                color: ErciyesColors.reviewFg,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      ErciyesButton(
                        label: 'Takvime Git ve Hesapla',
                        icon: Icons.calendar_month_outlined,
                        variant: ErciyesButtonVariant.secondary,
                        compact: true,
                        onPressed: onGoToCalendar,
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 14),
              ErciyesButton(
                label: !isAuthorized
                    ? 'Önce Transkript Onayı Gerekli'
                    : (needsDates
                        ? 'Önce Staj Tarihini Hesaplayın'
                        : 'Resmî Belgeyi Hazırla'),
                icon: Icons.file_download_outlined,
                isLoading: isGenerating,
                onPressed: canGenerate ? onGenerate : null,
              ),
            ],
          ),
        ),
      ],
    );
  }

  String _sentenceStart(String label) {
    final first = label[0] == 'i' ? 'İ' : label[0].toUpperCase();
    return '$first${label.substring(1)}';
  }

  String? _validateMinLen(String? value, String label, int minLen) {
    final trimmed = (value ?? '').trim();
    if (trimmed.isEmpty) return '${_sentenceStart(label)} zorunludur.';
    if (trimmed.length < minLen) {
      return '${_sentenceStart(label)} en az $minLen karakter olmalıdır.';
    }
    return null;
  }

  String? _validateEmail(String? value, String label) {
    final trimmed = (value ?? '').trim();
    if (trimmed.isEmpty) return '${_sentenceStart(label)} zorunludur.';
    if (!trimmed.contains('@') || !trimmed.contains('.')) {
      return 'Geçerli bir $label adresi girin.';
    }
    return null;
  }

  String? _validatePhone(String? value, String label) {
    final trimmed = (value ?? '').trim();
    if (trimmed.isEmpty) return '${_sentenceStart(label)} zorunludur.';
    final digits = trimmed.replaceAll(RegExp(r'\D'), '');
    if (digits.length < 5) {
      return 'Geçerli bir $label girin.';
    }
    return null;
  }

  List<Widget> _buildMandatoryFormSections(BuildContext context) {
    return [
      SmoothExpandableCard(
        title: '1. Öğrenci Kimlik ve İletişim Bilgileri',
        subtitle: 'Ad soyad, öğrenci no, akademik yıl ve adres',
        icon: Icons.person_outline_rounded,
        initiallyExpanded: true,
        child: Column(
          children: [
            TextFormField(
              controller: studentNameController,
              decoration: const InputDecoration(
                labelText: 'Ad Soyad *',
                hintText: 'Örn: Adınız Soyadınız',
              ),
              validator: (v) => _validateMinLen(v, 'Ad Soyad', 2),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: studentNoController,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(
                      labelText: 'Öğrenci No *',
                      hintText: 'Örn: 1030510000',
                    ),
                    validator: (v) => _validateMinLen(v, 'Öğrenci No', 3),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextFormField(
                    controller: academicYearController,
                    decoration: const InputDecoration(
                      labelText: 'Akademik Yıl *',
                      hintText: '2026-2027',
                    ),
                    validator: (v) => _validateMinLen(v, 'Akademik Yıl', 4),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: phoneController,
                    keyboardType: TextInputType.phone,
                    decoration: const InputDecoration(
                      labelText: 'Telefon *',
                      hintText: '05XX XXX XX XX',
                    ),
                    validator: (v) => _validatePhone(v, 'telefon'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextFormField(
                    controller: emailController,
                    keyboardType: TextInputType.emailAddress,
                    decoration: const InputDecoration(
                      labelText: 'E-posta *',
                      hintText: 'ornek@erciyes.edu.tr',
                    ),
                    validator: (v) => _validateEmail(v, 'e-posta'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            TextFormField(
              controller: studentAddressController,
              maxLines: 2,
              decoration: const InputDecoration(
                labelText: 'Öğrenci İkamet Adresi *',
                hintText: 'İlçe / İl',
              ),
              validator: (v) => _validateMinLen(v, 'Adres', 3),
            ),
          ],
        ),
      ),
      const SizedBox(height: 10),
      SmoothExpandableCard(
        title: '2. Staj Tarihleri ve Çalışma Süresi',
        subtitle: hasCalculatedDates
            ? '$startDateText – $endDateText · $workDaysText gün'
            : 'Henüz tarih hesaplanmadı',
        icon: Icons.date_range_outlined,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: _ReadonlyMeta(
                    label: 'Başlangıç',
                    value: startDateText,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _ReadonlyMeta(label: 'Bitiş', value: endDateText),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _ReadonlyMeta(
                    label: 'Süre / Haftalık',
                    value: hasCalculatedDates
                        ? '$workDaysText · $workdayModeText'
                        : '—',
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            ErciyesButton(
              label: hasCalculatedDates
                  ? 'Tarihleri Takvimde Güncelle'
                  : 'Takvime Git ve Hesapla',
              icon: Icons.calendar_month_outlined,
              variant: ErciyesButtonVariant.outline,
              compact: true,
              onPressed: onGoToCalendar,
            ),
          ],
        ),
      ),
      const SizedBox(height: 10),
      SmoothExpandableCard(
        title: '3. Kurum ve Danışman Mühendis',
        subtitle: 'İşyeri faaliyet alanı, iletişim ve yetkili mühendis',
        icon: Icons.business_outlined,
        child: Column(
          children: [
            TextFormField(
              controller: companyNameController,
              decoration: const InputDecoration(
                labelText: 'Kurum / Firma Adı *',
                hintText: 'Kurum unvanı',
              ),
              validator: (v) => _validateMinLen(v, 'Kurum adı', 2),
            ),
            const SizedBox(height: 10),
            TextFormField(
              controller: companyActivityAreaController,
              decoration: const InputDecoration(
                labelText: 'Faaliyet Alanı *',
                hintText: 'Örn: Yazılım Geliştirme',
              ),
              validator: (v) => _validateMinLen(v, 'Faaliyet alanı', 2),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: companyPhoneController,
                    keyboardType: TextInputType.phone,
                    decoration: const InputDecoration(
                      labelText: 'Kurum Telefonu *',
                      hintText: '0XXX XXX XX XX',
                    ),
                    validator: (v) => _validatePhone(v, 'kurum telefonu'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextFormField(
                    controller: companyEmailController,
                    keyboardType: TextInputType.emailAddress,
                    decoration: const InputDecoration(
                      labelText: 'Kurum E-posta *',
                      hintText: 'info@kurum.com.tr',
                    ),
                    validator: (v) => _validateEmail(v, 'kurum e-posta'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            TextFormField(
              controller: companyAddressController,
              maxLines: 2,
              decoration: const InputDecoration(
                labelText: 'İşyeri Adresi *',
                hintText: 'Açık işyeri adresi',
              ),
              validator: (v) => _validateMinLen(v, 'İşyeri adresi', 3),
            ),
            const Divider(height: 22),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: supervisorNameController,
                    decoration: const InputDecoration(
                      labelText: 'Danışman Mühendis *',
                      hintText: 'Ad Soyad',
                    ),
                    validator: (v) => _validateMinLen(v, 'Danışman adı', 2),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextFormField(
                    controller: supervisorTitleController,
                    decoration: const InputDecoration(
                      labelText: 'Unvan *',
                      hintText: 'Örn: Yazılım Mühendisi',
                    ),
                    validator: (v) => _validateMinLen(v, 'Unvan', 2),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: supervisorPhoneController,
                    keyboardType: TextInputType.phone,
                    decoration: const InputDecoration(
                      labelText: 'Yetkili Telefon *',
                      hintText: '05XX XXX XX XX',
                    ),
                    validator: (v) => _validatePhone(v, 'yetkili telefonu'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextFormField(
                    controller: supervisorEmailController,
                    keyboardType: TextInputType.emailAddress,
                    decoration: const InputDecoration(
                      labelText: 'Yetkili E-posta *',
                      hintText: 'yetkili@kurum.com.tr',
                    ),
                    validator: (v) => _validateEmail(v, 'yetkili e-posta'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    ];
  }

  List<Widget> _buildControlFormSections(BuildContext context) {
    return [
      SmoothExpandableCard(
        title: '1. Öğrenci ve Başvuru Bilgileri',
        subtitle: 'Ad soyad, öğrenci no ve başvuru tarihi',
        icon: Icons.person_outline_rounded,
        initiallyExpanded: true,
        child: Column(
          children: [
            TextFormField(
              controller: studentNameController,
              decoration: const InputDecoration(
                labelText: 'Ad Soyad *',
                hintText: 'Örn: Adınız Soyadınız',
              ),
              validator: (v) => _validateMinLen(v, 'Ad Soyad', 2),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: studentNoController,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(
                      labelText: 'Öğrenci No *',
                      hintText: 'Örn: 1030510000',
                    ),
                    validator: (v) => _validateMinLen(v, 'Öğrenci No', 3),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _ReadonlyMeta(
                    label: 'Başvuru Tarihi',
                    value: applicationDateText,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
      const SizedBox(height: 10),
      SmoothExpandableCard(
        title: '2. Önceki Staj Geçmişi',
        subtitle: hasPreviousInternship
            ? 'Önceki staj kurum ve gün bilgileri eklenir'
            : 'Daha önce staj yapılmadı',
        icon: Icons.history_edu_rounded,
        initiallyExpanded: hasPreviousInternship,
        child: Column(
          children: [
            SwitchListTile.adaptive(
              contentPadding: EdgeInsets.zero,
              activeTrackColor: ErciyesColors.navyDeep,
              value: hasPreviousInternship,
              onChanged: onToggleHasPreviousInternship,
              title: Text(
                'Daha önce zorunlu staj yaptım',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
            if (hasPreviousInternship) ...[
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    flex: 2,
                    child: TextField(
                      controller: prevInternship1CompanyController,
                      decoration: const InputDecoration(
                        labelText: '1. Önceki Staj Kurumu',
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: TextField(
                      controller: prevInternship1DaysController,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(labelText: 'Gün'),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    flex: 2,
                    child: TextField(
                      controller: prevInternship2CompanyController,
                      decoration: const InputDecoration(
                        labelText: '2. Önceki Staj Kurumu (Ops.)',
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: TextField(
                      controller: prevInternship2DaysController,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(labelText: 'Gün'),
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
      const SizedBox(height: 10),
      SmoothExpandableCard(
        title: '3. Başvuru Kontrol Listesi (5 Madde)',
        subtitle: 'İşaretledikleriniz resmî Kontrol Formu’na aynen yazılır',
        icon: Icons.checklist_rounded,
        initiallyExpanded: true,
        child: Column(
          children: [
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              activeColor: ErciyesColors.navyDeep,
              value: docsCompleted,
              onChanged: (v) => onToggleDocsCompleted(v ?? false),
              title: Text(
                'Bölüm staj ilkelerinde “Staj Öncesi Yapılacak İşlemler” başlığı altında belirtilen başvuru belgelerini tamamladım.',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              activeColor: ErciyesColors.navyDeep,
              value: companyAgreement,
              onChanged: (v) => onToggleCompanyAgreement(v ?? false),
              title: Text(
                'Başvuru bilgilerime uygun olarak staj yapmak üzere ilgili işyeri ile anlaşmış bulunmaktayım.',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              activeColor: ErciyesColors.navyDeep,
              value: engineerPresent,
              onChanged: (v) => onToggleEngineerPresent(v ?? false),
              title: Text(
                'Staj başvurusu yaptığım işyerinde staj ilkelerinde belirtilen mühendislerden en az biri bulunmaktadır.',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              activeColor: ErciyesColors.navyDeep,
              value: rejectedResubmission,
              onChanged: (v) => onToggleRejectedResubmission(v ?? false),
              title: Text(
                'Başvuruyu daha önce 20 veya 10 gün reddedilen bir staj için yapıyorum.',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              activeColor: ErciyesColors.navyDeep,
              value: sameCompanyApproval,
              onChanged: (v) => onToggleSameCompanyApproval(v ?? false),
              title: Text(
                'Aynı yerde staj yapmak için komisyondan onay aldım, ilgili dilekçeyi ve onay belgesini başvuru belgelerime ekledim.',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
          ],
        ),
      ),
    ];
  }
}

class _ReadonlyMeta extends StatelessWidget {
  const _ReadonlyMeta({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: ErciyesColors.surfaceSoft,
        borderRadius: BorderRadius.circular(11),
        border: Border.all(color: ErciyesColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 3),
          Text(
            value,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: Theme.of(context).textTheme.titleSmall,
          ),
        ],
      ),
    );
  }
}

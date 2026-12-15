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
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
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
                          'Erciyes Kontrol Formu doğrudan orijinal PDF şablonu üzerine (PDF Overlay) üretilir.',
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
                  options: const ['PDF (tmpfs · Tavsiye)', 'DOCX (Düzenlenebilir)'],
                  selectedIndex: outputFormatIndex,
                  onChanged: onChangeOutputFormat,
                ),
              const SizedBox(height: 14),
              ErciyesButton(
                label: isAuthorized
                    ? 'Resmî Belgeyi Hazırla'
                    : 'Önce Transkript Onayı Gerekli',
                icon: Icons.file_download_outlined,
                isLoading: isGenerating,
                onPressed: isAuthorized ? onGenerate : null,
              ),
            ],
          ),
        ),
      ],
    );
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
            TextField(
              controller: studentNameController,
              decoration: const InputDecoration(labelText: 'Ad Soyad *'),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: studentNoController,
                    decoration: const InputDecoration(labelText: 'Öğrenci No *'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextField(
                    controller: academicYearController,
                    decoration: const InputDecoration(labelText: 'Akademik Yıl *'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: phoneController,
                    decoration: const InputDecoration(labelText: 'Telefon *'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextField(
                    controller: emailController,
                    decoration: const InputDecoration(labelText: 'E-posta *'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            TextField(
              controller: studentAddressController,
              maxLines: 2,
              decoration: const InputDecoration(labelText: 'Öğrenci İkamet Adresi *'),
            ),
          ],
        ),
      ),
      const SizedBox(height: 10),
      SmoothExpandableCard(
        title: '2. Staj Tarihleri ve Çalışma Süresi',
        subtitle: '$startDateText – $endDateText · $workDaysText gün',
        icon: Icons.date_range_outlined,
        child: Row(
          children: [
            Expanded(
              child: _ReadonlyMeta(label: 'Başlangıç', value: startDateText),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: _ReadonlyMeta(label: 'Bitiş', value: endDateText),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: _ReadonlyMeta(
                label: 'Süre / Haftalık',
                value: '$workDaysText · $workdayModeText',
              ),
            ),
          ],
        ),
      ),
      const SizedBox(height: 10),
      SmoothExpandableCard(
        title: '3. Kurum ve Danışman Mühendis (Karar 2026/05)',
        subtitle: 'İşyeri faaliyet alanı, iletişim ve yetkili mühendis',
        icon: Icons.business_outlined,
        child: Column(
          children: [
            TextField(
              controller: companyNameController,
              decoration: const InputDecoration(labelText: 'Kurum / Firma Adı *'),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: companyActivityAreaController,
              decoration: const InputDecoration(labelText: 'Faaliyet Alanı *'),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: companyPhoneController,
                    decoration: const InputDecoration(labelText: 'Kurum Telefonu *'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextField(
                    controller: companyEmailController,
                    decoration: const InputDecoration(labelText: 'Kurum E-posta *'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            TextField(
              controller: companyAddressController,
              maxLines: 2,
              decoration: const InputDecoration(labelText: 'İşyeri Adresi *'),
            ),
            const Divider(height: 22),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: supervisorNameController,
                    decoration: const InputDecoration(labelText: 'Danışman Mühendis *'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextField(
                    controller: supervisorTitleController,
                    decoration: const InputDecoration(labelText: 'Unvan *'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: supervisorPhoneController,
                    decoration: const InputDecoration(labelText: 'Yetkili Telefon *'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextField(
                    controller: supervisorEmailController,
                    decoration: const InputDecoration(labelText: 'Yetkili E-posta *'),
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
            TextField(
              controller: studentNameController,
              decoration: const InputDecoration(labelText: 'Ad Soyad *'),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: studentNoController,
                    decoration: const InputDecoration(labelText: 'Öğrenci No *'),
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
              activeColor: ErciyesColors.navyDeep,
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
        subtitle: 'Erciyes Başvuru Kontrol Formu PDF overlay kutucukları',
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
                'Başvuru ve SGK evrakları eksiksiz dolduruldu',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              activeColor: ErciyesColors.navyDeep,
              value: companyAgreement,
              onChanged: (v) => onToggleCompanyAgreement(v ?? false),
              title: Text(
                'Kurum kabul onayı ve kaşesi hazırlandı',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              activeColor: ErciyesColors.navyDeep,
              value: engineerPresent,
              onChanged: (v) => onToggleEngineerPresent(v ?? false),
              title: Text(
                'İşletmede lisans mezunu mühendis görevlendirmesi var',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              activeColor: ErciyesColors.navyDeep,
              value: rejectedResubmission,
              onChanged: (v) => onToggleRejectedResubmission(v ?? false),
              title: Text(
                'Önceki reddedilen stajın yeniden başvurusu',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              activeColor: ErciyesColors.navyDeep,
              value: sameCompanyApproval,
              onChanged: (v) => onToggleSameCompanyApproval(v ?? false),
              title: Text(
                'Aynı kurumda ikinci staj için ek onay belgesi eklendi',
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
  const _ReadonlyMeta({
    required this.label,
    required this.value,
  });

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

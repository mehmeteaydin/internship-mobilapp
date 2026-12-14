import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/smooth_tab_bar.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Öğrenci, tarih, işletme/danışman mühendis ve kontrol listesi form bölümleri.
class DocumentFormSections extends StatelessWidget {
  const DocumentFormSections({
    super.key,
    required this.selectedTemplate,
    required this.outputFormatIndex,
    required this.onChangeOutputFormat,
    required this.studentNameController,
    required this.studentNoController,
    required this.departmentController,
    required this.phoneController,
    required this.emailController,
    required this.companyNameController,
    required this.companyTaxController,
    required this.companyAddressController,
    required this.supervisorNameController,
    required this.supervisorTitleController,
    required this.startDateText,
    required this.endDateText,
    required this.workDaysText,
    required this.workdayModeText,
    required this.docsCompleted,
    required this.companyAgreement,
    required this.engineerPresent,
    required this.onToggleDocsCompleted,
    required this.onToggleCompanyAgreement,
    required this.onToggleEngineerPresent,
    required this.isAuthorized,
    required this.isGenerating,
    required this.onGenerate,
  });

  final DocumentTemplateOption selectedTemplate;
  final int outputFormatIndex; // 0: PDF, 1: DOCX
  final ValueChanged<int> onChangeOutputFormat;

  final TextEditingController studentNameController;
  final TextEditingController studentNoController;
  final TextEditingController departmentController;
  final TextEditingController phoneController;
  final TextEditingController emailController;

  final TextEditingController companyNameController;
  final TextEditingController companyTaxController;
  final TextEditingController companyAddressController;
  final TextEditingController supervisorNameController;
  final TextEditingController supervisorTitleController;

  final String startDateText;
  final String endDateText;
  final String workDaysText;
  final String workdayModeText;

  final bool docsCompleted;
  final bool companyAgreement;
  final bool engineerPresent;
  final ValueChanged<bool> onToggleDocsCompleted;
  final ValueChanged<bool> onToggleCompanyAgreement;
  final ValueChanged<bool> onToggleEngineerPresent;

  final bool isAuthorized;
  final bool isGenerating;
  final VoidCallback onGenerate;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SmoothExpandableCard(
          title: '1. Öğrenci Kimlik ve İletişim Bilgileri',
          subtitle: 'Ad soyad, öğrenci no, bölüm ve iletişim',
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
                      controller: phoneController,
                      decoration: const InputDecoration(labelText: 'Telefon'),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              TextField(
                controller: departmentController,
                decoration: const InputDecoration(labelText: 'Bölüm'),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: emailController,
                decoration: const InputDecoration(labelText: 'E-posta'),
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
                  label: 'Süre / Düzen',
                  value: '$workDaysText · $workdayModeText',
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 10),
        SmoothExpandableCard(
          title: '3. Kurum ve Danışman Mühendis (Karar 2026/05)',
          subtitle: 'İşyeri unvanı, vergi no ve lisans mezunu mühendis',
          icon: Icons.business_outlined,
          child: Column(
            children: [
              TextField(
                controller: companyNameController,
                decoration: const InputDecoration(labelText: 'Kurum / Firma Adı'),
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: companyTaxController,
                      decoration: const InputDecoration(labelText: 'Vergi No'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: TextField(
                      controller: supervisorTitleController,
                      decoration: const InputDecoration(labelText: 'Mühendis Unvanı'),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              TextField(
                controller: supervisorNameController,
                decoration: const InputDecoration(labelText: 'Danışman Mühendis Adı'),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: companyAddressController,
                maxLines: 2,
                decoration: const InputDecoration(labelText: 'İşyeri Adresi'),
              ),
            ],
          ),
        ),
        const SizedBox(height: 10),
        SmoothExpandableCard(
          title: '4. Başvuru Kontrol Listesi',
          subtitle: 'Erciyes Başvuru Kontrol Formu beyan kutuları',
          icon: Icons.checklist_rounded,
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
            ],
          ),
        ),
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

import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/features/documents/widgets/authorization_status_banner.dart';
import 'package:staj_yardimcisi/features/documents/widgets/document_form_sections.dart';
import 'package:staj_yardimcisi/features/documents/widgets/document_preview_sheet.dart';
import 'package:staj_yardimcisi/features/documents/widgets/template_selector_carousel.dart';

/// Yetkili öğrenci staj belgesi üretici ekranı.
class DocumentsScreen extends StatefulWidget {
  const DocumentsScreen({
    super.key,
    required this.controller,
  });

  final InternshipFlowController controller;

  @override
  State<DocumentsScreen> createState() => _DocumentsScreenState();
}

class _DocumentsScreenState extends State<DocumentsScreen> {
  DocumentTemplateOption _selectedTemplate =
      ErciyesMockData.documentTemplates.first;
  int _outputFormatIndex = 0; // 0: pdf, 1: docx
  bool _isGenerating = false;

  late final TextEditingController _studentNameCtrl;
  late final TextEditingController _studentNoCtrl;
  late final TextEditingController _departmentCtrl;
  late final TextEditingController _phoneCtrl;
  late final TextEditingController _emailCtrl;
  late final TextEditingController _companyNameCtrl;
  late final TextEditingController _companyTaxCtrl;
  late final TextEditingController _companyAddressCtrl;
  late final TextEditingController _supervisorNameCtrl;
  late final TextEditingController _supervisorTitleCtrl;

  bool _docsCompleted = true;
  bool _companyAgreement = true;
  bool _engineerPresent = true;

  @override
  void initState() {
    super.initState();
    _studentNameCtrl = TextEditingController(text: 'Ahmet Yılmaz');
    _studentNoCtrl = TextEditingController(text: '1030520145');
    _departmentCtrl = TextEditingController(
      text: 'Yazılım Mühendisliği / Bilgisayar Mühendisliği',
    );
    _phoneCtrl = TextEditingController(text: '0555 000 00 00');
    _emailCtrl = TextEditingController(text: 'ogrenci@erciyes.edu.tr');
    _companyNameCtrl = TextEditingController(text: 'Erciyes Teknopark A.Ş.');
    _companyTaxCtrl = TextEditingController(text: '1234567890');
    _companyAddressCtrl = TextEditingController(
      text: 'Erciyes Teknopark Yerleşkesi, Melikgazi / Kayseri',
    );
    _supervisorNameCtrl = TextEditingController(text: 'Dr. Mehmet Demir');
    _supervisorTitleCtrl = TextEditingController(text: 'Kıdemli Yazılım Mühendisi');
  }

  @override
  void dispose() {
    _studentNameCtrl.dispose();
    _studentNoCtrl.dispose();
    _departmentCtrl.dispose();
    _phoneCtrl.dispose();
    _emailCtrl.dispose();
    _companyNameCtrl.dispose();
    _companyTaxCtrl.dispose();
    _companyAddressCtrl.dispose();
    _supervisorNameCtrl.dispose();
    _supervisorTitleCtrl.dispose();
    super.dispose();
  }

  String _formatDate(DateTime d) =>
      '${d.day.toString().padLeft(2, '0')}.${d.month.toString().padLeft(2, '0')}.${d.year}';

  Future<void> _handleGenerate(
    String startDateText,
    String endDateText,
  ) async {
    setState(() => _isGenerating = true);
    await Future<void>.delayed(const Duration(milliseconds: 450));
    if (!mounted) return;
    setState(() => _isGenerating = false);

    final ext = _selectedTemplate.supportsPdfOverlay || _outputFormatIndex == 0
        ? 'pdf'
        : 'docx';
    await DocumentPreviewSheet.show(
      context,
      template: _selectedTemplate,
      outputExtension: ext,
      studentName: _studentNameCtrl.text.trim().isEmpty
          ? 'Öğrenci'
          : _studentNameCtrl.text.trim(),
      studentNo: _studentNoCtrl.text.trim().isEmpty
          ? '0000000000'
          : _studentNoCtrl.text.trim(),
      companyName: _companyNameCtrl.text.trim().isEmpty
          ? 'Kurum'
          : _companyNameCtrl.text.trim(),
      dateRangeText: '$startDateText – $endDateText',
    );
  }

  @override
  Widget build(BuildContext context) {
    final calc = widget.controller.lastDateCalculation;
    final startText =
        calc != null ? _formatDate(calc.effectiveStartDate) : '28.06.2027';
    final endText = calc != null ? _formatDate(calc.endDate) : '23.07.2027';
    final workDaysText = '${calc?.countedWorkDays ?? 20}';
    final modeText = (calc?.workdayMode ?? 5) == 6 ? '6 Gün' : '5 Gün';

    return ListView(
      padding: const EdgeInsets.fromLTRB(14, 14, 14, 114),
      children: [
        AuthorizationStatusBanner(
          eligibilityResult: widget.controller.eligibilityResult,
          onGoToTranscript: () => widget.controller.setTabIndex(0),
        ),
        const SizedBox(height: 14),
        TemplateSelectorCarousel(
          selectedTemplateKey: _selectedTemplate.templateKey,
          onSelect: (tpl) => setState(() {
            _selectedTemplate = tpl;
            if (tpl.supportsPdfOverlay) {
              _outputFormatIndex = 0;
            }
          }),
        ),
        const SizedBox(height: 14),
        DocumentFormSections(
          selectedTemplate: _selectedTemplate,
          outputFormatIndex: _outputFormatIndex,
          onChangeOutputFormat: (i) => setState(() => _outputFormatIndex = i),
          studentNameController: _studentNameCtrl,
          studentNoController: _studentNoCtrl,
          departmentController: _departmentCtrl,
          phoneController: _phoneCtrl,
          emailController: _emailCtrl,
          companyNameController: _companyNameCtrl,
          companyTaxController: _companyTaxCtrl,
          companyAddressController: _companyAddressCtrl,
          supervisorNameController: _supervisorNameCtrl,
          supervisorTitleController: _supervisorTitleCtrl,
          startDateText: startText,
          endDateText: endText,
          workDaysText: workDaysText,
          workdayModeText: modeText,
          docsCompleted: _docsCompleted,
          companyAgreement: _companyAgreement,
          engineerPresent: _engineerPresent,
          onToggleDocsCompleted: (v) => setState(() => _docsCompleted = v),
          onToggleCompanyAgreement: (v) =>
              setState(() => _companyAgreement = v),
          onToggleEngineerPresent: (v) => setState(() => _engineerPresent = v),
          isAuthorized: widget.controller.isDocumentAuthorized,
          isGenerating: _isGenerating,
          onGenerate: () => _handleGenerate(startText, endText),
        ),
      ],
    );
  }
}

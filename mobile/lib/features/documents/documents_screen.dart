import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/smooth_tab_bar.dart';
import 'package:staj_yardimcisi/features/documents/widgets/authorization_status_banner.dart';
import 'package:staj_yardimcisi/features/documents/widgets/document_form_sections.dart';
import 'package:staj_yardimcisi/features/documents/widgets/document_preview_sheet.dart';
import 'package:staj_yardimcisi/features/documents/widgets/official_template_catalog.dart';
import 'package:staj_yardimcisi/features/documents/widgets/template_selector_carousel.dart';

/// Yetkili öğrenci staj belgesi üretici ve 15 resmî Erciyes şablon kataloğu ekranı.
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
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();
  int _sectionIndex = 0; // 0: Form Üret, 1: Resmî Katalog
  String _selectedTemplateKey = 'erciyes_mandatory_internship_form';
  int _outputFormatIndex = 0; // 0: pdf, 1: docx
  bool _isGenerating = false;
  String? _downloadingTemplateId;

  late final TextEditingController _studentNameCtrl;
  late final TextEditingController _studentNoCtrl;
  late final TextEditingController _academicYearCtrl;
  late final TextEditingController _phoneCtrl;
  late final TextEditingController _emailCtrl;
  late final TextEditingController _studentAddressCtrl;

  late final TextEditingController _companyNameCtrl;
  late final TextEditingController _companyActivityAreaCtrl;
  late final TextEditingController _companyPhoneCtrl;
  late final TextEditingController _companyEmailCtrl;
  late final TextEditingController _companyAddressCtrl;

  late final TextEditingController _supervisorNameCtrl;
  late final TextEditingController _supervisorTitleCtrl;
  late final TextEditingController _supervisorPhoneCtrl;
  late final TextEditingController _supervisorEmailCtrl;

  late final TextEditingController _prevInternship1CompanyCtrl;
  late final TextEditingController _prevInternship1DaysCtrl;
  late final TextEditingController _prevInternship2CompanyCtrl;
  late final TextEditingController _prevInternship2DaysCtrl;

  bool _hasPreviousInternship = false;
  bool _docsCompleted = true;
  bool _companyAgreement = true;
  bool _engineerPresent = true;
  bool _rejectedResubmission = false;
  bool _sameCompanyApproval = false;

  @override
  void initState() {
    super.initState();
    _studentNameCtrl = TextEditingController();
    _studentNoCtrl = TextEditingController();
    _academicYearCtrl = TextEditingController(text: '2026-2027');
    _phoneCtrl = TextEditingController();
    _emailCtrl = TextEditingController();
    _studentAddressCtrl = TextEditingController();

    _companyNameCtrl = TextEditingController();
    _companyActivityAreaCtrl = TextEditingController();
    _companyPhoneCtrl = TextEditingController();
    _companyEmailCtrl = TextEditingController();
    _companyAddressCtrl = TextEditingController();

    _supervisorNameCtrl = TextEditingController();
    _supervisorTitleCtrl = TextEditingController();
    _supervisorPhoneCtrl = TextEditingController();
    _supervisorEmailCtrl = TextEditingController();

    _prevInternship1CompanyCtrl = TextEditingController();
    _prevInternship1DaysCtrl = TextEditingController();
    _prevInternship2CompanyCtrl = TextEditingController();
    _prevInternship2DaysCtrl = TextEditingController();
  }

  @override
  void dispose() {
    _studentNameCtrl.dispose();
    _studentNoCtrl.dispose();
    _academicYearCtrl.dispose();
    _phoneCtrl.dispose();
    _emailCtrl.dispose();
    _studentAddressCtrl.dispose();
    _companyNameCtrl.dispose();
    _companyActivityAreaCtrl.dispose();
    _companyPhoneCtrl.dispose();
    _companyEmailCtrl.dispose();
    _companyAddressCtrl.dispose();
    _supervisorNameCtrl.dispose();
    _supervisorTitleCtrl.dispose();
    _supervisorPhoneCtrl.dispose();
    _supervisorEmailCtrl.dispose();
    _prevInternship1CompanyCtrl.dispose();
    _prevInternship1DaysCtrl.dispose();
    _prevInternship2CompanyCtrl.dispose();
    _prevInternship2DaysCtrl.dispose();
    super.dispose();
  }

  String _formatDate(DateTime d) =>
      '${d.day.toString().padLeft(2, '0')}.${d.month.toString().padLeft(2, '0')}.${d.year}';

  String _formatIsoDate(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  Map<String, dynamic> _buildGeneratePayload(
    DocumentTemplateOption selectedTemplate,
    String outputExtension,
  ) {
    final calc = widget.controller.lastDateCalculation;
    final startDate = calc?.effectiveStartDate ?? DateTime(2027, 6, 28);
    final endDate = calc?.endDate ?? DateTime(2027, 7, 23);
    final workDays = calc?.countedWorkDays ?? 20;
    final weeklyWorkDays = calc?.workdayMode ?? 5;
    final eligibleIds = widget.controller.eligibilityResult?.eligiblePeriodIds;
    final periodId = widget.controller.selectedPeriodId ??
        (eligibleIds != null && eligibleIds.isNotEmpty
            ? eligibleIds.first
            : 'Y3_SUM');

    return <String, dynamic>{
      'period_id': periodId,
      'template_key': selectedTemplate.templateKey,
      'output_format': outputExtension,
      'student_name': _studentNameCtrl.text.trim(),
      'student_no': _studentNoCtrl.text.trim(),
      'academic_year': _academicYearCtrl.text.trim(),
      'phone': _phoneCtrl.text.trim(),
      'email': _emailCtrl.text.trim(),
      'address': _studentAddressCtrl.text.trim(),
      'start_date': _formatIsoDate(startDate),
      'end_date': _formatIsoDate(endDate),
      'work_days': workDays,
      'weekly_work_days': weeklyWorkDays,
      'company_name': _companyNameCtrl.text.trim(),
      'company_activity_area': _companyActivityAreaCtrl.text.trim(),
      'company_phone': _companyPhoneCtrl.text.trim(),
      'company_email': _companyEmailCtrl.text.trim(),
      'company_address': _companyAddressCtrl.text.trim(),
      'supervisor_name': _supervisorNameCtrl.text.trim(),
      'supervisor_title': _supervisorTitleCtrl.text.trim(),
      'supervisor_phone': _supervisorPhoneCtrl.text.trim(),
      'supervisor_email': _supervisorEmailCtrl.text.trim(),
      'application_date': _formatIsoDate(DateTime.now()),
      'has_previous_internship': _hasPreviousInternship,
      if (_hasPreviousInternship &&
          _prevInternship1CompanyCtrl.text.trim().isNotEmpty)
        'prev_internship_1_company': _prevInternship1CompanyCtrl.text.trim(),
      if (_hasPreviousInternship &&
          _prevInternship1DaysCtrl.text.trim().isNotEmpty)
        'prev_internship_1_days': _prevInternship1DaysCtrl.text.trim(),
      if (_hasPreviousInternship &&
          _prevInternship2CompanyCtrl.text.trim().isNotEmpty)
        'prev_internship_2_company': _prevInternship2CompanyCtrl.text.trim(),
      if (_hasPreviousInternship &&
          _prevInternship2DaysCtrl.text.trim().isNotEmpty)
        'prev_internship_2_days': _prevInternship2DaysCtrl.text.trim(),
      'checklist_docs_completed': _docsCompleted,
      'checklist_company_agreement': _companyAgreement,
      'checklist_engineer_present': _engineerPresent,
      'checklist_rejected_resubmission': _rejectedResubmission,
      'checklist_same_company_approval': _sameCompanyApproval,
    };
  }

  void _showDownloadSnackBar(TemplateDownloadOutcome outcome) {
    SnackBarAction? action;
    if (outcome.requiresReEvaluation) {
      action = SnackBarAction(
        label: 'Transkripte Git',
        textColor: const Color(0xFFFFE082),
        onPressed: () {
          widget.controller.setTabIndex(0);
        },
      );
    } else if (!outcome.succeeded) {
      action = SnackBarAction(
        label: 'Resmî Katalog',
        textColor: const Color(0xFF9AC0F5),
        onPressed: () {
          if (mounted) {
            setState(() => _sectionIndex = 1);
          }
        },
      );
    } else if (outcome.savedFilePath != null) {
      action = SnackBarAction(
        label: 'Paylaş / Aç',
        textColor: const Color(0xFF7CE2A6),
        onPressed: () {
          widget.controller.shareDownloadedOutcome(outcome);
        },
      );
    }

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        backgroundColor: outcome.succeeded
            ? ErciyesColors.navyDeep
            : ErciyesColors.notEligibleFg,
        content: Text(outcome.message),
        action: action,
      ),
    );
  }

  DocumentTemplateOption _resolveSelectedTemplate(
    List<DocumentTemplateOption> fillableTemplates,
  ) {
    for (final tpl in fillableTemplates) {
      if (tpl.templateKey == _selectedTemplateKey) {
        return tpl;
      }
    }
    return fillableTemplates.first;
  }

  Future<void> _handleGenerate(
    DocumentTemplateOption selectedTemplate,
    String startDateText,
    String endDateText,
  ) async {
    final formState = _formKey.currentState;
    if (formState != null && !formState.validate()) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          backgroundColor: ErciyesColors.reviewFg,
          content: Text(
            'Lütfen formdaki zorunlu alanları eksiksiz ve geçerli biçimde doldurun.',
          ),
        ),
      );
      return;
    }

    setState(() => _isGenerating = true);
    await Future<void>.delayed(const Duration(milliseconds: 120));
    if (!mounted) return;
    setState(() => _isGenerating = false);

    final ext = selectedTemplate.supportsPdfOverlay || _outputFormatIndex == 0
        ? 'pdf'
        : 'docx';
    final payload = _buildGeneratePayload(selectedTemplate, ext);

    final outcome = await DocumentPreviewSheet.show(
      context,
      template: selectedTemplate,
      outputExtension: ext,
      studentName: _studentNameCtrl.text.trim(),
      studentNo: _studentNoCtrl.text.trim(),
      companyName: _companyNameCtrl.text.trim().isEmpty
          ? '—'
          : _companyNameCtrl.text.trim(),
      dateRangeText: '$startDateText – $endDateText',
      onDownload: () => widget.controller.generateAndDownloadDocument(
        template: selectedTemplate,
        outputExtension: ext,
        payload: payload,
        authorizationToken: widget.controller.documentAuthorizationToken,
      ),
    );
    if (!mounted || outcome == null) return;
    _showDownloadSnackBar(outcome);
  }

  Future<void> _handleDownloadTemplate(DocumentTemplateOption template) async {
    setState(() => _downloadingTemplateId = template.id);
    final outcome = await widget.controller.downloadOfficialTemplate(template);
    if (!mounted) return;
    setState(() => _downloadingTemplateId = null);
    _showDownloadSnackBar(outcome);
  }

  @override
  Widget build(BuildContext context) {
    final allTemplates = widget.controller.documentTemplates;
    final fillableTemplates = widget.controller.fillableTemplates;
    final selectedTemplate = _resolveSelectedTemplate(
      fillableTemplates.isNotEmpty ? fillableTemplates : allTemplates,
    );

    final calc = widget.controller.lastDateCalculation;
    final startText =
        calc != null ? _formatDate(calc.effectiveStartDate) : '28.06.2027';
    final endText = calc != null ? _formatDate(calc.endDate) : '23.07.2027';
    final workDaysText = '${calc?.countedWorkDays ?? 20}';
    final modeText = (calc?.workdayMode ?? 5) == 6 ? '6 Gün' : '5 Gün';
    final applicationDateText = _formatDate(DateTime.now());

    return RefreshIndicator(
      color: ErciyesColors.navyDeep,
      onRefresh: widget.controller.refreshDocumentTemplates,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 14, 14, 114),
        children: [
          AuthorizationStatusBanner(
            eligibilityResult: widget.controller.eligibilityResult,
            onGoToTranscript: () => widget.controller.setTabIndex(0),
          ),
          const SizedBox(height: 12),
          SmoothSegmentedControl(
            options: [
              'Form Üret (${fillableTemplates.length})',
              'Resmî Katalog (${allTemplates.length})',
            ],
            selectedIndex: _sectionIndex,
            onChanged: (idx) => setState(() => _sectionIndex = idx),
          ),
          const SizedBox(height: 14),
          if (_sectionIndex == 0) ...[
            TemplateSelectorCarousel(
              templates: fillableTemplates,
              selectedTemplateKey: selectedTemplate.templateKey,
              downloadingTemplateId: _downloadingTemplateId,
              onDownloadBlank: _handleDownloadTemplate,
              onSelect: (tpl) => setState(() {
                _selectedTemplateKey = tpl.templateKey;
                if (tpl.supportsPdfOverlay) {
                  _outputFormatIndex = 0;
                }
              }),
            ),
            const SizedBox(height: 14),
            Form(
              key: _formKey,
              autovalidateMode: AutovalidateMode.onUserInteraction,
              child: DocumentFormSections(
              selectedTemplate: selectedTemplate,
              outputFormatIndex: _outputFormatIndex,
              onChangeOutputFormat: (i) =>
                  setState(() => _outputFormatIndex = i),
              studentNameController: _studentNameCtrl,
              studentNoController: _studentNoCtrl,
              academicYearController: _academicYearCtrl,
              phoneController: _phoneCtrl,
              emailController: _emailCtrl,
              studentAddressController: _studentAddressCtrl,
              companyNameController: _companyNameCtrl,
              companyActivityAreaController: _companyActivityAreaCtrl,
              companyPhoneController: _companyPhoneCtrl,
              companyEmailController: _companyEmailCtrl,
              companyAddressController: _companyAddressCtrl,
              supervisorNameController: _supervisorNameCtrl,
              supervisorTitleController: _supervisorTitleCtrl,
              supervisorPhoneController: _supervisorPhoneCtrl,
              supervisorEmailController: _supervisorEmailCtrl,
              startDateText: startText,
              endDateText: endText,
              workDaysText: workDaysText,
              workdayModeText: modeText,
              applicationDateText: applicationDateText,
              hasPreviousInternship: _hasPreviousInternship,
              onToggleHasPreviousInternship: (v) =>
                  setState(() => _hasPreviousInternship = v),
              prevInternship1CompanyController: _prevInternship1CompanyCtrl,
              prevInternship1DaysController: _prevInternship1DaysCtrl,
              prevInternship2CompanyController: _prevInternship2CompanyCtrl,
              prevInternship2DaysController: _prevInternship2DaysCtrl,
              docsCompleted: _docsCompleted,
              companyAgreement: _companyAgreement,
              engineerPresent: _engineerPresent,
              rejectedResubmission: _rejectedResubmission,
              sameCompanyApproval: _sameCompanyApproval,
              onToggleDocsCompleted: (v) => setState(() => _docsCompleted = v),
              onToggleCompanyAgreement: (v) =>
                  setState(() => _companyAgreement = v),
              onToggleEngineerPresent: (v) =>
                  setState(() => _engineerPresent = v),
              onToggleRejectedResubmission: (v) =>
                  setState(() => _rejectedResubmission = v),
              onToggleSameCompanyApproval: (v) =>
                  setState(() => _sameCompanyApproval = v),
              isAuthorized: widget.controller.isDocumentAuthorized,
              isGenerating: _isGenerating,
              onGenerate: () =>
                  _handleGenerate(selectedTemplate, startText, endText),
            ),
            ),
          ] else ...[
            OfficialTemplateCatalog(
              templates: allTemplates,
              syncedFromBackend: widget.controller.templatesSyncedFromBackend,
              isSyncing: widget.controller.isSyncingTemplates,
              downloadingTemplateId: _downloadingTemplateId,
              onRefresh: widget.controller.refreshDocumentTemplates,
              onDownload: _handleDownloadTemplate,
              onFillTemplate: (tpl) => setState(() {
                _selectedTemplateKey = tpl.templateKey;
                if (tpl.supportsPdfOverlay) {
                  _outputFormatIndex = 0;
                }
                _sectionIndex = 0;
              }),
            ),
          ],
        ],
      ),
    );
  }
}

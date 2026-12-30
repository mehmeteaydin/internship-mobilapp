import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/smooth_tab_bar.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';
import 'package:staj_yardimcisi/features/documents/widgets/authorization_status_banner.dart';
import 'package:staj_yardimcisi/features/documents/widgets/document_form_sections.dart';
import 'package:staj_yardimcisi/features/documents/widgets/document_preview_sheet.dart';
import 'package:staj_yardimcisi/features/documents/widgets/official_template_catalog.dart';
import 'package:staj_yardimcisi/features/documents/widgets/template_selector_carousel.dart';

/// Yetkili öğrenci staj belgesi üretici ve 15 resmî Erciyes şablon kataloğu ekranı.
class DocumentsScreen extends StatefulWidget {
  const DocumentsScreen({super.key, required this.controller});

  final InternshipFlowController controller;

  @override
  State<DocumentsScreen> createState() => DocumentsScreenState();
}

class DocumentsScreenState extends State<DocumentsScreen> {
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();
  bool _isGenerating = false;
  String? _downloadingTemplateId;
  TemplateDownloadOutcome? _lastDownloadedOutcome;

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

  DocumentFormDraft get _draft => widget.controller.documentFormDraft;

  @override
  void initState() {
    super.initState();
    final d = _draft;
    _studentNameCtrl = TextEditingController(text: d.studentName);
    _studentNoCtrl = TextEditingController(text: d.studentNo);
    _academicYearCtrl = TextEditingController(text: d.academicYear);
    _phoneCtrl = TextEditingController(text: d.phone);
    _emailCtrl = TextEditingController(text: d.email);
    _studentAddressCtrl = TextEditingController(text: d.studentAddress);

    _companyNameCtrl = TextEditingController(text: d.companyName);
    _companyActivityAreaCtrl = TextEditingController(
      text: d.companyActivityArea,
    );
    _companyPhoneCtrl = TextEditingController(text: d.companyPhone);
    _companyEmailCtrl = TextEditingController(text: d.companyEmail);
    _companyAddressCtrl = TextEditingController(text: d.companyAddress);

    _supervisorNameCtrl = TextEditingController(text: d.supervisorName);
    _supervisorTitleCtrl = TextEditingController(text: d.supervisorTitle);
    _supervisorPhoneCtrl = TextEditingController(text: d.supervisorPhone);
    _supervisorEmailCtrl = TextEditingController(text: d.supervisorEmail);

    _prevInternship1CompanyCtrl = TextEditingController(
      text: d.prevInternship1Company,
    );
    _prevInternship1DaysCtrl = TextEditingController(
      text: d.prevInternship1Days,
    );
    _prevInternship2CompanyCtrl = TextEditingController(
      text: d.prevInternship2Company,
    );
    _prevInternship2DaysCtrl = TextEditingController(
      text: d.prevInternship2Days,
    );

    _bindDraftSync();
    widget.controller.addListener(_handleControllerChanged);
  }

  void _bindDraftSync() {
    _studentNameCtrl.addListener(
      () => _draft.studentName = _studentNameCtrl.text,
    );
    _studentNoCtrl.addListener(() => _draft.studentNo = _studentNoCtrl.text);
    _academicYearCtrl.addListener(
      () => _draft.academicYear = _academicYearCtrl.text,
    );
    _phoneCtrl.addListener(() => _draft.phone = _phoneCtrl.text);
    _emailCtrl.addListener(() => _draft.email = _emailCtrl.text);
    _studentAddressCtrl.addListener(
      () => _draft.studentAddress = _studentAddressCtrl.text,
    );

    _companyNameCtrl.addListener(
      () => _draft.companyName = _companyNameCtrl.text,
    );
    _companyActivityAreaCtrl.addListener(
      () => _draft.companyActivityArea = _companyActivityAreaCtrl.text,
    );
    _companyPhoneCtrl.addListener(
      () => _draft.companyPhone = _companyPhoneCtrl.text,
    );
    _companyEmailCtrl.addListener(
      () => _draft.companyEmail = _companyEmailCtrl.text,
    );
    _companyAddressCtrl.addListener(
      () => _draft.companyAddress = _companyAddressCtrl.text,
    );

    _supervisorNameCtrl.addListener(
      () => _draft.supervisorName = _supervisorNameCtrl.text,
    );
    _supervisorTitleCtrl.addListener(
      () => _draft.supervisorTitle = _supervisorTitleCtrl.text,
    );
    _supervisorPhoneCtrl.addListener(
      () => _draft.supervisorPhone = _supervisorPhoneCtrl.text,
    );
    _supervisorEmailCtrl.addListener(
      () => _draft.supervisorEmail = _supervisorEmailCtrl.text,
    );

    _prevInternship1CompanyCtrl.addListener(
      () => _draft.prevInternship1Company = _prevInternship1CompanyCtrl.text,
    );
    _prevInternship1DaysCtrl.addListener(
      () => _draft.prevInternship1Days = _prevInternship1DaysCtrl.text,
    );
    _prevInternship2CompanyCtrl.addListener(
      () => _draft.prevInternship2Company = _prevInternship2CompanyCtrl.text,
    );
    _prevInternship2DaysCtrl.addListener(
      () => _draft.prevInternship2Days = _prevInternship2DaysCtrl.text,
    );
  }

  void _handleControllerChanged() {
    if (!mounted) return;
    if (_academicYearCtrl.text != _draft.academicYear) {
      _academicYearCtrl.text = _draft.academicYear;
    }
  }

  @override
  void dispose() {
    widget.controller.removeListener(_handleControllerChanged);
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

  List<AcademicPeriodModel> _eligiblePeriods() {
    final eligibleIds =
        widget.controller.eligibilityResult?.selectablePeriodIds;
    if (eligibleIds == null || eligibleIds.isEmpty) return const [];
    return widget.controller.academicPeriods
        .where((p) => eligibleIds.contains(p.id))
        .toList(growable: false);
  }

  String? _resolveSelectedPeriodId(List<AcademicPeriodModel> eligiblePeriods) {
    final current = widget.controller.selectedPeriodId;
    if (eligiblePeriods.isEmpty) return current;
    if (current != null && eligiblePeriods.any((p) => p.id == current)) {
      return current;
    }
    return eligiblePeriods.first.id;
  }

  Map<String, dynamic> _buildGeneratePayload(
    DocumentTemplateOption selectedTemplate,
    String outputExtension,
    String? periodId,
  ) {
    final isControlForm =
        selectedTemplate.templateKey == 'erciyes_control_form';
    final calc = widget.controller.lastDateCalculation;
    final selectedPeriod = widget.controller.findAcademicPeriodById(periodId);
    final resolvedAcademicYear = _academicYearCtrl.text.trim().isNotEmpty
        ? _academicYearCtrl.text.trim()
        : (selectedPeriod?.academicYear ?? '');

    return <String, dynamic>{
      if (periodId != null && periodId.isNotEmpty) 'period_id': periodId,
      'template_key': selectedTemplate.templateKey,
      'output_format': outputExtension,
      'student_name': _studentNameCtrl.text.trim(),
      'student_no': _studentNoCtrl.text.trim(),
      if (resolvedAcademicYear.isNotEmpty)
        'academic_year': resolvedAcademicYear,
      'phone': _phoneCtrl.text.trim(),
      'email': _emailCtrl.text.trim(),
      'address': _studentAddressCtrl.text.trim(),
      if (!isControlForm && calc != null) ...{
        'start_date': _formatIsoDate(calc.effectiveStartDate),
        'end_date': _formatIsoDate(calc.endDate),
        'work_days': calc.countedWorkDays,
        'weekly_work_days': calc.workdayMode,
      },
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
      'has_previous_internship': _draft.hasPreviousInternship,
      if (_draft.hasPreviousInternship &&
          _prevInternship1CompanyCtrl.text.trim().isNotEmpty)
        'prev_internship_1_company': _prevInternship1CompanyCtrl.text.trim(),
      if (_draft.hasPreviousInternship &&
          _prevInternship1DaysCtrl.text.trim().isNotEmpty)
        'prev_internship_1_days': _prevInternship1DaysCtrl.text.trim(),
      if (_draft.hasPreviousInternship &&
          _prevInternship2CompanyCtrl.text.trim().isNotEmpty)
        'prev_internship_2_company': _prevInternship2CompanyCtrl.text.trim(),
      if (_draft.hasPreviousInternship &&
          _prevInternship2DaysCtrl.text.trim().isNotEmpty)
        'prev_internship_2_days': _prevInternship2DaysCtrl.text.trim(),
      'checklist_docs_completed': _draft.docsCompleted,
      'checklist_company_agreement': _draft.companyAgreement,
      'checklist_engineer_present': _draft.engineerPresent,
      'checklist_rejected_resubmission': _draft.rejectedResubmission,
      'checklist_same_company_approval': _draft.sameCompanyApproval,
    };
  }

  void _showDownloadSnackBar(TemplateDownloadOutcome outcome) {
    final messenger = ScaffoldMessenger.of(context);
    messenger.clearSnackBars();

    if (outcome.cancelled) {
      messenger.showSnackBar(
        const SnackBar(
          duration: Duration(seconds: 3),
          backgroundColor: ErciyesColors.inkPrimary,
          content: Text('Dosya kaydetme iptal edildi.'),
        ),
      );
      return;
    }

    if (outcome.succeeded && outcome.savedFilePath != null) {
      setState(() => _lastDownloadedOutcome = outcome);
    }

    SnackBarAction? action;
    if (outcome.requiresReEvaluation) {
      action = SnackBarAction(
        label: 'Yeniden Değerlendir',
        textColor: const Color(0xFFFFE082),
        onPressed: () {
          widget.controller.reEvaluateOrPromptUpload();
        },
      );
    } else if (!outcome.succeeded) {
      action = SnackBarAction(
        label: 'Resmî Katalog',
        textColor: const Color(0xFF9AC0F5),
        onPressed: () {
          if (mounted) {
            setState(() => _draft.sectionIndex = 1);
          }
        },
      );
    } else if (outcome.savedFilePath != null) {
      action = SnackBarAction(
        label: 'Aç',
        textColor: const Color(0xFF7CE2A6),
        onPressed: () {
          widget.controller.openDownloadedOutcome(outcome);
        },
      );
    }

    messenger.showSnackBar(
      SnackBar(
        persist: false,
        duration: const Duration(seconds: 5),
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
      if (tpl.templateKey == _draft.selectedTemplateKey) {
        return tpl;
      }
    }
    return fillableTemplates.first;
  }

  bool _submitAttempted = false;

  bool validateAndReveal() {
    final valid = _formKey.currentState?.validate() ?? true;
    if (!valid) {
      // Hatalar ilk denemeden önce değil, bu andan sonra yazdıkça güncellenir.
      setState(() => _submitAttempted = true);
      _revealInvalidFields();
    }
    return valid;
  }

  /// Hatalı alan içeren kapalı bölümleri açar ve ilk hatalı alana kaydırır.
  void _revealInvalidFields() {
    final formContext = _formKey.currentContext;
    if (formContext == null) return;
    final invalid = <FormFieldState<Object?>>[];
    void visit(Element element) {
      if (element is StatefulElement) {
        final state = element.state;
        if (state is FormFieldState<Object?> && state.hasError) {
          invalid.add(state);
        }
      }
      element.visitChildren(visit);
    }

    formContext.visitChildElements(visit);
    if (invalid.isEmpty) return;
    for (final field in invalid) {
      field.context
          .findAncestorStateOfType<SmoothExpandableCardState>()
          ?.expand();
    }
    Future<void>.delayed(ErciyesMotion.normal, () {
      final target = invalid.first;
      if (!mounted || !target.mounted) return;
      Scrollable.ensureVisible(
        target.context,
        alignment: 0.2,
        duration: ErciyesMotion.normal,
      );
    });
  }

  Future<void> _handleGenerate(
    DocumentTemplateOption selectedTemplate,
    String? periodId,
    String startDateText,
    String endDateText,
  ) async {
    final isControlForm =
        selectedTemplate.templateKey == 'erciyes_control_form';
    if (!isControlForm && widget.controller.lastDateCalculation == null) {
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(
          SnackBar(
            persist: false,
            duration: const Duration(seconds: 5),
            backgroundColor: ErciyesColors.reviewFg,
            content: const Text('Önce staj tarihini hesaplayın.'),
            action: SnackBarAction(
              label: 'Takvime Git',
              textColor: ErciyesColors.surface,
              onPressed: () => widget.controller.setTabIndex(1),
            ),
          ),
        );
      return;
    }

    if (!validateAndReveal()) {
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(
          const SnackBar(
            duration: Duration(seconds: 4),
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

    final ext =
        selectedTemplate.supportsPdfOverlay || _draft.outputFormatIndex == 0
            ? 'pdf'
            : 'docx';
    final payload = _buildGeneratePayload(selectedTemplate, ext, periodId);

    final outcome = await DocumentPreviewSheet.show(
      context,
      template: selectedTemplate,
      outputExtension: ext,
      studentName: _studentNameCtrl.text.trim(),
      studentNo: _studentNoCtrl.text.trim(),
      companyName: _companyNameCtrl.text.trim().isEmpty
          ? '—'
          : _companyNameCtrl.text.trim(),
      dateRangeText: isControlForm
          ? 'Başvuru tarihi: ${_formatDate(DateTime.now())}'
          : '$startDateText – $endDateText',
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

    final eligiblePeriods = _eligiblePeriods();
    final selectedPeriodId = _resolveSelectedPeriodId(eligiblePeriods);
    final calc = widget.controller.lastDateCalculation;
    final hasCalculatedDates = calc != null;
    final startText =
        calc != null ? _formatDate(calc.effectiveStartDate) : 'Hesaplanmadı';
    final endText = calc != null ? _formatDate(calc.endDate) : 'Hesaplanmadı';
    final workDaysText = calc != null ? '${calc.countedWorkDays}' : '—';
    final modeText =
        calc != null ? (calc.workdayMode == 6 ? '6 Gün' : '5 Gün') : '—';
    final applicationDateText = _formatDate(DateTime.now());
    final savedOutcome = _lastDownloadedOutcome;

    return RefreshIndicator(
      color: ErciyesColors.navyDeep,
      onRefresh: widget.controller.refreshDocumentTemplates,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 14, 14, 114),
        children: [
          AuthorizationStatusBanner(
            eligibilityResult: widget.controller.eligibilityResult,
            isAuthorized: widget.controller.isDocumentAuthorized,
            isExpired: widget.controller.documentAuthorizationExpired,
            isRulesChanged: widget.controller.documentRulesChanged,
            remainingDuration: widget.controller.documentAuthorizationRemaining,
            onGoToTranscript: () => widget.controller.setTabIndex(0),
            onReEvaluate: () => widget.controller.reEvaluateOrPromptUpload(),
          ),
          if (savedOutcome != null && savedOutcome.savedFilePath != null) ...[
            const SizedBox(height: 12),
            _SavedFileActionCard(
              outcome: savedOutcome,
              onOpen: () =>
                  widget.controller.openDownloadedOutcome(savedOutcome),
              onShare: () =>
                  widget.controller.shareDownloadedOutcome(savedOutcome),
              onDismiss: () => setState(() => _lastDownloadedOutcome = null),
            ),
          ],
          const SizedBox(height: 12),
          SmoothSegmentedControl(
            options: [
              'Form Üret (${fillableTemplates.length})',
              'Resmî Katalog (${allTemplates.length})',
            ],
            selectedIndex: _draft.sectionIndex,
            onChanged: (idx) => setState(() => _draft.sectionIndex = idx),
          ),
          const SizedBox(height: 14),
          if (_draft.sectionIndex == 0) ...[
            TemplateSelectorCarousel(
              templates: fillableTemplates,
              selectedTemplateKey: selectedTemplate.templateKey,
              downloadingTemplateId: _downloadingTemplateId,
              isOnline: widget.controller.templatesSyncedFromBackend,
              onDownloadBlank: _handleDownloadTemplate,
              onSelect: (tpl) => setState(() {
                _draft.selectedTemplateKey = tpl.templateKey;
                if (tpl.supportsPdfOverlay) {
                  _draft.outputFormatIndex = 0;
                }
              }),
            ),
            const SizedBox(height: 14),
            Form(
              key: _formKey,
              autovalidateMode: _submitAttempted
                  ? AutovalidateMode.onUserInteraction
                  : AutovalidateMode.disabled,
              child: DocumentFormSections(
                selectedTemplate: selectedTemplate,
                outputFormatIndex: _draft.outputFormatIndex,
                onChangeOutputFormat: (i) =>
                    setState(() => _draft.outputFormatIndex = i),
                eligiblePeriods: eligiblePeriods,
                selectedPeriodId: selectedPeriodId,
                onChangePeriod: (pid) =>
                    widget.controller.selectPeriodForDocument(pid),
                hasCalculatedDates: hasCalculatedDates,
                onGoToCalendar: () => widget.controller.setTabIndex(1),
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
                hasPreviousInternship: _draft.hasPreviousInternship,
                onToggleHasPreviousInternship: (v) =>
                    setState(() => _draft.hasPreviousInternship = v),
                prevInternship1CompanyController: _prevInternship1CompanyCtrl,
                prevInternship1DaysController: _prevInternship1DaysCtrl,
                prevInternship2CompanyController: _prevInternship2CompanyCtrl,
                prevInternship2DaysController: _prevInternship2DaysCtrl,
                docsCompleted: _draft.docsCompleted,
                companyAgreement: _draft.companyAgreement,
                engineerPresent: _draft.engineerPresent,
                rejectedResubmission: _draft.rejectedResubmission,
                sameCompanyApproval: _draft.sameCompanyApproval,
                onToggleDocsCompleted: (v) =>
                    setState(() => _draft.docsCompleted = v),
                onToggleCompanyAgreement: (v) =>
                    setState(() => _draft.companyAgreement = v),
                onToggleEngineerPresent: (v) =>
                    setState(() => _draft.engineerPresent = v),
                onToggleRejectedResubmission: (v) =>
                    setState(() => _draft.rejectedResubmission = v),
                onToggleSameCompanyApproval: (v) =>
                    setState(() => _draft.sameCompanyApproval = v),
                isAuthorized: widget.controller.isDocumentAuthorized,
                isGenerating: _isGenerating,
                onGenerate: () => _handleGenerate(
                  selectedTemplate,
                  selectedPeriodId,
                  startText,
                  endText,
                ),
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
                _draft.selectedTemplateKey = tpl.templateKey;
                if (tpl.supportsPdfOverlay) {
                  _draft.outputFormatIndex = 0;
                }
                _draft.sectionIndex = 0;
              }),
            ),
          ],
        ],
      ),
    );
  }
}

class _SavedFileActionCard extends StatelessWidget {
  const _SavedFileActionCard({
    required this.outcome,
    required this.onOpen,
    required this.onShare,
    required this.onDismiss,
  });

  final TemplateDownloadOutcome outcome;
  final VoidCallback onOpen;
  final VoidCallback onShare;
  final VoidCallback onDismiss;

  @override
  Widget build(BuildContext context) {
    return SectionCard(
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.file_download_done_rounded,
                color: ErciyesColors.eligibleFg,
                size: 20,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  outcome.filename,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.titleSmall,
                ),
              ),
              IconButton(
                visualDensity: VisualDensity.compact,
                tooltip: 'Kapat',
                onPressed: onDismiss,
                icon: const Icon(Icons.close_rounded, size: 18),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: ErciyesButton(
                  label: 'Aç',
                  icon: Icons.open_in_new_rounded,
                  compact: true,
                  onPressed: onOpen,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: ErciyesButton(
                  label: 'Paylaş',
                  icon: Icons.share_outlined,
                  variant: ErciyesButtonVariant.outline,
                  compact: true,
                  onPressed: onShare,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

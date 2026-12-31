import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';
import 'package:staj_yardimcisi/features/transcript/widgets/eligibility_result_card.dart';
import 'package:staj_yardimcisi/features/transcript/widgets/pdf_upload_dropzone.dart';
import 'package:staj_yardimcisi/features/transcript/widgets/snapshot_confirmation_card.dart';

/// 3 adımlı akıcı transkript analiz ve uygunluk değerlendirme ekranı.
class TranscriptScreen extends StatefulWidget {
  const TranscriptScreen({super.key, required this.controller});

  final InternshipFlowController controller;

  @override
  State<TranscriptScreen> createState() => _TranscriptScreenState();
}

class _TranscriptScreenState extends State<TranscriptScreen> {
  int _activeStep = 0;
  final ScrollController _scrollController = ScrollController();

  @override
  void initState() {
    super.initState();
    if (widget.controller.eligibilityResult != null) {
      _activeStep = 2;
    } else if (widget.controller.hasTranscriptSession) {
      _activeStep = 1;
    }
  }

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  void _goToStep(int step) {
    HapticFeedback.selectionClick();
    setState(() => _activeStep = step);
    // Yeni adım, önceki adımın kaydırma konumundan değil baştan açılsın.
    if (_scrollController.hasClients) _scrollController.jumpTo(0);
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.controller;
    final hasParsed = c.hasTranscriptSession;
    final hasResult = c.eligibilityResult != null;

    return ListView(
      controller: _scrollController,
      padding: const EdgeInsets.fromLTRB(14, 14, 14, 114),
      children: [
        _StepProgressStrip(
          activeStep: _activeStep,
          canVisitStep1: hasParsed,
          canVisitStep2: hasResult,
          onSelectStep: _goToStep,
        ),
        const SizedBox(height: 14),
        AnimatedSwitcher(
          duration: ErciyesMotion.normal,
          switchInCurve: ErciyesMotion.standard,
          switchOutCurve: Curves.easeInCubic,
          transitionBuilder: (child, anim) {
            final slide = Tween<Offset>(
              begin: const Offset(0.03, 0),
              end: Offset.zero,
            ).animate(anim);
            return FadeTransition(
              opacity: anim,
              child: SlideTransition(position: slide, child: child),
            );
          },
          child: _buildStepBody(context, c),
        ),
      ],
    );
  }

  Widget _buildStepBody(BuildContext context, InternshipFlowController c) {
    if (_activeStep == 1 &&
        c.hasTranscriptSession &&
        c.parsedSnapshot != null) {
      return KeyedSubtree(
        key: const ValueKey('step-confirm'),
        child: SnapshotConfirmationCard(
          fileName: c.uploadedFileName ?? 'transkript.pdf',
          sourceFormat: c.sourceFormat,
          parsed: c.parsedSnapshot!,
          confirmed: c.confirmedSnapshot ?? c.parsedSnapshot!,
          lowConfidenceFields: c.lowConfidenceFields,
          warnings: c.transcriptWarnings,
          isEvaluating: c.isEvaluatingEligibility,
          errorMessage: c.transcriptErrorMessage,
          studentConfirmed: c.studentConfirmed,
          assumeInProgressPassed: c.assumeInProgressPassed,
          onUpdateSnapshot: c.updateConfirmedSnapshot,
          onToggleStudentConfirmed: c.setStudentConfirmed,
          onToggleAssumeInProgress: c.setAssumeInProgressPassed,
          onEvaluate: () async {
            final result = await c.evaluateCurrentEligibility();
            if (!mounted || result == null) return;
            _goToStep(2);
          },
          onReset: () {
            c.resetTranscriptFlow();
            _goToStep(0);
          },
        ),
      );
    }

    if (_activeStep == 2 && c.eligibilityResult != null) {
      return KeyedSubtree(
        key: const ValueKey('step-result'),
        child: EligibilityResultCard(
          result: c.eligibilityResult!,
          isAuthorized: c.isDocumentAuthorized,
          isExpired: c.documentAuthorizationExpired,
          isRulesChanged: c.documentRulesChanged,
          remainingDuration: c.documentAuthorizationRemaining,
          onGoToCalendar: () => c.setTabIndex(1),
          onGoToDocuments: () => c.setTabIndex(3),
          onReEvaluate: () => _goToStep(1),
          onReEvaluateExpired: () async {
            final ok = await c.reEvaluateOrPromptUpload();
            if (!mounted) return;
            if (!ok && !c.hasTranscriptSession) {
              _goToStep(0);
            }
          },
        ),
      );
    }

    return KeyedSubtree(
      key: const ValueKey('step-upload'),
      child: PdfUploadDropzone(
        isAnalyzing: c.isAnalyzingTranscript,
        errorMessage: c.transcriptErrorMessage,
        onPickPdf: (bytes, filename) async {
          final ok = await c.analyzeTranscriptPdf(
            bytes: bytes,
            filename: filename,
          );
          if (!mounted || !ok) return;
          _goToStep(1);
        },
      ),
    );
  }
}

class _StepProgressStrip extends StatelessWidget {
  const _StepProgressStrip({
    required this.activeStep,
    required this.canVisitStep1,
    required this.canVisitStep2,
    required this.onSelectStep,
  });

  final int activeStep;
  final bool canVisitStep1;
  final bool canVisitStep2;
  final ValueChanged<int> onSelectStep;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(6),
      decoration: BoxDecoration(
        color: ErciyesColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: ErciyesColors.border),
      ),
      child: Row(
        children: [
          Expanded(
            child: _StepPill(
              index: 0,
              label: '1. PDF Yükle',
              active: activeStep == 0,
              enabled: true,
              onTap: () => onSelectStep(0),
            ),
          ),
          const SizedBox(width: 6),
          Expanded(
            child: _StepPill(
              index: 1,
              label: '2. Özet Doğrula',
              active: activeStep == 1,
              enabled: canVisitStep1,
              onTap: canVisitStep1 ? () => onSelectStep(1) : null,
            ),
          ),
          const SizedBox(width: 6),
          Expanded(
            child: _StepPill(
              index: 2,
              label: '3. Sonuç',
              active: activeStep == 2,
              enabled: canVisitStep2,
              onTap: canVisitStep2 ? () => onSelectStep(2) : null,
            ),
          ),
        ],
      ),
    );
  }
}

class _StepPill extends StatelessWidget {
  const _StepPill({
    required this.index,
    required this.label,
    required this.active,
    required this.enabled,
    this.onTap,
  });

  final int index;
  final String label;
  final bool active;
  final bool enabled;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return TactileScale(
      onTap: onTap,
      pressedScale: 0.95,
      borderRadius: BorderRadius.circular(11),
      child: AnimatedContainer(
        duration: ErciyesMotion.normal,
        curve: ErciyesMotion.standard,
        padding: const EdgeInsets.symmetric(vertical: 9, horizontal: 6),
        decoration: BoxDecoration(
          color: active ? ErciyesColors.navyDeep : Colors.transparent,
          borderRadius: BorderRadius.circular(11),
        ),
        child: Text(
          label,
          textAlign: TextAlign.center,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: TextStyle(
            fontSize: 12,
            fontWeight: active ? FontWeight.w700 : FontWeight.w600,
            color: active
                ? ErciyesColors.surface
                : (enabled ? ErciyesColors.inkPrimary : ErciyesColors.inkMuted),
          ),
        ),
      ),
    );
  }
}

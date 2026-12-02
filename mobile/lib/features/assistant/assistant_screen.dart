import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/smooth_tab_bar.dart';
import 'package:staj_yardimcisi/features/assistant/widgets/assistant_chat_view.dart';
import 'package:staj_yardimcisi/features/assistant/widgets/rules_matrix_view.dart';

/// Staj Mevzuatı RAG Asistanı ve v3.1.0 Kural Matrisi ekranı.
class AssistantScreen extends StatelessWidget {
  const AssistantScreen({
    super.key,
    required this.controller,
  });

  final InternshipFlowController controller;

  @override
  Widget build(BuildContext context) {
    final segment = controller.assistantSegmentIndex;

    return ListView(
      padding: const EdgeInsets.fromLTRB(14, 14, 14, 114),
      children: [
        SmoothSegmentedControl(
          options: const ['Staj Asistanı (RAG)', 'Kural Matrisi (v3.1)'],
          selectedIndex: segment,
          onChanged: controller.setAssistantSegmentIndex,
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
          child: segment == 0
              ? KeyedSubtree(
                  key: const ValueKey('assistant-chat'),
                  child: AssistantChatView(
                    onGoToTranscript: () => controller.setTabIndex(0),
                  ),
                )
              : const KeyedSubtree(
                  key: ValueKey('rules-matrix'),
                  child: RulesMatrixView(),
                ),
        ),
      ],
    );
  }
}

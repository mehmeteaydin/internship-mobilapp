import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/smooth_tab_bar.dart';
import 'package:staj_yardimcisi/features/assistant/widgets/assistant_chat_view.dart';
import 'package:staj_yardimcisi/features/assistant/widgets/rules_matrix_view.dart';

/// Staj Mevzuatı Asistanı ve canlı Kural Matrisi ekranı.
class AssistantScreen extends StatefulWidget {
  const AssistantScreen({
    super.key,
    required this.controller,
  });

  final InternshipFlowController controller;

  @override
  State<AssistantScreen> createState() => _AssistantScreenState();
}

class _AssistantScreenState extends State<AssistantScreen> {
  final ScrollController _scrollCtrl = ScrollController();
  int _lastMessageCount = 0;

  @override
  void initState() {
    super.initState();
    _lastMessageCount = widget.controller.assistantMessages.length;
    widget.controller.addListener(_handleMessagesChanged);
  }

  void _handleMessagesChanged() {
    final currentCount = widget.controller.assistantMessages.length;
    if (currentCount != _lastMessageCount &&
        widget.controller.assistantSegmentIndex == 0) {
      _lastMessageCount = currentCount;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted || !_scrollCtrl.hasClients) return;
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: ErciyesMotion.normal,
          curve: ErciyesMotion.standard,
        );
      });
    } else {
      _lastMessageCount = currentCount;
    }
  }

  @override
  void dispose() {
    widget.controller.removeListener(_handleMessagesChanged);
    _scrollCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.controller;
    final segment = c.assistantSegmentIndex;
    final versionTag = c.activeRuleVersionTag;
    final matrixLabel =
        versionTag != null ? 'Kural Matrisi ($versionTag)' : 'Kural Matrisi';

    return ListView(
      controller: _scrollCtrl,
      padding: const EdgeInsets.fromLTRB(14, 14, 14, 114),
      children: [
        SmoothSegmentedControl(
          options: ['Staj Asistanı', matrixLabel],
          selectedIndex: segment,
          onChanged: c.setAssistantSegmentIndex,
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
                    controller: c,
                    onGoToTranscript: () => c.setTabIndex(0),
                  ),
                )
              : KeyedSubtree(
                  key: const ValueKey('rules-matrix'),
                  child: RulesMatrixView(controller: c),
                ),
        ),
      ],
    );
  }
}

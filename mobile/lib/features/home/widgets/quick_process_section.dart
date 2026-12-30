import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// ReferansUI "Haberler" bölümünün oranlarına sadık yatay Staj Süreci kartları.
class QuickProcessSection extends StatelessWidget {
  const QuickProcessSection({
    super.key,
    required this.controller,
  });

  final InternshipFlowController controller;

  bool _isStepCompleted(int stepNumber) {
    switch (stepNumber) {
      case 1:
        return controller.eligibilityResult != null;
      case 2:
        return controller.lastDateCalculation != null;
      case 3:
        return controller.isDocumentAuthorized;
      default:
        return false;
    }
  }

  @override
  Widget build(BuildContext context) {
    const steps = ErciyesMockData.processSteps;

    return SectionCard(
      title: 'Staj Süreci',
      trailing: Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
        decoration: BoxDecoration(
          color: ErciyesColors.infoBg,
          borderRadius: BorderRadius.circular(999),
        ),
        child: const Text(
          '4 Adım',
          style: TextStyle(
            fontSize: 11,
            fontWeight: FontWeight.w700,
            color: ErciyesColors.crestBlue,
          ),
        ),
      ),
      child: SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              for (var index = 0; index < steps.length; index++) ...[
                SizedBox(
                  width: 232,
                  child: _ProcessCard(
                    step: steps[index],
                    done: _isStepCompleted(steps[index].stepNumber),
                    onTap: () =>
                        controller.setTabIndex(steps[index].targetTabIndex),
                  ),
                ),
                if (index < steps.length - 1) const SizedBox(width: 12),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _ProcessCard extends StatelessWidget {
  const _ProcessCard({
    required this.step,
    required this.done,
    required this.onTap,
  });

  final ProcessStepItem step;
  final bool done;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return TactileScale(
      onTap: onTap,
      pressedScale: 0.965,
      borderRadius: BorderRadius.circular(16),
      child: Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(16),
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [
              step.accentColor,
              ErciyesColors.navyDeep,
            ],
          ),
        ),
        child: Stack(
          children: [
            Positioned(
              right: -12,
              top: -12,
              child: Icon(
                step.icon,
                size: 92,
                color: const Color(0x18FFFFFF),
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: const Color(0x28FFFFFF),
                          borderRadius: BorderRadius.circular(999),
                        ),
                        child: Text(
                          step.tag,
                          style: const TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w700,
                            color: ErciyesColors.surface,
                          ),
                        ),
                      ),
                      const Spacer(),
                      if (done)
                        const Icon(
                          Icons.check_circle_rounded,
                          size: 18,
                          color: Color(0xFF7CE2A6),
                        ),
                    ],
                  ),
                  const SizedBox(height: 18),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        step.title,
                        style: const TextStyle(
                          fontSize: 15.5,
                          fontWeight: FontWeight.w700,
                          color: ErciyesColors.surface,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        step.subtitle,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 11.5,
                          height: 1.35,
                          color: Color(0xFFDCE6F5),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

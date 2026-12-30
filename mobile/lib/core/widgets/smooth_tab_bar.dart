import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';

/// ReferansUI'daki "Genel Duyurular | Öğrenci Duyuruları" kayan alt çizgili sekme çubuğu.
class SmoothUnderlineTabs extends StatelessWidget {
  const SmoothUnderlineTabs({
    super.key,
    required this.tabs,
    required this.selectedIndex,
    required this.onChanged,
  });

  final List<String> tabs;
  final int selectedIndex;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    assert(tabs.length >= 2);
    final count = tabs.length;

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Row(
          children: [
            for (var i = 0; i < count; i++)
              Expanded(
                child: GestureDetector(
                  behavior: HitTestBehavior.opaque,
                  onTap: () {
                    if (selectedIndex != i) {
                      HapticFeedback.selectionClick();
                      onChanged(i);
                    }
                  },
                  child: Padding(
                    padding: const EdgeInsets.symmetric(vertical: 13, horizontal: 6),
                    child: AnimatedDefaultTextStyle(
                      duration: ErciyesMotion.fast,
                      curve: ErciyesMotion.standard,
                      style: TextStyle(
                        fontSize: 13.5,
                        fontWeight: selectedIndex == i ? FontWeight.w700 : FontWeight.w500,
                        color: selectedIndex == i
                            ? ErciyesColors.crestBlue
                            : ErciyesColors.inkMuted,
                      ),
                      child: Text(
                        tabs[i],
                        textAlign: TextAlign.center,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  ),
                ),
              ),
          ],
        ),
        SizedBox(
          height: 2.5,
          child: LayoutBuilder(
            builder: (context, constraints) {
              final segmentWidth = constraints.maxWidth / count;
              return Stack(
                children: [
                  const Positioned.fill(
                    child: ColoredBox(color: ErciyesColors.border),
                  ),
                  AnimatedPositioned(
                    duration: ErciyesMotion.normal,
                    curve: ErciyesMotion.standard,
                    left: segmentWidth * selectedIndex,
                    top: 0,
                    bottom: 0,
                    width: segmentWidth,
                    child: Container(
                      decoration: const BoxDecoration(
                        color: ErciyesColors.crestBlue,
                        borderRadius: BorderRadius.all(Radius.circular(2)),
                      ),
                    ),
                  ),
                ],
              );
            },
          ),
        ),
      ],
    );
  }
}

/// Kayan pill göstergeli 2-3 seçenekli akıcı segmente kontrol.
class SmoothSegmentedControl extends StatelessWidget {
  const SmoothSegmentedControl({
    super.key,
    required this.options,
    required this.selectedIndex,
    required this.onChanged,
    this.disabledIndices = const <int>{},
  });

  final List<String> options;
  final int selectedIndex;
  final ValueChanged<int> onChanged;
  final Set<int> disabledIndices;

  @override
  Widget build(BuildContext context) {
    assert(options.length >= 2);
    final count = options.length;

    return Container(
      height: 44,
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: ErciyesColors.canvas,
        borderRadius: BorderRadius.circular(13),
        border: Border.all(color: ErciyesColors.border),
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final pillWidth = constraints.maxWidth / count;
          return Stack(
            children: [
              AnimatedPositioned(
                duration: ErciyesMotion.normal,
                curve: ErciyesMotion.standard,
                left: pillWidth * selectedIndex,
                top: 0,
                bottom: 0,
                width: pillWidth,
                child: Container(
                  decoration: BoxDecoration(
                    color: ErciyesColors.navyDeep,
                    borderRadius: BorderRadius.circular(9),
                    boxShadow: const [
                      BoxShadow(
                        color: ErciyesColors.cardShadow,
                        blurRadius: 8,
                        offset: Offset(0, 2),
                      ),
                    ],
                  ),
                ),
              ),
              Row(
                children: [
                  for (var i = 0; i < count; i++)
                    Expanded(
                      child: GestureDetector(
                        behavior: HitTestBehavior.opaque,
                        onTap: disabledIndices.contains(i)
                            ? null
                            : () {
                                if (selectedIndex != i) {
                                  HapticFeedback.selectionClick();
                                  onChanged(i);
                                }
                              },
                        child: Center(
                          child: AnimatedDefaultTextStyle(
                            duration: ErciyesMotion.fast,
                            curve: ErciyesMotion.standard,
                            style: TextStyle(
                              fontSize: 12.5,
                              fontWeight: FontWeight.w600,
                              color: selectedIndex == i
                                  ? ErciyesColors.surface
                                  : (disabledIndices.contains(i)
                                      ? ErciyesColors.inkMuted.withAlpha(140)
                                      : ErciyesColors.inkBody),
                            ),
                            child: Text(
                              options[i],
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            ],
          );
        },
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// 3 resmî Erciyes belge şablonunu yatay seçilebilir kartlar olarak sunar.
class TemplateSelectorCarousel extends StatelessWidget {
  const TemplateSelectorCarousel({
    super.key,
    required this.selectedTemplateKey,
    required this.onSelect,
  });

  final String selectedTemplateKey;
  final ValueChanged<DocumentTemplateOption> onSelect;

  @override
  Widget build(BuildContext context) {
    const templates = ErciyesMockData.documentTemplates;

    return SectionCard(
      title: 'Resmî Belge Şablonu Seçin',
      child: SizedBox(
        height: 150,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          itemCount: templates.length,
          separatorBuilder: (_, __) => const SizedBox(width: 10),
          itemBuilder: (context, index) {
            final tpl = templates[index];
            final selected = tpl.templateKey == selectedTemplateKey;
            return SizedBox(
              width: 244,
              child: TactileScale(
                onTap: () {
                  HapticFeedback.selectionClick();
                  onSelect(tpl);
                },
                pressedScale: 0.965,
                borderRadius: BorderRadius.circular(15),
                child: AnimatedContainer(
                  duration: ErciyesMotion.normal,
                  curve: ErciyesMotion.standard,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: selected
                        ? ErciyesColors.navyDeep
                        : ErciyesColors.surfaceSoft,
                    borderRadius: BorderRadius.circular(15),
                    border: Border.all(
                      color: selected
                          ? ErciyesColors.navyDeep
                          : ErciyesColors.border,
                      width: selected ? 1.5 : 1,
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 8,
                              vertical: 4,
                            ),
                            decoration: BoxDecoration(
                              color: selected
                                  ? const Color(0x28FFFFFF)
                                  : ErciyesColors.infoBg,
                              borderRadius: BorderRadius.circular(999),
                            ),
                            child: Text(
                              tpl.formatLabel,
                              style: TextStyle(
                                fontSize: 10.5,
                                fontWeight: FontWeight.w700,
                                color: selected
                                    ? ErciyesColors.surface
                                    : ErciyesColors.crestBlue,
                              ),
                            ),
                          ),
                          const Spacer(),
                          Icon(
                            selected
                                ? Icons.check_circle_rounded
                                : Icons.radio_button_unchecked_rounded,
                            size: 18,
                            color: selected
                                ? const Color(0xFF7CE2A6)
                                : ErciyesColors.inkMuted,
                          ),
                        ],
                      ),
                      const SizedBox(height: 10),
                      Text(
                        tpl.name,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 13.5,
                          fontWeight: FontWeight.w700,
                          height: 1.25,
                          color: selected
                              ? ErciyesColors.surface
                              : ErciyesColors.inkPrimary,
                        ),
                      ),
                      const Spacer(),
                      Text(
                        tpl.description,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 11.5,
                          color: selected
                              ? const Color(0xFFD5E1F2)
                              : ErciyesColors.inkMuted,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}

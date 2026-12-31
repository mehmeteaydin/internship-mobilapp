import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// ReferansUI "Etkinlikler" bölümüne paralel önemli kurallar ve esaslar karuseli.
class RulesHighlightsSection extends StatelessWidget {
  const RulesHighlightsSection({super.key, required this.onOpenMatrix});

  final VoidCallback onOpenMatrix;

  void _showRuleDetail(BuildContext context, RuleHighlightItem item) {
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: ErciyesColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(20, 14, 20, 22),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Center(
                  child: Container(
                    width: 40,
                    height: 4,
                    decoration: BoxDecoration(
                      color: ErciyesColors.borderStrong,
                      borderRadius: BorderRadius.circular(4),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Container(
                      width: 40,
                      height: 40,
                      decoration: BoxDecoration(
                        color: ErciyesColors.infoBg,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Icon(item.icon, color: ErciyesColors.crestBlue),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            item.title,
                            style: Theme.of(ctx).textTheme.titleMedium,
                          ),
                          Text(
                            item.decisionRef,
                            style: Theme.of(ctx).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(item.detailText, style: Theme.of(ctx).textTheme.bodyLarge),
                const SizedBox(height: 18),
                Row(
                  children: [
                    Expanded(
                      child: ErciyesButton(
                        label: 'Kapat',
                        variant: ErciyesButtonVariant.outline,
                        onPressed: () => Navigator.of(ctx).pop(),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: ErciyesButton(
                        label: 'Kural Matrisi',
                        icon: Icons.account_tree_outlined,
                        onPressed: () {
                          Navigator.of(ctx).pop();
                          onOpenMatrix();
                        },
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    const items = ErciyesMockData.ruleHighlights;

    return SectionCard(
      title: 'Önemli Esaslar ve Kurallar',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Sağ alttaki hızlı menü düğmesi örtmesin diye bağlantı solda durur.
          TactileScale(
            onTap: onOpenMatrix,
            borderRadius: BorderRadius.circular(8),
            child: const Padding(
              padding: EdgeInsets.only(bottom: 10, right: 12),
              child: Text(
                'Matrisi Gör',
                style: TextStyle(
                  fontSize: 12.5,
                  fontWeight: FontWeight.w700,
                  color: ErciyesColors.crestBlue,
                ),
              ),
            ),
          ),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: IntrinsicHeight(
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  for (var index = 0; index < items.length; index++) ...[
                    SizedBox(
                      width: 222,
                      child: TactileScale(
                        onTap: () => _showRuleDetail(context, items[index]),
                        pressedScale: 0.965,
                        borderRadius: BorderRadius.circular(15),
                        child: Container(
                          padding: const EdgeInsets.all(14),
                          decoration: BoxDecoration(
                            color: ErciyesColors.surfaceSoft,
                            borderRadius: BorderRadius.circular(15),
                            border: Border.all(color: ErciyesColors.border),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Row(
                                children: [
                                  Container(
                                    width: 32,
                                    height: 32,
                                    decoration: BoxDecoration(
                                      color: ErciyesColors.infoBg,
                                      borderRadius: BorderRadius.circular(9),
                                    ),
                                    child: Icon(
                                      items[index].icon,
                                      size: 18,
                                      color: ErciyesColors.crestBlue,
                                    ),
                                  ),
                                  const SizedBox(width: 8),
                                  Expanded(
                                    child: Text(
                                      items[index].decisionRef,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: const TextStyle(
                                        fontSize: 10.5,
                                        fontWeight: FontWeight.w700,
                                        color: ErciyesColors.crestBlue,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 12),
                              Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    items[index].title,
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style:
                                        Theme.of(context).textTheme.titleSmall,
                                  ),
                                  const SizedBox(height: 3),
                                  Text(
                                    items[index].shortLine,
                                    maxLines: 2,
                                    overflow: TextOverflow.ellipsis,
                                    style:
                                        Theme.of(context).textTheme.bodySmall,
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                    if (index < items.length - 1) const SizedBox(width: 12),
                  ],
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

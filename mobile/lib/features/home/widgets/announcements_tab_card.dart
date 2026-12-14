import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/smooth_tab_bar.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// ReferansUI'daki "Genel Duyurular | Öğrenci Duyuruları" sekmeli duyuru kartı.
class AnnouncementsTabCard extends StatefulWidget {
  const AnnouncementsTabCard({super.key});

  @override
  State<AnnouncementsTabCard> createState() => _AnnouncementsTabCardState();
}

class _AnnouncementsTabCardState extends State<AnnouncementsTabCard> {
  int _selectedTab = 0;

  void _openAnnouncementDetail(BuildContext context, AnnouncementItem item) {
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
                      padding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 4,
                      ),
                      decoration: BoxDecoration(
                        color: ErciyesColors.infoBg,
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        item.referenceTag,
                        style: const TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                          color: ErciyesColors.crestBlue,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Text(
                      item.dateLabel,
                      style: Theme.of(ctx).textTheme.bodySmall,
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  item.title,
                  style: Theme.of(ctx).textTheme.titleLarge,
                ),
                const SizedBox(height: 10),
                Text(
                  item.summary,
                  style: Theme.of(ctx).textTheme.bodyLarge,
                ),
                const SizedBox(height: 18),
                ErciyesButton(
                  label: 'Kapat',
                  variant: ErciyesButtonVariant.secondary,
                  onPressed: () => Navigator.of(ctx).pop(),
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
    final items = _selectedTab == 0
        ? ErciyesMockData.generalAnnouncements
        : ErciyesMockData.studentAnnouncements;

    return SectionCard(
      padding: EdgeInsets.zero,
      child: Column(
        children: [
          SmoothUnderlineTabs(
            tabs: const ['Genel Duyurular', 'Öğrenci Duyuruları'],
            selectedIndex: _selectedTab,
            onChanged: (idx) => setState(() => _selectedTab = idx),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 14),
            child: AnimatedSwitcher(
              duration: ErciyesMotion.normal,
              switchInCurve: ErciyesMotion.standard,
              transitionBuilder: (child, anim) {
                final slide = Tween<Offset>(
                  begin: const Offset(0.04, 0),
                  end: Offset.zero,
                ).animate(anim);
                return FadeTransition(
                  opacity: anim,
                  child: SlideTransition(position: slide, child: child),
                );
              },
              child: SizedBox(
                key: ValueKey(_selectedTab),
                height: 106,
                child: ListView.separated(
                  scrollDirection: Axis.horizontal,
                  itemCount: items.length,
                  separatorBuilder: (_, __) => const SizedBox(width: 10),
                  itemBuilder: (context, index) {
                    final item = items[index];
                    return SizedBox(
                      width: 266,
                      child: TactileScale(
                        onTap: () => _openAnnouncementDetail(context, item),
                        pressedScale: 0.965,
                        borderRadius: BorderRadius.circular(14),
                        child: Container(
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: ErciyesColors.surfaceSoft,
                            borderRadius: BorderRadius.circular(14),
                            border: Border.all(color: ErciyesColors.border),
                          ),
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.center,
                            children: [
                              Container(
                                width: 38,
                                height: 38,
                                decoration: BoxDecoration(
                                  color: ErciyesColors.infoBg,
                                  borderRadius: BorderRadius.circular(11),
                                ),
                                child: const Icon(
                                  Icons.campaign_outlined,
                                  size: 22,
                                  color: ErciyesColors.crestBlue,
                                ),
                              ),
                              const SizedBox(width: 11),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    Text(
                                      item.title,
                                      maxLines: 2,
                                      overflow: TextOverflow.ellipsis,
                                      style: const TextStyle(
                                        fontSize: 13,
                                        fontWeight: FontWeight.w600,
                                        height: 1.3,
                                        color: ErciyesColors.inkPrimary,
                                      ),
                                    ),
                                    const SizedBox(height: 5),
                                    Text(
                                      '${item.referenceTag} · ${item.dateLabel}',
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: const TextStyle(
                                        fontSize: 11,
                                        fontWeight: FontWeight.w500,
                                        color: ErciyesColors.inkMuted,
                                      ),
                                    ),
                                  ],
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
            ),
          ),
        ],
      ),
    );
  }
}

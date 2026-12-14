import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/features/home/widgets/announcements_tab_card.dart';
import 'package:staj_yardimcisi/features/home/widgets/hero_carousel.dart';
import 'package:staj_yardimcisi/features/home/widgets/quick_hub_fab.dart';
import 'package:staj_yardimcisi/features/home/widgets/quick_process_section.dart';
import 'package:staj_yardimcisi/features/home/widgets/rules_highlights_section.dart';

/// ReferansUI yerleşimini takip eden Erciyes Staj Yardımcısı Ana Sayfa ekranı.
class HomeScreen extends StatelessWidget {
  const HomeScreen({
    super.key,
    required this.controller,
  });

  final InternshipFlowController controller;

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        RefreshIndicator(
          color: ErciyesColors.navyDeep,
          onRefresh: () async {
            await Future<void>.delayed(const Duration(milliseconds: 350));
          },
          child: ListView(
            padding: const EdgeInsets.only(top: 12, bottom: 118),
            children: [
              HeroCarousel(onNavigateTab: controller.setTabIndex),
              const SizedBox(height: 14),
              const Padding(
                padding: EdgeInsets.symmetric(horizontal: 14),
                child: AnnouncementsTabCard(),
              ),
              const SizedBox(height: 14),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 14),
                child: QuickProcessSection(controller: controller),
              ),
              const SizedBox(height: 14),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 14),
                child: RulesHighlightsSection(
                  onOpenMatrix: controller.openRulesMatrix,
                ),
              ),
            ],
          ),
        ),
        Positioned(
          right: 16,
          bottom: 102,
          child: QuickHubFab(onSelectTab: controller.setTabIndex),
        ),
      ],
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/erciyes_crest.dart';

/// Sol hamburger menüden açılan kurumsal gezinme çekmecesi.
class ErciyesDrawer extends StatelessWidget {
  const ErciyesDrawer({super.key, required this.controller});

  final InternshipFlowController controller;

  void _navigateToTab(BuildContext context, int index) {
    HapticFeedback.selectionClick();
    Navigator.of(context).pop();
    controller.setTabIndex(index);
  }

  void _navigateToMatrix(BuildContext context) {
    HapticFeedback.selectionClick();
    Navigator.of(context).pop();
    controller.openRulesMatrix();
  }

  @override
  Widget build(BuildContext context) {
    final versionTag = controller.activeRuleVersionTag;
    final badgeText = versionTag != null
        ? 'Aktif Kural Seti: $versionTag · Belgeniz saklanmaz'
        : 'Belgeniz sunucuda saklanmaz';
    final matrixTitle =
        versionTag != null ? 'Kural Matrisi ($versionTag)' : 'Kural Matrisi';

    return Drawer(
      backgroundColor: ErciyesColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.horizontal(right: Radius.circular(24)),
      ),
      child: Column(
        children: [
          Container(
            width: double.infinity,
            padding: const EdgeInsets.fromLTRB(20, 48, 20, 22),
            decoration: const BoxDecoration(
              color: ErciyesColors.navyDeep,
              borderRadius: BorderRadius.only(bottomRight: Radius.circular(24)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(
                  children: [
                    ErciyesCrest(size: 46),
                    SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'ERCİYES ÜNİVERSİTESİ',
                            style: TextStyle(
                              fontSize: 13.5,
                              fontWeight: FontWeight.w800,
                              color: ErciyesColors.surface,
                              letterSpacing: 0.4,
                            ),
                          ),
                          SizedBox(height: 2),
                          Text(
                            'Mühendislik Fakültesi · Staj Yardımcısı',
                            style: TextStyle(
                              fontSize: 11.5,
                              color: Color(0xFFD2DEF0),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 6,
                  ),
                  decoration: BoxDecoration(
                    color: const Color(0x22FFFFFF),
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    badgeText,
                    style: const TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      color: ErciyesColors.surface,
                    ),
                  ),
                ),
              ],
            ),
          ),
          Expanded(
            child: ListView(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
              children: [
                _DrawerTile(
                  icon: Icons.home_rounded,
                  title: 'Ana Sayfa',
                  selected: controller.tabIndex == 2,
                  onTap: () => _navigateToTab(context, 2),
                ),
                _DrawerTile(
                  icon: Icons.fact_check_rounded,
                  title: 'Transkript & Uygunluk Kontrolü',
                  selected: controller.tabIndex == 0,
                  onTap: () => _navigateToTab(context, 0),
                ),
                _DrawerTile(
                  icon: Icons.calendar_month_rounded,
                  title: 'İş Günü & Akademik Takvim',
                  selected: controller.tabIndex == 1,
                  onTap: () => _navigateToTab(context, 1),
                ),
                _DrawerTile(
                  icon: Icons.description_rounded,
                  title: 'Resmî Belge Üretici',
                  selected: controller.tabIndex == 3,
                  onTap: () => _navigateToTab(context, 3),
                ),
                _DrawerTile(
                  icon: Icons.forum_rounded,
                  title: 'Staj Mevzuat Asistanı',
                  selected: controller.tabIndex == 4 &&
                      controller.assistantSegmentIndex == 0,
                  onTap: () {
                    controller.setAssistantSegmentIndex(0);
                    _navigateToTab(context, 4);
                  },
                ),
                _DrawerTile(
                  icon: Icons.account_tree_rounded,
                  title: matrixTitle,
                  selected: controller.tabIndex == 4 &&
                      controller.assistantSegmentIndex == 1,
                  onTap: () => _navigateToMatrix(context),
                ),
              ],
            ),
          ),
          SafeArea(
            top: false,
            minimum: const EdgeInsets.all(16),
            child: Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: ErciyesColors.surfaceSoft,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: ErciyesColors.border),
              ),
              child: const Row(
                children: [
                  Icon(
                    Icons.lock_outline_rounded,
                    size: 18,
                    color: ErciyesColors.crestBlue,
                  ),
                  SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Öğrenci girişi gerekmez. PDF dosyalarınız sunucuda saklanmaz.',
                      style: TextStyle(
                        fontSize: 11.5,
                        color: ErciyesColors.inkBody,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _DrawerTile extends StatelessWidget {
  const _DrawerTile({
    required this.icon,
    required this.title,
    required this.selected,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Material(
        color: selected ? ErciyesColors.infoBg : Colors.transparent,
        borderRadius: BorderRadius.circular(12),
        child: ListTile(
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          leading: Icon(
            icon,
            color: selected ? ErciyesColors.navyDeep : ErciyesColors.inkMuted,
          ),
          title: Text(
            title,
            style: TextStyle(
              fontSize: 13.5,
              fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
              color:
                  selected ? ErciyesColors.navyDeep : ErciyesColors.inkPrimary,
            ),
          ),
          onTap: onTap,
        ),
      ),
    );
  }
}

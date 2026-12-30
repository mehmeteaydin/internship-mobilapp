import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/widgets/erciyes_crest.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Uygulama üst çubuğu.
class ErciyesAppBar extends StatelessWidget implements PreferredSizeWidget {
  const ErciyesAppBar({
    super.key,
    required this.onMenuTap,
    required this.isAuthorized,
    this.ruleVersionTag,
  });

  final VoidCallback onMenuTap;
  final bool isAuthorized;
  final String? ruleVersionTag;

  @override
  Size get preferredSize => const Size.fromHeight(64);

  void _showPrivacySheet(BuildContext context) {
    final versionLabel =
        ruleVersionTag != null && ruleVersionTag!.trim().isNotEmpty
            ? 'Güncel kural seti: ${ruleVersionTag!.trim()}. '
            : '';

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
                      width: 42,
                      height: 42,
                      decoration: BoxDecoration(
                        color: isAuthorized
                            ? ErciyesColors.eligibleBg
                            : ErciyesColors.infoBg,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Icon(
                        Icons.shield_outlined,
                        color: isAuthorized
                            ? ErciyesColors.eligibleFg
                            : ErciyesColors.crestBlue,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Gizlilik ve Oturum Güvenliği',
                            style: Theme.of(ctx).textTheme.titleMedium,
                          ),
                          Text(
                            isAuthorized
                                ? 'Belge Üretim Yetkisi Aktif'
                                : 'Öğrenci Girişi Gerektirmez',
                            style: Theme.of(ctx).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                const _SecurityBullet(
                  icon: Icons.memory_rounded,
                  title: 'Belgeniz sunucuda saklanmaz',
                  body:
                      'Yüklediğiniz e-Devlet veya OBİSİS transkript PDF dosyaları diske ve veritabanına kaydedilmez; işlem sonunda temizlenir.',
                ),
                const SizedBox(height: 10),
                _SecurityBullet(
                  icon: Icons.verified_user_outlined,
                  title: 'Güvenli Belge Yetkilendirmesi',
                  body:
                      '${versionLabel}Otomatik belge üretimi yalnızca doğrulanmış uygunluk sonuçları için kısa süreli olarak açılır.',
                ),
                const SizedBox(height: 18),
                ErciyesButton(
                  label: 'Anladım',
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
    final subtitleText =
        ruleVersionTag != null && ruleVersionTag!.trim().isNotEmpty
            ? 'STAJ YARDIMCISI · ${ruleVersionTag!.trim()}'
            : 'STAJ YARDIMCISI';

    return Material(
      color: ErciyesColors.surface,
      elevation: 0,
      child: Container(
        decoration: const BoxDecoration(
          color: ErciyesColors.surface,
          border: Border(
            bottom: BorderSide(color: ErciyesColors.border, width: 1),
          ),
        ),
        child: SafeArea(
          bottom: false,
          child: SizedBox(
            height: 62,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 14),
              child: Row(
                children: [
                  ErciyesIconButton(
                    icon: Icons.menu_rounded,
                    onTap: onMenuTap,
                    tooltip: 'Menü',
                    backgroundColor: Colors.transparent,
                    size: 40,
                  ),
                  const Spacer(),
                  const ErciyesCrest(size: 38),
                  const SizedBox(width: 10),
                  Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'ERCİYES ÜNİVERSİTESİ',
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w800,
                          letterSpacing: 0.4,
                          color: ErciyesColors.navyDeep,
                        ),
                      ),
                      const SizedBox(height: 1),
                      Text(
                        subtitleText,
                        style: const TextStyle(
                          fontSize: 9.5,
                          fontWeight: FontWeight.w600,
                          letterSpacing: 0.9,
                          color: ErciyesColors.inkMuted,
                        ),
                      ),
                    ],
                  ),
                  const Spacer(),
                  ErciyesIconButton(
                    icon: Icons.verified_user_outlined,
                    onTap: () => _showPrivacySheet(context),
                    tooltip: 'Gizlilik Durumu',
                    backgroundColor: ErciyesColors.surfaceSoft,
                    iconColor: isAuthorized
                        ? ErciyesColors.eligibleFg
                        : ErciyesColors.crestBlue,
                    size: 38,
                    badgeDot: isAuthorized,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _SecurityBullet extends StatelessWidget {
  const _SecurityBullet({
    required this.icon,
    required this.title,
    required this.body,
  });

  final IconData icon;
  final String title;
  final String body;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: ErciyesColors.surfaceSoft,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: ErciyesColors.border),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 19, color: ErciyesColors.crestBlue),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: Theme.of(context).textTheme.titleSmall),
                const SizedBox(height: 3),
                Text(body, style: Theme.of(context).textTheme.bodySmall),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

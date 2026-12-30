import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';
import 'package:url_launcher/url_launcher.dart';

/// Canlı API destekli, kaynak atıflı Erciyes Staj Mevzuatı Asistanı görünümü.
class AssistantChatView extends StatefulWidget {
  const AssistantChatView({
    super.key,
    required this.controller,
    required this.onGoToTranscript,
  });

  final InternshipFlowController controller;
  final VoidCallback onGoToTranscript;

  @override
  State<AssistantChatView> createState() => _AssistantChatViewState();
}

class _AssistantChatViewState extends State<AssistantChatView> {
  final TextEditingController _inputCtrl = TextEditingController();
  String? _inputError;

  @override
  void dispose() {
    _inputCtrl.dispose();
    super.dispose();
  }

  Future<void> _sendQuestion(String raw) async {
    final question = raw.trim();
    if (widget.controller.isAskingAssistant) return;
    if (question.isEmpty) {
      setState(() => _inputError = 'Lütfen bir soru yazın.');
      return;
    }
    if (question.length < 2) {
      setState(() => _inputError = 'Sorunuz en az 2 karakter olmalıdır.');
      return;
    }
    if (question.length > 1500) {
      setState(() => _inputError = 'Sorunuz en fazla 1500 karakter olabilir.');
      return;
    }
    setState(() => _inputError = null);
    _inputCtrl.clear();
    await widget.controller.askAssistant(question);
  }

  @override
  Widget build(BuildContext context) {
    final messages = widget.controller.assistantMessages;
    final isAsking = widget.controller.isAskingAssistant;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionCard(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Hızlı Mevzuat Başlıkları',
                style: Theme.of(context).textTheme.titleSmall,
              ),
              const SizedBox(height: 8),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: [
                    for (final q in ErciyesMockData.quickQuestions)
                      Padding(
                        padding: const EdgeInsets.only(right: 8),
                        child: TactileScale(
                          onTap: isAsking ? null : () => _sendQuestion(q),
                          pressedScale: 0.96,
                          borderRadius: BorderRadius.circular(999),
                          child: Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 12,
                              vertical: 8,
                            ),
                            decoration: BoxDecoration(
                              color: ErciyesColors.infoBg,
                              borderRadius: BorderRadius.circular(999),
                              border: Border.all(
                                color: ErciyesColors.crestBlue.withAlpha(55),
                              ),
                            ),
                            child: Text(
                              q,
                              style: const TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w600,
                                color: ErciyesColors.navyDeep,
                              ),
                            ),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        for (final msg in messages) ...[
          _MessageBubble(
            message: msg,
            onGoToTranscript: widget.onGoToTranscript,
            onRetry: msg.isError && msg.failedQuestion != null
                ? () => widget.controller.retryAssistantMessage(msg.id)
                : null,
          ),
          const SizedBox(height: 10),
        ],
        AnimatedSwitcher(
          duration: ErciyesMotion.fast,
          child: isAsking
              ? const Padding(
                  key: ValueKey('typing'),
                  padding: EdgeInsets.only(bottom: 10),
                  child: Align(
                    alignment: Alignment.centerLeft,
                    child: StatusBadge(
                      label: 'Resmî kaynaklar taranıyor...',
                      foreground: ErciyesColors.crestBlue,
                      background: ErciyesColors.infoBg,
                      icon: Icons.menu_book_outlined,
                    ),
                  ),
                )
              : const SizedBox.shrink(key: ValueKey('idle')),
        ),
        SectionCard(
          padding: const EdgeInsets.fromLTRB(12, 8, 8, 8),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _inputCtrl,
                      maxLength: 1500,
                      onSubmitted: _sendQuestion,
                      onChanged: (_) {
                        if (_inputError != null) {
                          setState(() => _inputError = null);
                        }
                      },
                      decoration: const InputDecoration(
                        counterText: '',
                        hintText:
                            'Staj yönergesi veya teslim süresi hakkında sorun...',
                        border: InputBorder.none,
                        enabledBorder: InputBorder.none,
                        focusedBorder: InputBorder.none,
                        filled: false,
                        contentPadding: EdgeInsets.symmetric(horizontal: 6),
                      ),
                    ),
                  ),
                  const SizedBox(width: 6),
                  ErciyesButton(
                    label: 'Sor',
                    icon: Icons.send_rounded,
                    expanded: false,
                    compact: true,
                    isLoading: isAsking,
                    onPressed:
                        isAsking ? null : () => _sendQuestion(_inputCtrl.text),
                  ),
                ],
              ),
              if (_inputError != null) ...[
                Padding(
                  padding: const EdgeInsets.fromLTRB(6, 4, 6, 2),
                  child: Text(
                    _inputError!,
                    style: const TextStyle(
                      fontSize: 11.5,
                      fontWeight: FontWeight.w500,
                      color: ErciyesColors.notEligibleFg,
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }
}

class _MessageBubble extends StatelessWidget {
  const _MessageBubble({
    required this.message,
    required this.onGoToTranscript,
    this.onRetry,
  });

  final AssistantMessageModel message;
  final VoidCallback onGoToTranscript;
  final VoidCallback? onRetry;

  Future<void> _openCitationUrl(BuildContext context, String rawUrl) async {
    final uri = Uri.tryParse(rawUrl.trim());
    if (uri == null || (uri.scheme != 'https' && uri.scheme != 'http')) {
      return;
    }
    try {
      final launched = await launchUrl(
        uri,
        mode: LaunchMode.externalApplication,
      );
      if (!launched && context.mounted) {
        ScaffoldMessenger.of(context)
          ..clearSnackBars()
          ..showSnackBar(
            const SnackBar(
              duration: Duration(seconds: 3),
              content: Text('Kaynak bağlantısı açılamadı.'),
            ),
          );
      }
    } catch (_) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(
          const SnackBar(
            duration: Duration(seconds: 3),
            content: Text('Kaynak bağlantısı açılamadı.'),
          ),
        );
    }
  }

  Widget? _buildStatusBanner() {
    if (message.isError) {
      return const _StatusNoticeStrip(
        icon: Icons.cloud_off_rounded,
        label: 'Asistana ulaşılamadı',
        foreground: ErciyesColors.notEligibleFg,
        background: ErciyesColors.notEligibleBg,
      );
    }
    if (message.conflictDetected ||
        message.status == AssistantStatus.conflictDetected) {
      return const _StatusNoticeStrip(
        icon: Icons.compare_arrows_rounded,
        label: 'Kaynak çakışması tespit edildi · Üst öncelikli esas uygulandı',
        foreground: ErciyesColors.reviewFg,
        background: ErciyesColors.reviewBg,
      );
    }
    switch (message.status) {
      case AssistantStatus.promptInjectionBlocked:
        return const _StatusNoticeStrip(
          icon: Icons.gpp_maybe_outlined,
          label: 'Güvenlik nedeniyle bu istek yanıtlanmadı',
          foreground: ErciyesColors.notEligibleFg,
          background: ErciyesColors.notEligibleBg,
        );
      case AssistantStatus.outOfScope:
        return const _StatusNoticeStrip(
          icon: Icons.info_outline_rounded,
          label: 'Staj mevzuatı kapsamı dışında',
          foreground: ErciyesColors.inkBody,
          background: ErciyesColors.surfaceSoft,
        );
      case AssistantStatus.eligibilityRedirect:
        return const _StatusNoticeStrip(
          icon: Icons.fact_check_outlined,
          label: 'Kişisel uygunluk değerlendirmesi için Transkript adımına geçin',
          foreground: ErciyesColors.infoFg,
          background: ErciyesColors.infoBg,
        );
      case AssistantStatus.answered:
      case AssistantStatus.conflictDetected:
        return null;
    }
  }

  @override
  Widget build(BuildContext context) {
    if (message.isUser) {
      return Align(
        alignment: Alignment.centerRight,
        child: Container(
          constraints: const BoxConstraints(maxWidth: 310),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
          decoration: const BoxDecoration(
            color: ErciyesColors.navyDeep,
            borderRadius: BorderRadius.only(
              topLeft: Radius.circular(16),
              topRight: Radius.circular(16),
              bottomLeft: Radius.circular(16),
              bottomRight: Radius.circular(4),
            ),
          ),
          child: Text(
            message.text,
            style: const TextStyle(
              fontSize: 13.5,
              height: 1.4,
              color: ErciyesColors.surface,
            ),
          ),
        ),
      );
    }

    final statusBanner = _buildStatusBanner();

    return SectionCard(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (statusBanner != null) ...[
            statusBanner,
            const SizedBox(height: 10),
          ],
          if (message.piiMasked) ...[
            const Padding(
              padding: EdgeInsets.only(bottom: 8),
              child: StatusBadge(
                label: 'Kişisel bilgiler gizlendi',
                foreground: ErciyesColors.crestBlue,
                background: ErciyesColors.infoBg,
                icon: Icons.privacy_tip_outlined,
                compact: true,
              ),
            ),
          ],
          Text(
            message.text,
            style: Theme.of(context).textTheme.bodyLarge,
          ),
          if (message.isError && onRetry != null) ...[
            const SizedBox(height: 10),
            ErciyesButton(
              label: 'Tekrar Dene',
              icon: Icons.refresh_rounded,
              variant: ErciyesButtonVariant.outline,
              compact: true,
              onPressed: onRetry,
            ),
          ],
          if (message.redirectToTranscript) ...[
            const SizedBox(height: 10),
            ErciyesButton(
              label: 'Transkript Analizine Geç',
              icon: Icons.fact_check_outlined,
              variant: ErciyesButtonVariant.secondary,
              compact: true,
              onPressed: onGoToTranscript,
            ),
          ],
          if (message.citations.isNotEmpty) ...[
            const SizedBox(height: 12),
            const Divider(height: 1),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final c in message.citations)
                  _CitationChip(
                    citation: c,
                    onOpenUrl: c.sourceUrl.trim().isNotEmpty
                        ? () => _openCitationUrl(context, c.sourceUrl)
                        : null,
                  ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class _StatusNoticeStrip extends StatelessWidget {
  const _StatusNoticeStrip({
    required this.icon,
    required this.label,
    required this.foreground,
    required this.background,
  });

  final IconData icon;
  final String label;
  final Color foreground;
  final Color background;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(11),
        border: Border.all(color: foreground.withAlpha(65)),
      ),
      child: Row(
        children: [
          Icon(icon, size: 17, color: foreground),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              label,
              style: TextStyle(
                fontSize: 11.5,
                fontWeight: FontWeight.w700,
                color: foreground,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _CitationChip extends StatelessWidget {
  const _CitationChip({
    required this.citation,
    this.onOpenUrl,
  });

  final CitationModel citation;
  final VoidCallback? onOpenUrl;

  @override
  Widget build(BuildContext context) {
    final content = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        StatusBadge.priority(citation.priority),
        const SizedBox(height: 3),
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Flexible(
              child: Text(
                '${citation.sourceTitle} · ${citation.articleNo}',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: onOpenUrl != null
                          ? ErciyesColors.crestBlue
                          : ErciyesColors.inkBody,
                      decoration: onOpenUrl != null
                          ? TextDecoration.underline
                          : TextDecoration.none,
                    ),
              ),
            ),
            if (onOpenUrl != null) ...[
              const SizedBox(width: 4),
              const Icon(
                Icons.open_in_new_rounded,
                size: 13,
                color: ErciyesColors.crestBlue,
              ),
            ],
          ],
        ),
      ],
    );

    if (onOpenUrl == null) {
      return content;
    }

    return InkWell(
      borderRadius: BorderRadius.circular(8),
      onTap: onOpenUrl,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 2),
        child: content,
      ),
    );
  }
}

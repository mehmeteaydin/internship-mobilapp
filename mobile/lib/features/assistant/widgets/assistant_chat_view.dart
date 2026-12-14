import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/core/data/erciyes_mock_data.dart';
import 'package:staj_yardimcisi/core/models/internship_models.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/core/widgets/section_card.dart';
import 'package:staj_yardimcisi/core/widgets/status_badge.dart';
import 'package:staj_yardimcisi/core/widgets/tactile_button.dart';

/// Kaynak öncelikli ve atıflı Erciyes Staj Mevzuatı Asistanı görünümü.
class AssistantChatView extends StatefulWidget {
  const AssistantChatView({
    super.key,
    required this.onGoToTranscript,
  });

  final VoidCallback onGoToTranscript;

  @override
  State<AssistantChatView> createState() => _AssistantChatViewState();
}

class _AssistantChatViewState extends State<AssistantChatView> {
  final TextEditingController _inputCtrl = TextEditingController();
  final List<AssistantMessageModel> _messages = [
    const AssistantMessageModel(
      id: 'welcome',
      isUser: false,
      status: AssistantStatus.answered,
      text:
          'Merhaba! Ben Erciyes Staj Mevzuatı Asistanıyım. Yönerge, Bölüm Komisyonu Kararları (2026/01–2026/08) ve SSS kaynaklarına dayalı sorularınızı yanıtlayabilirim.',
      citations: [
        CitationModel(
          sourceTitle: 'Bölüm Staj Komisyonu Esasları',
          articleNo: 'Sürüm 2026.2',
          priority: 2,
          sourceVersion: '2026.2',
        ),
      ],
    ),
  ];
  bool _isTyping = false;

  @override
  void dispose() {
    _inputCtrl.dispose();
    super.dispose();
  }

  Future<void> _sendQuestion(String raw) async {
    final question = raw.trim();
    if (question.isEmpty || _isTyping) return;
    _inputCtrl.clear();

    setState(() {
      _messages.add(
        AssistantMessageModel(
          id: 'u-${_messages.length}',
          isUser: true,
          text: question,
          status: AssistantStatus.answered,
        ),
      );
      _isTyping = true;
    });

    await Future<void>.delayed(const Duration(milliseconds: 360));
    if (!mounted) return;
    final reply = ErciyesMockData.buildAssistantReply(question);
    setState(() {
      _isTyping = false;
      _messages.add(
        AssistantMessageModel(
          id: 'a-${_messages.length}',
          isUser: false,
          text: reply.text,
          status: reply.status,
          citations: reply.citations,
          conflictDetected: reply.conflictDetected,
          redirectToTranscript: reply.redirectToTranscript,
        ),
      );
    });
  }

  @override
  Widget build(BuildContext context) {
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
                          onTap: () => _sendQuestion(q),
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
        for (final msg in _messages) ...[
          _MessageBubble(
            message: msg,
            onGoToTranscript: widget.onGoToTranscript,
          ),
          const SizedBox(height: 10),
        ],
        AnimatedSwitcher(
          duration: ErciyesMotion.fast,
          child: _isTyping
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
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _inputCtrl,
                  onSubmitted: _sendQuestion,
                  decoration: const InputDecoration(
                    hintText: 'Staj yönergesi veya teslim süresi hakkında sorun...',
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
                onPressed: () => _sendQuestion(_inputCtrl.text),
              ),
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
  });

  final AssistantMessageModel message;
  final VoidCallback onGoToTranscript;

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

    return SectionCard(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (message.conflictDetected) ...[
            Container(
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: ErciyesColors.reviewBg,
                borderRadius: BorderRadius.circular(11),
                border: Border.all(color: ErciyesColors.reviewFg.withAlpha(65)),
              ),
              child: const Row(
                children: [
                  Icon(
                    Icons.compare_arrows_rounded,
                    size: 17,
                    color: ErciyesColors.reviewFg,
                  ),
                  SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'Kaynak Çakışması Çözümü · Bölüm Komisyonu Esasları Öncelikli Uygulandı',
                      style: TextStyle(
                        fontSize: 11.5,
                        fontWeight: FontWeight.w700,
                        color: ErciyesColors.reviewFg,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
          Text(
            message.text,
            style: Theme.of(context).textTheme.bodyLarge,
          ),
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
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final c in message.citations)
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      StatusBadge.priority(c.priority),
                      const SizedBox(height: 3),
                      Text(
                        '${c.sourceTitle} · ${c.articleNo}',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

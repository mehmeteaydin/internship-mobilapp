import 'dart:async';

import 'package:flutter/material.dart';
import 'package:staj_yardimcisi/app/navigation/erciyes_app_bar.dart';
import 'package:staj_yardimcisi/app/navigation/erciyes_bottom_nav_bar.dart';
import 'package:staj_yardimcisi/app/navigation/erciyes_drawer.dart';
import 'package:staj_yardimcisi/core/state/internship_flow_controller.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';
import 'package:staj_yardimcisi/features/assistant/assistant_screen.dart';
import 'package:staj_yardimcisi/features/calendar/calendar_screen.dart';
import 'package:staj_yardimcisi/features/documents/documents_screen.dart';
import 'package:staj_yardimcisi/features/home/home_screen.dart';
import 'package:staj_yardimcisi/features/transcript/transcript_screen.dart';

/// Uygulamanın ana gezinme kabuğu.
class AppShell extends StatefulWidget {
  const AppShell({
    super.key,
    this.controller,
  });

  final InternshipFlowController? controller;

  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();
  late final InternshipFlowController _controller;
  late final bool _ownsController;
  bool _isDrawerOpen = false;
  int _lastTabIndex = 2;

  @override
  void initState() {
    super.initState();
    _ownsController = widget.controller == null;
    _controller = widget.controller ?? InternshipFlowController();
    _lastTabIndex = _controller.tabIndex;
    _controller.addListener(_onControllerChanged);
    unawaited(_controller.syncPublicData());
  }

  void _onControllerChanged() {
    if (!mounted) return;
    if (_controller.tabIndex != _lastTabIndex) {
      _lastTabIndex = _controller.tabIndex;
      ScaffoldMessenger.of(context).clearSnackBars();
    }
  }

  @override
  void dispose() {
    _controller.removeListener(_onControllerChanged);
    if (_ownsController) {
      _controller.dispose();
    }
    super.dispose();
  }

  Widget _buildTabContent(int index) {
    switch (index) {
      case 0:
        return TranscriptScreen(
          key: const ValueKey('tab-0'),
          controller: _controller,
        );
      case 1:
        return CalendarScreen(
          key: const ValueKey('tab-1'),
          controller: _controller,
        );
      case 2:
        return HomeScreen(
          key: const ValueKey('tab-2'),
          controller: _controller,
        );
      case 3:
        return DocumentsScreen(
          key: const ValueKey('tab-3'),
          controller: _controller,
        );
      case 4:
      default:
        return AssistantScreen(
          key: const ValueKey('tab-4'),
          controller: _controller,
        );
    }
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _controller,
      builder: (context, _) {
        final canPop = !_isDrawerOpen && _controller.tabIndex == 2;
        return PopScope<Object?>(
          canPop: canPop,
          onPopInvokedWithResult: (didPop, _) {
            if (didPop) return;
            if (_isDrawerOpen) {
              _scaffoldKey.currentState?.closeDrawer();
              return;
            }
            if (_controller.tabIndex != 2) {
              _controller.setTabIndex(2);
            }
          },
          child: Scaffold(
            key: _scaffoldKey,
            extendBody: true,
            backgroundColor: ErciyesColors.canvas,
            drawer: ErciyesDrawer(controller: _controller),
            onDrawerChanged: (opened) {
              if (_isDrawerOpen != opened) {
                setState(() => _isDrawerOpen = opened);
              }
            },
            appBar: ErciyesAppBar(
              isAuthorized: _controller.isDocumentAuthorized,
              ruleVersionTag: _controller.activeRuleVersionTag,
              onMenuTap: () => _scaffoldKey.currentState?.openDrawer(),
            ),
            body: Column(
              children: [
                if (_controller.isOffline)
                  _OfflineBanner(
                    isSyncing: _controller.isSyncingAny,
                    onRetry: _controller.syncPublicData,
                  ),
                Expanded(
                  child: AnimatedSwitcher(
                    duration: ErciyesMotion.normal,
                    switchInCurve: ErciyesMotion.standard,
                    switchOutCurve: Curves.easeInCubic,
                    transitionBuilder: (child, animation) {
                      final slide = Tween<Offset>(
                        begin: const Offset(0, 0.025),
                        end: Offset.zero,
                      ).animate(animation);
                      return FadeTransition(
                        opacity: animation,
                        child: SlideTransition(position: slide, child: child),
                      );
                    },
                    child: _buildTabContent(_controller.tabIndex),
                  ),
                ),
              ],
            ),
            bottomNavigationBar: ErciyesBottomNavBar(
              selectedIndex: _controller.tabIndex,
              onSelect: (index) {
                ScaffoldMessenger.of(context).clearSnackBars();
                _controller.setTabIndex(index);
              },
            ),
          ),
        );
      },
    );
  }
}

class _OfflineBanner extends StatelessWidget {
  const _OfflineBanner({
    required this.isSyncing,
    required this.onRetry,
  });

  final bool isSyncing;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: ErciyesColors.reviewBg,
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
        decoration: BoxDecoration(
          border: Border(
            bottom: BorderSide(color: ErciyesColors.reviewFg.withAlpha(65)),
          ),
        ),
        child: Row(
          children: [
            const Icon(
              Icons.wifi_off_rounded,
              size: 16,
              color: ErciyesColors.reviewFg,
            ),
            const SizedBox(width: 8),
            const Expanded(
              child: Text(
                'Çevrimdışı: bilgiler güncel olmayabilir',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: ErciyesColors.reviewFg,
                ),
              ),
            ),
            TextButton(
              style: TextButton.styleFrom(
                visualDensity: VisualDensity.compact,
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                foregroundColor: ErciyesColors.reviewFg,
              ),
              onPressed: isSyncing ? null : onRetry,
              child: isSyncing
                  ? const SizedBox(
                      width: 14,
                      height: 14,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: ErciyesColors.reviewFg,
                      ),
                    )
                  : const Text(
                      'Yeniden Dene',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

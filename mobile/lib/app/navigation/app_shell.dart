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
  const AppShell({super.key});

  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();
  late final InternshipFlowController _controller;

  @override
  void initState() {
    super.initState();
    _controller = InternshipFlowController();
    unawaited(_controller.refreshAcademicCalendar());
  }

  @override
  void dispose() {
    _controller.dispose();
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
        return Scaffold(
          key: _scaffoldKey,
          extendBody: true,
          backgroundColor: ErciyesColors.canvas,
          drawer: ErciyesDrawer(controller: _controller),
          appBar: ErciyesAppBar(
            isAuthorized: _controller.isDocumentAuthorized,
            onMenuTap: () => _scaffoldKey.currentState?.openDrawer(),
          ),
          body: AnimatedSwitcher(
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
          bottomNavigationBar: ErciyesBottomNavBar(
            selectedIndex: _controller.tabIndex,
            onSelect: _controller.setTabIndex,
          ),
        );
      },
    );
  }
}

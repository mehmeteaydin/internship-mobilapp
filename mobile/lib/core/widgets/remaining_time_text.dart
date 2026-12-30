import 'dart:async';

import 'package:flutter/material.dart';

String formatRemainingTime(Duration duration) {
  final totalSeconds = duration.inSeconds.clamp(0, 86400);
  final minutes = totalSeconds ~/ 60;
  final seconds = totalSeconds % 60;
  if (minutes > 0) {
    return '$minutes dk ${seconds.toString().padLeft(2, '0')} sn';
  }
  return '$seconds sn';
}

/// Kalan süreyi saniyede bir yenileyen metin; ekranın geri kalanını yeniden çizmez.
class RemainingTimeText extends StatefulWidget {
  const RemainingTimeText({
    super.key,
    required this.remaining,
    required this.builder,
    this.style,
  });

  final Duration remaining;
  final String Function(String formatted) builder;
  final TextStyle? style;

  @override
  State<RemainingTimeText> createState() => _RemainingTimeTextState();
}

class _RemainingTimeTextState extends State<RemainingTimeText> {
  late Duration _remaining = widget.remaining;
  final Stopwatch _elapsed = Stopwatch()..start();
  late final Timer _timer;

  @override
  void initState() {
    super.initState();
    _timer = Timer.periodic(const Duration(seconds: 1), (_) {
      setState(() => _remaining = widget.remaining - _elapsed.elapsed);
    });
  }

  @override
  void didUpdateWidget(covariant RemainingTimeText oldWidget) {
    super.didUpdateWidget(oldWidget);
    _elapsed
      ..reset()
      ..start();
    _remaining = widget.remaining;
  }

  @override
  void dispose() {
    _timer.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Text(
      widget.builder(formatRemainingTime(_remaining)),
      style: widget.style,
    );
  }
}

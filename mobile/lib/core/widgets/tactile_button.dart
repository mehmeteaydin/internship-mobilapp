import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_colors.dart';
import 'package:staj_yardimcisi/core/theme/erciyes_motion.dart';

enum ErciyesButtonVariant { primary, secondary, outline, ghost }

/// Basışta mikro ölçeklenme ve yaylı serbest bırakma sunan dokunsal sarmalayıcı.
class TactileScale extends StatefulWidget {
  const TactileScale({
    super.key,
    required this.child,
    this.onTap,
    this.pressedScale = 0.965,
    this.borderRadius = const BorderRadius.all(Radius.circular(14)),
    this.enableHaptics = true,
  });

  final Widget child;
  final VoidCallback? onTap;
  final double pressedScale;
  final BorderRadius borderRadius;
  final bool enableHaptics;

  @override
  State<TactileScale> createState() => _TactileScaleState();
}

class _TactileScaleState extends State<TactileScale> {
  bool _pressed = false;

  void _setPressed(bool value) {
    if (widget.onTap == null) return;
    if (_pressed != value) {
      setState(() => _pressed = value);
    }
  }

  void _handleTap() {
    if (widget.onTap == null) return;
    if (widget.enableHaptics) {
      HapticFeedback.lightImpact();
    }
    widget.onTap!();
  }

  @override
  Widget build(BuildContext context) {
    final enabled = widget.onTap != null;
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTapDown: enabled ? (_) => _setPressed(true) : null,
      onTapUp: enabled ? (_) => _setPressed(false) : null,
      onTapCancel: enabled ? () => _setPressed(false) : null,
      onTap: enabled ? _handleTap : null,
      child: AnimatedScale(
        scale: _pressed ? widget.pressedScale : 1.0,
        duration: _pressed ? ErciyesMotion.press : ErciyesMotion.release,
        curve: _pressed ? ErciyesMotion.standard : ErciyesMotion.springOut,
        child: ClipRRect(
          borderRadius: widget.borderRadius,
          child: widget.child,
        ),
      ),
    );
  }
}

/// Akıcı renk, gölge ve ölçek geçişli kurumsal Erciyes butonu.
class ErciyesButton extends StatefulWidget {
  const ErciyesButton({
    super.key,
    required this.label,
    this.onPressed,
    this.icon,
    this.variant = ErciyesButtonVariant.primary,
    this.isLoading = false,
    this.expanded = true,
    this.compact = false,
  });

  final String label;
  final VoidCallback? onPressed;
  final IconData? icon;
  final ErciyesButtonVariant variant;
  final bool isLoading;
  final bool expanded;
  final bool compact;

  @override
  State<ErciyesButton> createState() => _ErciyesButtonState();
}

class _ErciyesButtonState extends State<ErciyesButton> {
  bool _pressed = false;

  bool get _enabled => widget.onPressed != null && !widget.isLoading;

  Color _backgroundColor() {
    if (!_enabled) {
      return widget.variant == ErciyesButtonVariant.ghost ||
              widget.variant == ErciyesButtonVariant.outline
          ? ErciyesColors.surfaceSoft
          : const Color(0xFFCBD5E1);
    }
    switch (widget.variant) {
      case ErciyesButtonVariant.primary:
        return _pressed ? ErciyesColors.navyMid : ErciyesColors.navyDeep;
      case ErciyesButtonVariant.secondary:
        return _pressed ? const Color(0xFFDCE6F7) : ErciyesColors.infoBg;
      case ErciyesButtonVariant.outline:
        return _pressed ? ErciyesColors.surfaceSoft : ErciyesColors.surface;
      case ErciyesButtonVariant.ghost:
        return _pressed ? ErciyesColors.surfaceSoft : Colors.transparent;
    }
  }

  Color _foregroundColor() {
    if (!_enabled) return ErciyesColors.inkMuted;
    switch (widget.variant) {
      case ErciyesButtonVariant.primary:
        return ErciyesColors.surface;
      case ErciyesButtonVariant.secondary:
      case ErciyesButtonVariant.outline:
      case ErciyesButtonVariant.ghost:
        return ErciyesColors.navyDeep;
    }
  }

  BorderSide _borderSide() {
    if (widget.variant == ErciyesButtonVariant.outline) {
      return BorderSide(
        color: _enabled ? ErciyesColors.borderStrong : ErciyesColors.border,
      );
    }
    return BorderSide.none;
  }

  @override
  Widget build(BuildContext context) {
    final fg = _foregroundColor();
    final height = widget.compact ? 40.0 : 48.0;
    final radius = BorderRadius.circular(widget.compact ? 11 : 14);

    final content = AnimatedContainer(
      duration: ErciyesMotion.fast,
      curve: ErciyesMotion.standard,
      height: height,
      padding: EdgeInsets.symmetric(horizontal: widget.compact ? 14 : 18),
      decoration: BoxDecoration(
        color: _backgroundColor(),
        borderRadius: radius,
        border: Border.fromBorderSide(_borderSide()),
        boxShadow: _enabled && widget.variant == ErciyesButtonVariant.primary
            ? [
                BoxShadow(
                  color: ErciyesColors.navyDeep.withAlpha(_pressed ? 24 : 46),
                  blurRadius: _pressed ? 6 : 14,
                  offset: Offset(0, _pressed ? 2 : 5),
                ),
              ]
            : const [],
      ),
      child: AnimatedSwitcher(
        duration: ErciyesMotion.fast,
        child: widget.isLoading
            ? SizedBox(
                key: const ValueKey('loading'),
                width: 20,
                height: 20,
                child: CircularProgressIndicator(
                  strokeWidth: 2.2,
                  valueColor: AlwaysStoppedAnimation<Color>(fg),
                ),
              )
            : Row(
                key: const ValueKey('content'),
                mainAxisSize: widget.expanded ? MainAxisSize.max : MainAxisSize.min,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  if (widget.icon != null) ...[
                    Icon(widget.icon, size: widget.compact ? 17 : 19, color: fg),
                    const SizedBox(width: 8),
                  ],
                  Flexible(
                    child: Text(
                      widget.label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: widget.compact ? 13 : 14,
                        fontWeight: FontWeight.w600,
                        letterSpacing: 0.1,
                        color: fg,
                      ),
                    ),
                  ),
                ],
              ),
      ),
    );

    return GestureDetector(
      onTapDown: _enabled ? (_) => setState(() => _pressed = true) : null,
      onTapUp: _enabled ? (_) => setState(() => _pressed = false) : null,
      onTapCancel: _enabled ? () => setState(() => _pressed = false) : null,
      onTap: _enabled
          ? () {
              HapticFeedback.lightImpact();
              widget.onPressed?.call();
            }
          : null,
      child: AnimatedScale(
        scale: _pressed ? 0.97 : 1.0,
        duration: _pressed ? ErciyesMotion.press : ErciyesMotion.release,
        curve: _pressed ? ErciyesMotion.standard : ErciyesMotion.springOut,
        child: widget.expanded ? SizedBox(width: double.infinity, child: content) : content,
      ),
    );
  }
}

/// Üst çubuk ve kart başlıkları için yumuşak geçişli yuvarlak ikon butonu.
class ErciyesIconButton extends StatelessWidget {
  const ErciyesIconButton({
    super.key,
    required this.icon,
    required this.onTap,
    this.tooltip,
    this.backgroundColor = ErciyesColors.surfaceSoft,
    this.iconColor = ErciyesColors.navyDeep,
    this.size = 40,
    this.badgeDot = false,
  });

  final IconData icon;
  final VoidCallback onTap;
  final String? tooltip;
  final Color backgroundColor;
  final Color iconColor;
  final double size;
  final bool badgeDot;

  @override
  Widget build(BuildContext context) {
    final button = TactileScale(
      onTap: onTap,
      pressedScale: 0.90,
      borderRadius: BorderRadius.circular(size / 2),
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          color: backgroundColor,
          shape: BoxShape.circle,
          border: Border.all(color: ErciyesColors.border),
        ),
        child: Stack(
          alignment: Alignment.center,
          children: [
            Icon(icon, size: size * 0.52, color: iconColor),
            if (badgeDot)
              Positioned(
                top: size * 0.18,
                right: size * 0.18,
                child: Container(
                  width: 8,
                  height: 8,
                  decoration: const BoxDecoration(
                    color: ErciyesColors.eligibleFg,
                    shape: BoxShape.circle,
                  ),
                ),
              ),
          ],
        ),
      ),
    );

    if (tooltip == null) return button;
    return Tooltip(message: tooltip!, child: button);
  }
}

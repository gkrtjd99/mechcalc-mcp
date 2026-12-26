"""Servo torque-curve facade (port of ``servo-curve.js``)."""

from .formulas.servo_curve import interpolate_servo_torque_curve, normalize_servo_torque_curve

__all__ = ["interpolate_servo_torque_curve", "normalize_servo_torque_curve"]

"""One-finger pointer model for the built-in trackpad profile from build 26B123.

Run: python3 reference.py 1 0 8.333333
Inputs: relative finger motion in millimetres and elapsed time in milliseconds.
Outputs: horizontal and vertical cursor displacement in logical points.
The dump omits the quartic coefficient. This model assumes it is zero.
"""

import argparse
import math


def cursor_delta(dx_mm, dy_mm, dt_ms):
    if not all(map(math.isfinite, (dx_mm, dy_mm, dt_ms))) or dt_ms < 0:
        raise ValueError("Expected finite motion and a nonnegative sample interval")

    dx = dx_mm * 400 / 25.4
    dy = dy_mm * 400 / 25.4
    period_ms = 1000 / 120
    speed = math.floor(math.hypot(dx, dy)) * period_ms / max(period_ms, dt_ms)
    speed = max(speed, 1 / 65536)
    x = speed * 67 / 400

    # Active 16.16 fixed-point coefficients at acceleration index 0.6875.
    linear, quadratic, cubic = (n / 65536 for n in (62915, 54395, 7864))
    first_join = 465306 / 65536
    second_join = 18.0

    def polynomial(v):
        return linear * v + (quadratic * v)**2 + (cubic * v)**3

    if x <= first_join:
        y = polynomial(x)
    else:
        t = first_join
        slope = linear + 2 * quadratic**2 * t + 3 * cubic**3 * t**2
        if x <= second_join:
            y = polynomial(t) + slope * (x - t)
        else:
            at_join = polynomial(t) + slope * (second_join - t)
            y = math.sqrt(at_join**2 + 2 * at_join * slope * (x - second_join))

    gain = (96 / 67) * y / speed
    return dx * gain, dy * gain


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("dx_mm", "dy_mm", "dt_ms"):
        parser.add_argument(argument, type=float)
    args = parser.parse_args()
    print(*cursor_delta(args.dx_mm, args.dy_mm, args.dt_ms))

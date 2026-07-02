"""Synthesize plausible drag telemetry for the rotate-captcha (desktop Chrome).

Respects the invariants from the bundle: k(load) first; enter < pointerdown < mousemove* < pointerup;
the button travels the control ``eJ ~= acQWlw + yr*(h/360)``; centers ``oyNpg``/``FtM`` = angle + half;
touch is empty. All ``uOc`` share one ``performance.now()`` clock. Returns a dict for
:func:`servicepipe_solver.proto.nl.encode_nl`.
"""

from __future__ import annotations

import random


class TelemetrySynth:
    """Produces a telemetry payload dict for a given upright-correction angle."""

    def __init__(self, *, viewport: tuple[int, int] = (1920, 969)):
        self.viewport = viewport

    def build(self, angle: float, signer, *, seed: int | None = None) -> dict:
        rng = random.Random(seed if seed is not None else int(angle * 1000) ^ 0x5A17)
        vw, vh = self.viewport

        k = rng.uniform(8000.0, 18000.0)

        ctrl_w = rng.randint(760, 880)
        ctrl_h = rng.randint(40, 48)
        acQWlw = rng.randint(400, 640)
        fAx = rng.randint(430, 520)
        btn_w = btn_h = rng.randint(38, 44)

        frac = (angle % 360) / 360.0
        travel = ctrl_w - btn_w
        x_start = acQWlw + rng.randint(0, 3)
        x_end = acQWlw + int(round(travel * frac))
        y_line = fAx + ctrl_h // 2

        btn_x = x_end
        btn_y = fAx + (ctrl_h - btn_h) // 2

        t_enter = k + rng.uniform(120, 500)
        t_down = t_enter + rng.uniform(80, 300)
        n_moves = rng.randint(28, 55)
        move_dt = rng.uniform(14, 26)
        t_moves = [t_down + move_dt * (i + 1) + rng.uniform(-3, 3) for i in range(n_moves)]
        t_up = t_moves[-1] + rng.uniform(30, 90)

        def ease(i):
            u = (i + 1) / n_moves
            return u * u * (3 - 2 * u)

        moves = []
        for i in range(n_moves):
            x = x_start + (x_end - x_start) * ease(i) + rng.uniform(-1.5, 1.5)
            y = y_line + rng.uniform(-2.5, 2.5)
            moves.append({"eJ": int(round(x)), "UE": int(round(y)), "uOc": t_moves[i]})

        qdlj = moves[::3][:100]

        me_sie = [
            {"AwWtf": 1, "eJ": x_start, "UE": y_line, "uOc": t_down},
            {"AwWtf": 0, "eJ": btn_x + btn_w // 2, "UE": btn_y + btn_h // 2, "uOc": t_up},
        ]

        fbn = {"uOc": t_enter, "eJ": x_start - rng.randint(2, 10), "UE": y_line + rng.randint(-3, 3)}

        vrphc = signer.checksum([str(int(k))], "||") or b""

        return {
            "JjsHJQY": k,
            "Qw": {"rNQyGJW": n_moves + rng.randint(80, 200), "SIE": moves, "QDlj": qdlj},
            "Jxjfly": {"SIE": me_sie},
            "fBn": fbn,
            "YAFFsmV": 3,
            "Tj": {"rNQyGJW": 0, "SIE": []},
            "zIBEOnD": {
                "eJ": btn_x,
                "UE": btn_y,
                "oyNpg": btn_x + btn_w // 2,
                "FtM": btn_y + btn_h // 2,
                "acQWlw": acQWlw,
                "fAx": fAx,
                "yr": ctrl_w,
                "_euEul": ctrl_h,
                "QfJLvd": float(angle),
                "gM": vw,
                "cVQ_PR": vh,
            },
            "vRpHc": vrphc,
        }

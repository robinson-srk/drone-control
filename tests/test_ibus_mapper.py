# test_ibus_mapper.py
import math
import numpy as np
import pytest
import sys
import os

# Ajouter le répertoire racine au path Python
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.ibus_mapper import (
    AngularRates3D, RateProfileActual, ThrottleCurve, ThrustModel, IBusEndpoints,
    map_command_to_ibus, actual_rates_curve, stick_from_actual_rate
)

EP = IBusEndpoints()  # 1000-1500-2000
RP = RateProfileActual(center_sensitivity_dps=400.0, max_rate_dps=400.0, expo=0.0)
TC = ThrottleCurve(mid=0.50, expo=0.00)
MODEL = ThrustModel(per_motor_max_pull_gram=647.0)  # HQ T76×3 @ 16 V


@pytest.mark.unit
def test_zero_commands_center_sticks():
    cmd = map_command_to_ibus(0.0, AngularRates3D(0, 0, 0), RP, TC, MODEL, EP)
    assert cmd.roll_us == EP.center_us
    assert cmd.pitch_us == EP.center_us
    assert cmd.yaw_us == EP.center_us
    assert cmd.throttle_us == EP.min_us  # 0 N -> 0%


@pytest.mark.unit
def test_max_rate_maps_to_endpoints():
    # +400 deg/s -> +1.0 stick -> 2000us ; -400 deg/s -> 1000us
    target_rad = math.radians(400.0)
    cmd_pos = map_command_to_ibus(0.0, AngularRates3D(target_rad, 0, 0), RP, TC, MODEL, EP)
    cmd_neg = map_command_to_ibus(0.0, AngularRates3D(-target_rad, 0, 0), RP, TC, MODEL, EP)
    assert cmd_pos.roll_us == EP.max_us
    assert cmd_neg.roll_us == EP.min_us


@pytest.mark.unit
def test_throttle_hover_fraction_is_reasonable():
    # Approx hover ~ 9.81 N (drone 1 kg) -> ~0.386 de la plage -> ~1386us
    thrust_hover = 9.81
    cmd = map_command_to_ibus(thrust_hover, AngularRates3D(0, 0, 0), RP, TC, MODEL, EP)
    assert EP.min_us < cmd.throttle_us < EP.max_us
    assert abs(cmd.throttle_us - (EP.min_us + int(round((EP.max_us-EP.min_us) * (thrust_hover / MODEL.max_total_thrust_newton))))) <= 2


@pytest.mark.unit
def test_actual_rates_inversion_roundtrip():
    # Pour plusieurs vitesses, inversion rate→stick puis stick→rate doit coïncider
    for dps in [-400, -200, -50, 0, 50, 200, 400]:
        s = stick_from_actual_rate(dps, RP)
        dps_back = actual_rates_curve(s, RP)
        assert abs(dps_back - dps) < 1e-3


@pytest.mark.unit
def test_yaw_pitch_roll_independent():
    rates = AngularRates3D(math.radians(100), math.radians(-50), math.radians(0))
    cmd = map_command_to_ibus(0.0, rates, RP, TC, MODEL, EP)
    assert cmd.roll_us  > EP.center_us
    assert cmd.pitch_us < EP.center_us
    assert cmd.yaw_us   == EP.center_us


if __name__ == "__main__":
    # Exécution des tests
    test_zero_commands_center_sticks()
    test_max_rate_maps_to_endpoints()
    test_throttle_hover_fraction_is_reasonable()
    test_actual_rates_inversion_roundtrip()
    test_yaw_pitch_roll_independent()
    print("✅ Tous les tests ibus_mapper passent !")

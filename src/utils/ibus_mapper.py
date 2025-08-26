from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple
import math
import numpy as np
from numpy.typing import NDArray


# ----------------------------- Data types -----------------------------

@dataclass
class AngularRates3D:
    """Taux de rotation angulaire 3D en rad/s."""
    roll: float
    pitch: float
    yaw: float
    
    def to_array(self) -> np.ndarray:
        return np.array([self.roll, self.pitch, self.yaw])


@dataclass
class RateProfileActual:
    """
    Profil 'Actual' Betaflight (axes roll/pitch/yaw identiques ici).
    - center_sensitivity_dps : pente au centre [deg/s] pour 1.0 de manche.
    - max_rate_dps           : vitesse à manche au taquet [deg/s].
    - expo                   : 0..1 (0 = linéaire).
    """
    center_sensitivity_dps: float = 400.0
    max_rate_dps: float = 400.0
    expo: float = 0.0


@dataclass
class ThrottleCurve:
    """Courbe de gaz Betaflight : x∈[0,1] → y∈[0,1]."""
    mid: float = 0.50     # 0..1
    expo: float = 0.00    # 0..1


@dataclass
class IBusEndpoints:
    """Bornes iBus/PWM en microsecondes."""
    min_us: int = 1000
    center_us: int = 1500
    max_us: int = 2000


@dataclass
class ThrustModel:
    """
    Modèle très simplifié pour convertir thrust [N] → % throttle.
    Hypothèse linéaire : 0% → 0 N ; 100% → T_max.
    T_max dérivé de 4× (tirage par moteur à 16 V).
    """
    motor_count: int = 4
    per_motor_max_pull_gram: float = 647.0      # HQ T76×3 @16V (table)
    g0: float = 9.80665                          # m/s²

    @property
    def max_total_thrust_newton(self) -> float:
        return (self.per_motor_max_pull_gram * self.motor_count / 1000.0) * self.g0


@dataclass
class IBusCommand:
    """Commande iBus (µs) pour un quad en acro : throttle, roll, pitch, yaw."""
    throttle_us: int
    roll_us: int
    pitch_us: int
    yaw_us: int


# ----------------------------- Utils -----------------------------

def clamp(value: float, vmin: float, vmax: float) -> float:
    return max(vmin, min(vmax, value))


def rad_s_to_deg_s(rad_s: float) -> float:
    return math.degrees(rad_s)


# ---------- Betaflight 'Actual' rates (direct + inversion) ----------

def actual_rates_curve(stick: float, cfg: RateProfileActual) -> float:
    """
    Mapping 'Actual': stick∈[-1,1] -> rate [deg/s].
    Propriété: d(rate)/d(stick) à 0 = center_sensitivity ; rate(±1)=max_rate.
    """
    s = clamp(stick, -1.0, 1.0)

    # Expo sur l'entrée (BF): s_lin = (1-expo)*s + expo*s^3
    s_shaped = (1.0 - cfg.expo) * s + cfg.expo * (s ** 3)

    # Mélange linéaire (centre) + cubique (vers extrémités)
    rate = cfg.center_sensitivity_dps * s_shaped + (cfg.max_rate_dps - cfg.center_sensitivity_dps) * abs(s_shaped) * s_shaped
    return rate


def stick_from_actual_rate(target_rate_dps: float, cfg: RateProfileActual) -> float:
    """
    Inversion monotone par bissection: rate_dps -> stick ∈ [-1,1].
    (Expo=0 et center=max ⇒ solution analytique rate/max.)
    """
    # Cas le plus courant (ta config actuelle)
    if cfg.expo == 0.0 and abs(cfg.max_rate_dps - cfg.center_sensitivity_dps) < 1e-6:
        return clamp(target_rate_dps / cfg.max_rate_dps, -1.0, 1.0)

    # Sinon, bissection
    sign = 1.0 if target_rate_dps >= 0 else -1.0
    lo, hi = (-1.0, 1.0) if sign > 0 else (-1.0, 1.0)  # plage symétrique
    
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        rate_mid = actual_rates_curve(mid, cfg)
        if (rate_mid - target_rate_dps) * sign >= 0:
            hi = mid
        else:
            lo = mid
    
    return clamp(0.5 * (lo + hi), -1.0, 1.0)


# ----------------------------- Throttle -----------------------------

def throttle_curve_bf(x: float, curve: ThrottleCurve) -> float:
    """
    Courbe BF officielle (x ∈ [0,1]).
    Expo=0 -> identité; mid=0.5 par défaut (linéaire).
    """
    x = clamp(x, 0.0, 1.0)
    m, e = curve.mid, curve.expo
    
    if e == 0.0:
        return x

    if x < m:
        arg = x / m if m > 1e-6 else 0.0
        return m * ((1.0 - e) * arg + e * arg ** 3)
    else:
        denom = (1.0 - m) if (1.0 - m) > 1e-6 else 1.0
        arg = (x - m) / denom
        return m + (1.0 - m) * ((1.0 - e) * arg + e * arg ** 3)


def throttle_fraction_from_thrust(thrust_newton: float, model: ThrustModel) -> float:
    """Renvoie un pourcentage [0..1] à partir d'une thrust [N] (modèle linéaire)."""
    t = thrust_newton / max(1e-6, model.max_total_thrust_newton)
    return clamp(t, 0.0, 1.0)


# ----------------------------- iBus mapping -----------------------------

def stick_to_ibus_us(stick: float, ep: IBusEndpoints) -> int:
    """stick∈[-1,1] -> µs."""
    stick = clamp(stick, -1.0, 1.0)
    span = ep.max_us - ep.min_us
    return int(round(ep.center_us + 0.5 * span * stick))


def throttle_to_ibus_us(frac01: float, ep: IBusEndpoints) -> int:
    """throttle 0..1 -> µs."""
    frac01 = clamp(frac01, 0.0, 1.0)
    return int(round(ep.min_us + (ep.max_us - ep.min_us) * frac01))


# ----------------------------- Public API -----------------------------

def map_command_to_ibus(
    thrust_newton: float,
    angular_rates_rad_s: AngularRates3D,
    rate_profile: RateProfileActual = RateProfileActual(),
    throttle_curve: ThrottleCurve = ThrottleCurve(),
    thrust_model: ThrustModel = ThrustModel(),
    endpoints: IBusEndpoints = IBusEndpoints(),
) -> IBusCommand:
    """
    Convertit (thrust [N], rates [rad/s]) -> iBus (µs) : throttle, roll, pitch, yaw.
    - Axes : profil 'Actual' (inversion robuste).
    - Gaz  : modèle linéaire + courbe BF (mid/expo).
    """
    # ---- Throttle ----
    frac = throttle_fraction_from_thrust(thrust_newton, thrust_model)           # 0..1
    frac_shaped = throttle_curve_bf(frac, throttle_curve)                       # 0..1
    throttle_us = throttle_to_ibus_us(frac_shaped, endpoints)

    # ---- Rates (rad/s -> deg/s -> stick -> µs) ----
    target_dps = np.degrees(angular_rates_rad_s.to_array())
    roll_stick  = stick_from_actual_rate(target_dps[0], rate_profile)
    pitch_stick = stick_from_actual_rate(target_dps[1], rate_profile)
    yaw_stick   = stick_from_actual_rate(target_dps[2], rate_profile)

    roll_us  = stick_to_ibus_us(roll_stick, endpoints)
    pitch_us = stick_to_ibus_us(pitch_stick, endpoints)
    yaw_us   = stick_to_ibus_us(yaw_stick, endpoints)

    return IBusCommand(
        throttle_us=throttle_us,
        roll_us=roll_us,
        pitch_us=pitch_us,
        yaw_us=yaw_us,
    )

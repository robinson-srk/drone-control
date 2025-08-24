#!/usr/bin/env python3
"""
Filtres adaptatifs pour la réduction de bruit et la compensation de latence
"""

from dataclasses import dataclass, field
from typing import Optional, List, Tuple
import numpy as np
from numpy.typing import NDArray


@dataclass
class FilterParameters:
    """Paramètres de configuration des filtres"""
    # Paramètres du filtre passe-bas adaptatif
    initial_noise_estimate: float = 0.1
    adaptive_gain: float = 0.1
    min_filter_gain: float = 0.1
    max_filter_gain: float = 0.9
    
    # Paramètres du filtre de Kalman simple
    process_noise: float = 0.01
    measurement_noise: float = 0.1
    initial_uncertainty: float = 1.0
    
    # Paramètres de stabilité
    max_history_size: int = 100
    stability_threshold: float = 0.001


@dataclass
class FilterState:
    """État interne du filtre"""
    filtered_value: float = 0.0
    noise_estimate: float = 0.0
    uncertainty: float = 1.0
    history: List[float] = field(default_factory=list)
    timestamp: float = 0.0


class AdaptiveLowPassFilter:
    """
    Filtre passe-bas adaptatif qui s'ajuste automatiquement au niveau de bruit
    """
    
    def __init__(self, params: FilterParameters):
        """
        Initialise le filtre passe-bas adaptatif
        
        Args:
            params: Paramètres de configuration du filtre
        """
        self.params = params
        self.state = FilterState(
            noise_estimate=params.initial_noise_estimate,
            uncertainty=params.initial_uncertainty
        )
    
    def filter_measurement(self, measurement: float, dt: float) -> float:
        """
        Filtre une mesure avec adaptation automatique du gain
        
        Args:
            measurement: Mesure brute à filtrer
            dt: Pas de temps depuis la dernière mesure
            
        Returns:
            float: Valeur filtrée
        """
        # Calculer l'innovation (différence entre mesure et prédiction)
        innovation = measurement - self.state.filtered_value
        
        # Mettre à jour l'estimation du bruit
        self.state.noise_estimate += self.params.adaptive_gain * abs(innovation)
        
        # Calculer le gain du filtre adaptatif
        # Plus le bruit est élevé, plus le filtre est lourd
        filter_gain = 1.0 / (1.0 + self.state.noise_estimate)
        filter_gain = np.clip(filter_gain, 
                             self.params.min_filter_gain, 
                             self.params.max_filter_gain)
        
        # Appliquer le filtre passe-bas
        self.state.filtered_value = (
            filter_gain * self.state.filtered_value + 
            (1 - filter_gain) * measurement
        )
        
        # Mettre à jour l'historique
        self._update_history(measurement)
        
        return self.state.filtered_value
    
    def _update_history(self, measurement: float) -> None:
        """Met à jour l'historique des mesures"""
        self.state.history.append(measurement)
        if len(self.state.history) > self.params.max_history_size:
            self.state.history.pop(0)
    
    def get_noise_level(self) -> float:
        """Retourne le niveau de bruit estimé actuel"""
        return self.state.noise_estimate
    
    def get_filter_gain(self) -> float:
        """Retourne le gain actuel du filtre"""
        filter_gain = 1.0 / (1.0 + self.state.noise_estimate)
        return np.clip(filter_gain, 
                      self.params.min_filter_gain, 
                      self.params.max_filter_gain)
    
    def reset(self) -> None:
        """Remet à zéro l'état du filtre"""
        self.state = FilterState(
            noise_estimate=self.params.initial_noise_estimate,
            uncertainty=self.params.initial_uncertainty
        )


class SimpleKalmanFilter:
    """
    Filtre de Kalman simple pour l'estimation d'état
    """
    
    def __init__(self, params: FilterParameters):
        """
        Initialise le filtre de Kalman
        
        Args:
            params: Paramètres de configuration du filtre
        """
        self.params = params
        self.state = FilterState(
            uncertainty=params.initial_uncertainty
        )
    
    def filter_measurement(self, measurement: float, dt: float) -> float:
        """
        Filtre une mesure avec le filtre de Kalman
        
        Args:
            measurement: Mesure brute à filtrer
            dt: Pas de temps depuis la dernière mesure
            
        Returns:
            float: Valeur filtrée
        """
        # Prédiction (modèle simple : valeur constante)
        predicted_value = self.state.filtered_value
        predicted_uncertainty = self.state.uncertainty + self.params.process_noise * dt
        
        # Mise à jour (fusion prédiction + mesure)
        kalman_gain = predicted_uncertainty / (predicted_uncertainty + self.params.measurement_noise)
        
        self.state.filtered_value = predicted_value + kalman_gain * (measurement - predicted_value)
        self.state.uncertainty = (1 - kalman_gain) * predicted_uncertainty
        
        # Mettre à jour l'historique
        self._update_history(measurement)
        
        return self.state.filtered_value
    
    def _update_history(self, measurement: float) -> None:
        """Met à jour l'historique des mesures"""
        self.state.history.append(measurement)
        if len(self.state.history) > self.params.max_history_size:
            self.state.history.pop(0)
    
    def get_uncertainty(self) -> float:
        """Retourne l'incertitude actuelle de l'estimation"""
        return self.state.uncertainty
    
    def reset(self) -> None:
        """Remet à zéro l'état du filtre"""
        self.state = FilterState(
            uncertainty=self.params.initial_uncertainty
        )


class MultiDimensionalFilter:
    """
    Filtre multi-dimensionnel qui applique le même filtre à plusieurs dimensions
    """
    
    def __init__(self, filter_class, params: FilterParameters, dimensions: int):
        """
        Initialise le filtre multi-dimensionnel
        
        Args:
            filter_class: Classe de filtre à utiliser (AdaptiveLowPassFilter ou SimpleKalmanFilter)
            params: Paramètres de configuration
            dimensions: Nombre de dimensions à filtrer
        """
        self.filters = [filter_class(params) for _ in range(dimensions)]
        self.dimensions = dimensions
    
    def filter_measurement(self, measurement: NDArray[np.float64], dt: float) -> NDArray[np.float64]:
        """
        Filtre un vecteur de mesures
        
        Args:
            measurement: Vecteur de mesures [dim1, dim2, ...]
            dt: Pas de temps
            
        Returns:
            NDArray[np.float64]: Vecteur filtré
        """
        if len(measurement) != self.dimensions:
            raise ValueError(f"Mesure de dimension {len(measurement)} != {self.dimensions}")
        
        filtered_values = np.zeros(self.dimensions)
        for i, filter_instance in enumerate(self.filters):
            filtered_values[i] = filter_instance.filter_measurement(measurement[i], dt)
        
        return filtered_values
    
    def get_noise_levels(self) -> NDArray[np.float64]:
        """Retourne les niveaux de bruit estimés pour chaque dimension"""
        if isinstance(self.filters[0], AdaptiveLowPassFilter):
            return np.array([f.get_noise_level() for f in self.filters])
        else:
            return np.array([f.get_uncertainty() for f in self.filters])
    
    def reset(self) -> None:
        """Remet à zéro tous les filtres"""
        for filter_instance in self.filters:
            filter_instance.reset()

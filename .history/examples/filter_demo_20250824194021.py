#!/usr/bin/env python3
"""
Démonstration des filtres adaptatifs pour la réduction de bruit
"""

import numpy as np
import matplotlib.pyplot as plt
from src.utils.filters import (
    FilterParameters, 
    AdaptiveLowPassFilter, 
    SimpleKalmanFilter, 
    MultiDimensionalFilter
)


def demo_single_filter():
    """Démonstration d'un filtre simple"""
    print("🔍 DÉMONSTRATION FILTRE SIMPLE")
    print("=" * 40)
    
    # Paramètres du filtre
    params = FilterParameters(
        initial_noise_estimate=0.1,
        adaptive_gain=0.1,
        min_filter_gain=0.1,
        max_filter_gain=0.9
    )
    
    # Créer le filtre
    filter_instance = AdaptiveLowPassFilter(params)
    
    # Signal de test : valeur constante avec bruit
    true_value = 5.0
    noise_std = 0.5
    np.random.seed(42)  # Pour la reproductibilité
    
    # Générer des mesures bruitées
    time_steps = np.arange(0, 10, 0.01)  # 10 secondes, pas de 10ms
    measurements = true_value + np.random.normal(0, noise_std, len(time_steps))
    
    # Filtrer les mesures
    filtered_values = []
    noise_estimates = []
    filter_gains = []
    
    for i, measurement in enumerate(measurements):
        dt = 0.01
        filtered = filter_instance.filter_measurement(measurement, dt)
        
        filtered_values.append(filtered)
        noise_estimates.append(filter_instance.get_noise_level())
        filter_gains.append(filter_instance.get_filter_gain())
    
    # Analyse des résultats
    final_error = abs(filtered_values[-1] - true_value)
    noise_reduction = np.std(measurements) / np.std(filtered_values)
    
    print(f"   Valeur réelle: {true_value}")
    print(f"   Erreur finale: {final_error:.4f}")
    print(f"   Réduction du bruit: {noise_reduction:.2f}x")
    print(f"   Bruit estimé final: {noise_estimates[-1]:.4f}")
    print(f"   Gain du filtre final: {filter_gains[-1]:.4f}")
    
    # Visualisation
    plt.figure(figsize=(12, 8))
    
    # Signal original et filtré
    plt.subplot(2, 2, 1)
    plt.plot(time_steps, measurements, 'b.', alpha=0.5, label='Mesures bruitées', markersize=2)
    plt.plot(time_steps, filtered_values, 'r-', linewidth=2, label='Signal filtré')
    plt.axhline(y=true_value, color='g', linestyle='--', label='Valeur réelle')
    plt.xlabel('Temps [s]')
    plt.ylabel('Valeur')
    plt.title('Filtrage du signal')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Estimation du bruit
    plt.subplot(2, 2, 2)
    plt.plot(time_steps, noise_estimates, 'g-', linewidth=2)
    plt.axhline(y=noise_std, color='r', linestyle='--', label=f'Bruit réel: {noise_std}')
    plt.xlabel('Temps [s]')
    plt.ylabel('Bruit estimé')
    plt.title('Estimation adaptative du bruit')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Gain du filtre
    plt.subplot(2, 2, 3)
    plt.plot(time_steps, filter_gains, 'm-', linewidth=2)
    plt.xlabel('Temps [s]')
    plt.ylabel('Gain du filtre')
    plt.title('Gain adaptatif du filtre')
    plt.grid(True, alpha=0.3)
    
    # Histogramme des erreurs
    plt.subplot(2, 2, 4)
    errors_original = np.array(measurements) - true_value
    errors_filtered = np.array(filtered_values) - true_value
    
    plt.hist(errors_original, bins=30, alpha=0.7, label='Avant filtrage', color='blue')
    plt.hist(errors_filtered, bins=30, alpha=0.7, label='Après filtrage', color='red')
    plt.xlabel('Erreur')
    plt.ylabel('Fréquence')
    plt.title('Distribution des erreurs')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()


def demo_filter_comparison():
    """Comparaison des deux types de filtres"""
    print("\n🔍 COMPARAISON DES FILTRES")
    print("=" * 40)
    
    # Paramètres identiques
    params = FilterParameters(
        initial_noise_estimate=0.1,
        adaptive_gain=0.1,
        measurement_noise=0.1
    )
    
    # Créer les deux filtres
    adaptive_filter = AdaptiveLowPassFilter(params)
    kalman_filter = SimpleKalmanFilter(params)
    
    # Signal de test : valeur constante avec bruit
    true_value = 3.0
    noise_std = 0.3
    np.random.seed(42)
    
    time_steps = np.arange(0, 5, 0.01)  # 5 secondes
    measurements = true_value + np.random.normal(0, noise_std, len(time_steps))
    
    # Filtrer avec les deux méthodes
    adaptive_results = []
    kalman_results = []
    
    for measurement in measurements:
        dt = 0.01
        adaptive_results.append(adaptive_filter.filter_measurement(measurement, dt))
        kalman_results.append(kalman_filter.filter_measurement(measurement, dt))
    
    # Calculer les erreurs RMS
    adaptive_error = np.sqrt(np.mean((np.array(adaptive_results) - true_value)**2))
    kalman_error = np.sqrt(np.mean((np.array(kalman_results) - true_value)**2))
    
    print(f"   Valeur réelle: {true_value}")
    print(f"   Erreur RMS - Filtre adaptatif: {adaptive_error:.4f}")
    print(f"   Erreur RMS - Filtre Kalman: {kalman_error:.4f}")
    print(f"   Amélioration adaptatif: {noise_std/adaptive_error:.2f}x")
    print(f"   Amélioration Kalman: {noise_std/kalman_error:.2f}x")
    
    # Visualisation
    plt.figure(figsize=(12, 6))
    
    plt.subplot(1, 2, 1)
    plt.plot(time_steps, measurements, 'b.', alpha=0.5, label='Mesures bruitées', markersize=2)
    plt.plot(time_steps, adaptive_results, 'r-', linewidth=2, label='Filtre adaptatif')
    plt.plot(time_steps, kalman_results, 'g-', linewidth=2, label='Filtre Kalman')
    plt.axhline(y=true_value, color='k', linestyle='--', label='Valeur réelle')
    plt.xlabel('Temps [s]')
    plt.ylabel('Valeur')
    plt.title('Comparaison des filtres')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.subplot(1, 2, 2)
    # Erreurs en fonction du temps
    adaptive_errors = np.array(adaptive_results) - true_value
    kalman_errors = np.array(kalman_results) - true_value
    
    plt.plot(time_steps, adaptive_errors, 'r-', linewidth=2, label='Filtre adaptatif')
    plt.plot(time_steps, kalman_errors, 'g-', linewidth=2, label='Filtre Kalman')
    plt.xlabel('Temps [s]')
    plt.ylabel('Erreur')
    plt.title('Évolution des erreurs')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()


def demo_multi_dimensional():
    """Démonstration du filtre multi-dimensionnel"""
    print("\n🔍 FILTRE MULTI-DIMENSIONNEL")
    print("=" * 40)
    
    # Paramètres
    params = FilterParameters(
        initial_noise_estimate=0.1,
        adaptive_gain=0.1
    )
    
    # Créer le filtre 3D
    multi_filter = MultiDimensionalFilter(AdaptiveLowPassFilter, params, 3)
    
    # Signal 3D : position dans l'espace avec bruit
    true_position = np.array([1.0, 2.0, 3.0])
    noise_std = 0.2
    np.random.seed(42)
    
    time_steps = np.arange(0, 3, 0.01)  # 3 secondes
    measurements_3d = []
    
    for _ in time_steps:
        # Ajouter du bruit à chaque dimension
        noisy_position = true_position + np.random.normal(0, noise_std, 3)
        measurements_3d.append(noisy_position)
    
    # Filtrer
    filtered_positions = []
    for measurement in measurements_3d:
        filtered = multi_filter.filter_measurement(measurement, 0.01)
        filtered_positions.append(filtered)
    
    # Analyse
    final_error = np.linalg.norm(filtered_positions[-1] - true_position)
    noise_levels = multi_filter.get_noise_levels()
    
    print(f"   Position réelle: {true_position}")
    print(f"   Position finale filtrée: {filtered_positions[-1]}")
    print(f"   Erreur finale: {final_error:.4f}")
    print(f"   Niveaux de bruit estimés: {noise_levels}")
    
    # Visualisation 3D
    fig = plt.figure(figsize=(15, 5))
    
    # Trajectoire 3D
    ax1 = fig.add_subplot(1, 3, 1, projection='3d')
    measurements_array = np.array(measurements_3d)
    filtered_array = np.array(filtered_positions)
    
    ax1.scatter(measurements_array[:, 0], measurements_array[:, 1], measurements_array[:, 2], 
                c='b', alpha=0.3, s=1, label='Mesures bruitées')
    ax1.plot(filtered_array[:, 0], filtered_array[:, 1], filtered_array[:, 2], 
             'r-', linewidth=2, label='Trajectoire filtrée')
    ax1.scatter([true_position[0]], [true_position[1]], [true_position[2]], 
                c='g', s=100, marker='*', label='Position réelle')
    ax1.set_xlabel('X')
    ax1.set_ylabel('Y')
    ax1.set_zlabel('Z')
    ax1.set_title('Trajectoire 3D')
    ax1.legend()
    
    # Erreurs par dimension
    ax2 = fig.add_subplot(1, 3, 2)
    errors_x = filtered_array[:, 0] - true_position[0]
    errors_y = filtered_array[:, 1] - true_position[1]
    errors_z = filtered_array[:, 2] - true_position[2]
    
    ax2.plot(time_steps, errors_x, 'r-', label='Erreur X')
    ax2.plot(time_steps, errors_y, 'g-', label='Erreur Y')
    ax2.plot(time_steps, errors_z, 'b-', label='Erreur Z')
    ax2.set_xlabel('Temps [s]')
    ax2.set_ylabel('Erreur')
    ax2.set_title('Erreurs par dimension')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Niveaux de bruit estimés
    ax3 = fig.add_subplot(1, 3, 3)
    ax3.bar(['X', 'Y', 'Z'], noise_levels, color=['red', 'green', 'blue'])
    ax3.set_ylabel('Niveau de bruit estimé')
    ax3.set_title('Estimation du bruit par dimension')
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()


def main():
    """Fonction principale"""
    print("🚀 DÉMONSTRATION DES FILTRES ADAPTATIFS")
    print("=" * 60)
    
    try:
        # Démos
        demo_single_filter()
        demo_filter_comparison()
        demo_multi_dimensional()
        
        print("\n🎉 Toutes les démonstrations terminées avec succès !")
        
    except Exception as e:
        print(f"❌ Erreur lors de la démonstration: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

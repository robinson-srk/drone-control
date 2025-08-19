#!/usr/bin/env python3
"""
Script pour générer et afficher une image aléatoire en utilisant matplotlib.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches

def generate_random_image():
    """Génère une image aléatoire avec des formes géométriques colorées."""
    
    # Créer une figure et un axe
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Définir la taille de l'image
    width, height = 800, 600
    
    # Créer un fond avec des couleurs aléatoires
    background = np.random.rand(height, width, 3)
    ax.imshow(background, extent=[0, width, 0, height])
    
    # Ajouter des formes géométriques aléatoires
    num_shapes = np.random.randint(5, 15)
    
    for _ in range(num_shapes):
        # Choisir aléatoirement le type de forme
        shape_type = np.random.choice(['circle', 'rectangle', 'ellipse'])
        
        # Position et taille aléatoires
        x = np.random.uniform(0, width)
        y = np.random.uniform(0, height)
        size = np.random.uniform(20, 100)
        
        # Couleur aléatoire
        color = np.random.rand(3)
        
        if shape_type == 'circle':
            circle = patches.Circle((x, y), size/2, facecolor=color, alpha=0.7)
            ax.add_patch(circle)
        elif shape_type == 'rectangle':
            rect = patches.Rectangle((x-size/2, y-size/2), size, size, 
                                   facecolor=color, alpha=0.7)
            ax.add_patch(rect)
        elif shape_type == 'ellipse':
            ellipse = patches.Ellipse((x, y), size, size/2, 
                                    facecolor=color, alpha=0.7)
            ax.add_patch(ellipse)
    
    # Configuration de l'axe
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.set_title('Image Aléatoire Générée avec Matplotlib', fontsize=16, fontweight='bold')
    ax.set_xlabel('Largeur (pixels)')
    ax.set_ylabel('Hauteur (pixels)')
    
    # Supprimer les graduations
    ax.set_xticks([])
    ax.set_yticks([])
    
    return fig

def main():
    """Fonction principale."""
    print("Génération d'une image aléatoire...")
    
    # Générer l'image
    fig = generate_random_image()
    
    # Afficher l'image
    plt.tight_layout()
    plt.show()
    
    print("Image affichée avec succès !")

if __name__ == "__main__":
    main()

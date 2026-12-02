"""Estructura de datos de una malla triangular cargada desde un .obj."""
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Material:
    """Propiedades del material leidas de un archivo .mtl."""
    nombre: str = "default"
    ka: np.ndarray = field(default_factory=lambda: np.array([1.0, 1.0, 1.0]))
    kd: np.ndarray = field(default_factory=lambda: np.array([0.8, 0.8, 0.8]))
    ks: np.ndarray = field(default_factory=lambda: np.array([0.5, 0.5, 0.5]))
    brillo: float = 32.0  # exponente especular (Ns)


@dataclass
class Malla:
    """Malla triangulada.

    vertices        (N, 3) posiciones en espacio del objeto
    normales        (M, 3) normales de vertice (unitarias)
    caras           (T, 3) indices de vertice por triangulo (0-based)
    caras_normales  (T, 3) indices de normal por triangulo (0-based)
    material        Material asociado
    """
    vertices: np.ndarray
    normales: np.ndarray
    caras: np.ndarray
    caras_normales: np.ndarray
    material: Material = field(default_factory=Material)
    nombre: str = ""

    @property
    def num_vertices(self) -> int:
        return self.vertices.shape[0]

    @property
    def num_triangulos(self) -> int:
        return self.caras.shape[0]

    def aristas_unicas(self) -> np.ndarray:
        """Aristas (E, 2) sin repetir, para dibujar el wireframe."""
        a = self.caras[:, [0, 1]]
        b = self.caras[:, [1, 2]]
        c = self.caras[:, [2, 0]]
        aristas = np.concatenate([a, b, c], axis=0)
        aristas = np.sort(aristas, axis=1)
        return np.unique(aristas, axis=0)

    def centro(self) -> np.ndarray:
        """Centro de la caja envolvente."""
        return (self.vertices.min(axis=0) + self.vertices.max(axis=0)) / 2.0

    def tamano(self) -> np.ndarray:
        """Dimensiones de la caja envolvente."""
        return self.vertices.max(axis=0) - self.vertices.min(axis=0)

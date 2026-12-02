"""Etapa 3: espacio de la camara -> espacio de recorte (matriz de proyeccion).

Se usa proyeccion en perspectiva estilo OpenGL: el volumen de vision se mapea a
x,y,z en [-w, w]. La division por w ocurre en la etapa de recorte.
"""
import numpy as np


def matriz_proyeccion(fov_grados: float, aspecto: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / np.tan(np.radians(fov_grados) / 2.0)
    m = np.zeros((4, 4))
    m[0, 0] = f / aspecto
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def matriz_ortografica(izq: float, der: float, abajo: float, arriba: float,
                       near: float, far: float) -> np.ndarray:
    """Alternativa ortografica (no se usa por defecto, pero completa la etapa)."""
    m = np.eye(4)
    m[0, 0] = 2.0 / (der - izq)
    m[1, 1] = 2.0 / (arriba - abajo)
    m[2, 2] = -2.0 / (far - near)
    m[0, 3] = -(der + izq) / (der - izq)
    m[1, 3] = -(arriba + abajo) / (arriba - abajo)
    m[2, 3] = -(far + near) / (far - near)
    return m

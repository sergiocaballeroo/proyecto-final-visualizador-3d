"""Iluminacion plana (flat shading) con modelo de Lambert.

Se calcula UN color por triangulo usando la normal de la cara y su centro.
Todos los pixeles del triangulo reciben ese mismo color, por eso se ven las
facetas del modelo.
"""
import numpy as np

from ..malla import Material
from .luz import Luz, iluminar, normalizar


def normales_de_cara(pos_cam: np.ndarray) -> np.ndarray:
    """pos_cam (T,3,3) posiciones de los 3 vertices en espacio de camara -> (T,3)."""
    p0, p1, p2 = pos_cam[:, 0], pos_cam[:, 1], pos_cam[:, 2]
    return normalizar(np.cross(p1 - p0, p2 - p0))


def color_por_cara(pos_cam: np.ndarray, luz: Luz, material: Material,
                   color_base: np.ndarray) -> np.ndarray:
    """Devuelve (T,3): color plano de cada triangulo (ambiente + difuso)."""
    normales = normales_de_cara(pos_cam)
    centros = pos_cam.mean(axis=1)
    return iluminar(normales, centros, luz, material, color_base, especular=None)


def sombreador_plano(colores_cara: np.ndarray):
    """Crea el sombreador para el rasterizador: ignora los atributos interpolados
    y devuelve el color de la cara a la que pertenece cada fragmento."""
    def sombreador(_atributos: np.ndarray, id_tri: np.ndarray) -> np.ndarray:
        return colores_cara[id_tri]
    return sombreador

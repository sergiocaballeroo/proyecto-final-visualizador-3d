"""Sombreado de Gouraud.

La iluminacion (modelo de Phong completo: ambiente + difuso + especular) se
evalua UNA vez por vertice usando la normal del vertice. El rasterizador
interpola linealmente los colores resultantes dentro de cada triangulo, por lo
que el color varia suavemente pero los brillos especulares pequenos pueden
perderse si caen entre vertices.
"""
import numpy as np

from ..malla import Material
from .luz import Luz, iluminar


def color_por_vertice(normales_cam: np.ndarray, pos_cam: np.ndarray, luz: Luz,
                      material: Material, color_base: np.ndarray) -> np.ndarray:
    """normales_cam, pos_cam: (T,3,3) por vertice de cada triangulo -> colores (T,3,3)."""
    forma = normales_cam.shape
    colores = iluminar(normales_cam.reshape(-1, 3), pos_cam.reshape(-1, 3),
                       luz, material, color_base, especular="phong")
    return colores.reshape(forma)


def sombreador_gouraud(atributos: np.ndarray, _id_tri: np.ndarray) -> np.ndarray:
    """Los atributos interpolados YA son el color (F,3)."""
    return atributos[:, :3]

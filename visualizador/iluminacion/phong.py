"""Sombreado de Phong (por pixel).

En lugar de interpolar colores, el rasterizador interpola la NORMAL y la
POSICION de cada vertice; para cada fragmento se renormaliza la normal y se
evalua el modelo de iluminacion completo. El termino especular usa el vector
de reflexion R = 2(N.L)N - L comparado con la direccion al observador V.
"""
import numpy as np

from ..malla import Material
from .luz import Luz, iluminar, normalizar


def atributos_por_vertice(normales_cam: np.ndarray, pos_cam: np.ndarray) -> np.ndarray:
    """(T,3,3) normales + (T,3,3) posiciones -> (T,3,6) atributos a interpolar."""
    return np.concatenate([normales_cam, pos_cam], axis=2)


def crear_sombreador(luz: Luz, material: Material, color_base: np.ndarray):
    def sombreador(atributos: np.ndarray, _id_tri: np.ndarray) -> np.ndarray:
        normales = normalizar(atributos[:, 0:3])
        posiciones = atributos[:, 3:6]
        return iluminar(normales, posiciones, luz, material, color_base, especular="phong")
    return sombreador

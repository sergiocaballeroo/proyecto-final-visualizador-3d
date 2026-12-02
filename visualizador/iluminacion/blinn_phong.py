"""Sombreado de Blinn-Phong (por pixel).

Identico a Phong en la interpolacion (normal y posicion por fragmento), pero el
termino especular usa el vector medio H = (L+V)/|L+V| y compara N.H en lugar de
R.V. Es mas barato (no hay que calcular la reflexion) y produce un brillo algo
mas amplio y suave con el mismo exponente.
"""
import numpy as np

from ..malla import Material
from .luz import Luz, iluminar, normalizar
from .phong import atributos_por_vertice  # noqa: F401  (mismos atributos que Phong)


def crear_sombreador(luz: Luz, material: Material, color_base: np.ndarray):
    def sombreador(atributos: np.ndarray, _id_tri: np.ndarray) -> np.ndarray:
        normales = normalizar(atributos[:, 0:3])
        posiciones = atributos[:, 3:6]
        return iluminar(normales, posiciones, luz, material, color_base, especular="blinn")
    return sombreador

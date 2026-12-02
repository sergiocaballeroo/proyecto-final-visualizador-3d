"""Etapa 1: espacio del objeto -> espacio del mundo (matriz de modelo).

Todas las matrices son 4x4 homogeneas (numpy), aplicadas como M @ p con p columna.
"""
import numpy as np


def matriz_traslacion(tx: float, ty: float, tz: float) -> np.ndarray:
    m = np.eye(4)
    m[0, 3] = tx
    m[1, 3] = ty
    m[2, 3] = tz
    return m


def matriz_escala(sx: float, sy: float, sz: float) -> np.ndarray:
    return np.diag([sx, sy, sz, 1.0])


def matriz_rotacion_x(angulo: float) -> np.ndarray:
    c, s = np.cos(angulo), np.sin(angulo)
    return np.array([[1, 0, 0, 0],
                     [0, c, -s, 0],
                     [0, s, c, 0],
                     [0, 0, 0, 1]], dtype=float)


def matriz_rotacion_y(angulo: float) -> np.ndarray:
    c, s = np.cos(angulo), np.sin(angulo)
    return np.array([[c, 0, s, 0],
                     [0, 1, 0, 0],
                     [-s, 0, c, 0],
                     [0, 0, 0, 1]], dtype=float)


def matriz_rotacion_z(angulo: float) -> np.ndarray:
    c, s = np.cos(angulo), np.sin(angulo)
    return np.array([[c, -s, 0, 0],
                     [s, c, 0, 0],
                     [0, 0, 1, 0],
                     [0, 0, 0, 1]], dtype=float)


def matriz_modelo(escala=(1.0, 1.0, 1.0),
                  rotacion=(0.0, 0.0, 0.0),
                  traslacion=(0.0, 0.0, 0.0),
                  centro=(0.0, 0.0, 0.0)) -> np.ndarray:
    """M = T * Rz * Ry * Rx * S * T(-centro).

    `centro` es el punto del objeto que se lleva al origen antes de escalar y rotar,
    de modo que el modelo gire sobre su propio centro.
    """
    rx, ry, rz = rotacion
    return (matriz_traslacion(*traslacion)
            @ matriz_rotacion_z(rz)
            @ matriz_rotacion_y(ry)
            @ matriz_rotacion_x(rx)
            @ matriz_escala(*escala)
            @ matriz_traslacion(-centro[0], -centro[1], -centro[2]))


def a_homogeneo(puntos: np.ndarray) -> np.ndarray:
    """(N,3) -> (N,4) con w = 1."""
    return np.concatenate([puntos, np.ones((puntos.shape[0], 1))], axis=1)


def transformar_puntos(m: np.ndarray, puntos: np.ndarray) -> np.ndarray:
    """Aplica una matriz 4x4 a puntos (N,3) o (N,4). Devuelve (N,4)."""
    if puntos.shape[1] == 3:
        puntos = a_homogeneo(puntos)
    return puntos @ m.T


def transformar_normales(m: np.ndarray, normales: np.ndarray) -> np.ndarray:
    """Transforma normales con la inversa transpuesta de la parte 3x3 y renormaliza."""
    n_mat = np.linalg.inv(m[:3, :3]).T
    n = normales @ n_mat.T
    longitud = np.linalg.norm(n, axis=1, keepdims=True)
    return n / np.where(longitud == 0, 1.0, longitud)

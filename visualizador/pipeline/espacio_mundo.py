"""Etapa 2: espacio del mundo -> espacio de la camara (matriz de vista, lookAt).

La camara queda en el origen mirando hacia -Z, con +Y arriba y +X a la derecha.
"""
import numpy as np


def _normalizar(v: np.ndarray) -> np.ndarray:
    longitud = np.linalg.norm(v)
    return v / longitud if longitud > 0 else v


def matriz_vista(ojo, objetivo, arriba=(0.0, 1.0, 0.0)) -> np.ndarray:
    """Construye la matriz de vista V tal que V @ p_mundo = p_camara."""
    ojo = np.asarray(ojo, dtype=float)
    objetivo = np.asarray(objetivo, dtype=float)
    arriba = np.asarray(arriba, dtype=float)

    f = _normalizar(objetivo - ojo)        # hacia adelante (-Z de la camara)
    r = _normalizar(np.cross(f, arriba))   # derecha (+X de la camara)
    u = np.cross(r, f)                     # arriba real (+Y de la camara)

    # Rotacion (filas = ejes de la camara) seguida de traslacion -ojo
    rot = np.eye(4)
    rot[0, :3] = r
    rot[1, :3] = u
    rot[2, :3] = -f
    tras = np.eye(4)
    tras[:3, 3] = -ojo
    return rot @ tras


def punto_a_camara(m_vista: np.ndarray, punto_mundo) -> np.ndarray:
    """Transforma un punto (3,) del mundo al espacio de la camara."""
    p = np.append(np.asarray(punto_mundo, dtype=float), 1.0)
    return (m_vista @ p)[:3]

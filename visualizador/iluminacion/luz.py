"""Definicion de la luz y del modelo de iluminacion base compartido.

Todo el calculo se hace en espacio de la camara: el observador esta en el origen,
asi que el vector hacia el observador desde un punto P es V = -P normalizado.

Modelo de Phong (por punto, por vertice o por cara segun el modo):
    I = Ka*Ia + Kd*Id*max(N.L, 0) + Ks*Is*especular
    especular (Phong)       = max(R.V, 0)^n,  R = 2(N.L)N - L
    especular (Blinn-Phong) = max(N.H, 0)^n,  H = (L+V)/|L+V|
Lambert usa solo los terminos ambiente y difuso.

Nota de implementacion: los vectores se manejan como tres arreglos separados
(x, y, z), cada uno de longitud P. Con numpy esto es mucho mas rapido que un
arreglo (P,3), porque las operaciones con broadcasting sobre un eje de tamano 3
tienen un costo fijo alto por fila.
"""
from dataclasses import dataclass, field

import numpy as np

from ..malla import Material

F32 = np.float32


@dataclass
class Luz:
    posicion: np.ndarray = field(default_factory=lambda: np.array([0.4, 0.5, 0.6]))  # en espacio de camara
    color: np.ndarray = field(default_factory=lambda: np.array([1.0, 1.0, 1.0]))      # Id = Is
    ambiente: np.ndarray = field(default_factory=lambda: np.array([0.15, 0.15, 0.15]))  # Ia


def normalizar(v: np.ndarray) -> np.ndarray:
    """Normaliza vectores (…,3) fila por fila; los vectores nulos se dejan en cero."""
    longitud = np.sqrt(np.einsum("...d,...d->...", v, v))
    np.maximum(longitud, 1e-20, out=longitud)
    return v / longitud[..., None]


def _componentes(v: np.ndarray):
    """(P,3) -> tres arreglos contiguos (P,) en float32."""
    v = np.asarray(v, dtype=F32)
    return (np.ascontiguousarray(v[:, 0]), np.ascontiguousarray(v[:, 1]),
            np.ascontiguousarray(v[:, 2]))


def _normalizar_xyz(x, y, z):
    inv = x * x + y * y + z * z
    np.maximum(inv, 1e-20, out=inv)
    inv = 1.0 / np.sqrt(inv)
    return x * inv, y * inv, z * inv


def iluminar(normales: np.ndarray, posiciones: np.ndarray, luz: Luz, material: Material,
             color_base: np.ndarray, especular: str | None = "phong") -> np.ndarray:
    """Evalua el modelo de iluminacion en P puntos.

    normales   (P,3) unitarias, en espacio de camara
    posiciones (P,3) en espacio de camara
    especular  "phong", "blinn" o None (solo ambiente + difuso = Lambert)
    color_base (3,) color del objeto que multiplica a Ka y Kd
    Devuelve (P,3) en [0, 1].
    """
    nx, ny, nz = _componentes(normales)
    px, py, pz = _componentes(posiciones)
    lp = np.asarray(luz.posicion, dtype=F32)
    color_base = np.asarray(color_base, dtype=F32)

    # L: direccion del punto hacia la luz. N.L mide cuanto "mira" la superficie a la luz.
    lx, ly, lz = _normalizar_xyz(lp[0] - px, lp[1] - py, lp[2] - pz)
    n_dot_l = nx * lx + ny * ly + nz * lz
    np.maximum(n_dot_l, 0.0, out=n_dot_l)

    ambiente = (material.ka * luz.ambiente * color_base).astype(F32)
    kd = (material.kd * color_base * luz.color).astype(F32)

    # color (P,3): canal por canal para evitar broadcasting sobre el eje de 3
    color = np.empty((n_dot_l.shape[0], 3), dtype=F32)
    for c in range(3):
        color[:, c] = ambiente[c] + kd[c] * n_dot_l

    if especular is not None:
        # V: direccion del punto hacia el observador (que esta en el origen)
        vx, vy, vz = _normalizar_xyz(-px, -py, -pz)
        if especular == "phong":
            # R: reflexion de L respecto a N. Hay brillo cuando R apunta hacia V.
            dos_ndl = 2.0 * n_dot_l
            rx, ry, rz = dos_ndl * nx - lx, dos_ndl * ny - ly, dos_ndl * nz - lz
            base = rx * vx + ry * vy + rz * vz
        elif especular == "blinn":
            # H: vector medio entre L y V. Hay brillo cuando N apunta hacia H.
            hx, hy, hz = _normalizar_xyz(lx + vx, ly + vy, lz + vz)
            base = nx * hx + ny * hy + nz * hz
        else:
            raise ValueError(f"especular desconocido: {especular}")
        np.maximum(base, 0.0, out=base)
        # Sin luz difusa no hay reflejo especular (evita brillos en la cara oculta)
        base[n_dot_l <= 0] = 0.0
        spec = np.power(base, F32(material.brillo))
        ks = (material.ks * luz.color).astype(F32)
        for c in range(3):
            color[:, c] += ks[c] * spec

    np.clip(color, 0.0, 1.0, out=color)
    return color

"""Dibujo de lineas por DDA (Digital Differential Analyzer), vectorizado con numpy.

Idea del DDA: para una linea de (x0,y0) a (x1,y1) se dan N = max(|dx|,|dy|) + 1
pasos; en cada paso x e y avanzan dx/N y dy/N, y se redondea al pixel. Aqui se
hace para todas las aristas a la vez: se genera una rejilla (E, N_max) de pasos,
se calculan todas las posiciones y se descartan las que exceden la longitud de
cada arista o salen de la pantalla.
"""
import numpy as np

from .framebuffer import Framebuffer


def dibujar_lineas(fb: Framebuffer, p0: np.ndarray, p1: np.ndarray, color=(230, 230, 230),
                   profundidad: np.ndarray | None = None, sesgo_z: float = 1e-3):
    """Dibuja E lineas. p0, p1: (E,2) en pixeles.

    Si `profundidad` (E,2) viene con el z de cada extremo, se respeta el z-buffer
    (con un sesgo para que las aristas ganen a las caras que las contienen);
    si no, se dibuja encima de todo.
    """
    if p0.shape[0] == 0:
        return
    d = p1 - p0
    pasos = np.ceil(np.abs(d).max(axis=1)).astype(int) + 1   # (E,)
    n_max = int(pasos.max())
    t = np.arange(n_max)[None, :]                             # (1, N_max)
    frac = t / np.maximum(pasos - 1, 1)[:, None]              # (E, N_max) en [0,1]
    valido = t < pasos[:, None]

    x = np.rint(p0[:, 0:1] + frac * d[:, 0:1]).astype(int)
    y = np.rint(p0[:, 1:2] + frac * d[:, 1:2]).astype(int)
    valido &= (x >= 0) & (x < fb.ancho) & (y >= 0) & (y < fb.alto)

    xs, ys = x[valido], y[valido]
    if profundidad is not None:
        z = profundidad[:, 0:1] + frac * (profundidad[:, 1:2] - profundidad[:, 0:1])
        zs = z[valido] - sesgo_z
        visible = zs <= fb.profundidad[ys, xs]
        xs, ys = xs[visible], ys[visible]
    fb.color[ys, xs] = np.asarray(color, dtype=np.uint8)

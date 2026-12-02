"""Etapa 4: espacio de recorte -> NDC -> viewport (pixeles).

Entrada: triangulos con vertices homogeneos (x, y, z, w) tras la proyeccion.
1. Recorte contra el plano near (w > epsilon). Los triangulos totalmente detras se
   descartan; los que cruzan el plano se recortan con Sutherland-Hodgman, lo que
   puede generar hasta 2 triangulos. Los atributos de vertice se interpolan.
2. Division perspectiva: (x/w, y/w, z/w) en [-1, 1].
3. Transformacion de viewport: NDC -> pixeles, con el eje Y hacia abajo.
El recorte contra los planos laterales se resuelve en el rasterizador acotando el
bbox del triangulo a la pantalla, lo cual es equivalente para fines de visualizacion.
"""
import numpy as np

EPS_NEAR = 1e-5


def recortar_near(clip: np.ndarray, atributos: np.ndarray):
    """Recorta triangulos (T,3,4) con atributos (T,3,K) contra w > EPS_NEAR.

    Devuelve (clip', atributos', origen) con T' triangulos; `origen` (T',) es el
    indice del triangulo original del que proviene cada triangulo de salida.
    """
    w = clip[:, :, 3]
    dentro = w > EPS_NEAR
    todos = dentro.all(axis=1)
    ninguno = ~dentro.any(axis=1)
    parciales = ~todos & ~ninguno

    salida_clip = [clip[todos]]
    salida_attr = [atributos[todos]]
    origen = [np.nonzero(todos)[0]]

    for t in np.nonzero(parciales)[0]:
        poligono = _sutherland_hodgman(clip[t], atributos[t])
        # El poligono recortado tiene 3 o 4 vertices: se triangula en abanico
        for k in range(1, len(poligono) - 1):
            tri = [poligono[0], poligono[k], poligono[k + 1]]
            salida_clip.append(np.array([v[0] for v in tri])[None])
            salida_attr.append(np.array([v[1] for v in tri])[None])
            origen.append(np.array([t]))

    return (np.concatenate(salida_clip, axis=0), np.concatenate(salida_attr, axis=0),
            np.concatenate(origen, axis=0))


def _sutherland_hodgman(tri_clip: np.ndarray, tri_attr: np.ndarray):
    """Recorta un triangulo contra el plano w = EPS_NEAR. Devuelve lista de (clip, attr)."""
    salida = []
    n = 3
    for i in range(n):
        a_c, a_a = tri_clip[i], tri_attr[i]
        b_c, b_a = tri_clip[(i + 1) % n], tri_attr[(i + 1) % n]
        a_dentro = a_c[3] > EPS_NEAR
        b_dentro = b_c[3] > EPS_NEAR
        if a_dentro:
            salida.append((a_c, a_a))
        if a_dentro != b_dentro:
            t = (EPS_NEAR - a_c[3]) / (b_c[3] - a_c[3])
            salida.append((a_c + t * (b_c - a_c), a_a + t * (b_a - a_a)))
    return salida


def division_perspectiva(clip: np.ndarray) -> np.ndarray:
    """(…,4) -> (…,3) en coordenadas normalizadas de dispositivo."""
    w = clip[..., 3:4]
    return clip[..., :3] / w


def a_viewport(ndc: np.ndarray, ancho: int, alto: int) -> np.ndarray:
    """NDC (…,3) -> pantalla (…,3) = (sx, sy, z_ndc). sy crece hacia abajo."""
    pantalla = np.empty_like(ndc)
    pantalla[..., 0] = (ndc[..., 0] + 1.0) * 0.5 * ancho
    pantalla[..., 1] = (1.0 - ndc[..., 1]) * 0.5 * alto
    pantalla[..., 2] = ndc[..., 2]
    return pantalla


def recorte_y_viewport(clip: np.ndarray, atributos: np.ndarray, ancho: int, alto: int):
    """Pipeline completo de la etapa: recorte near, division y viewport.

    clip (T,3,4), atributos (T,3,K) -> pantalla (T',3,3), atributos (T',3,K), origen (T',)
    """
    clip_r, attr_r, origen = recortar_near(clip, atributos)
    pantalla = a_viewport(division_perspectiva(clip_r), ancho, alto)
    return pantalla, attr_r, origen

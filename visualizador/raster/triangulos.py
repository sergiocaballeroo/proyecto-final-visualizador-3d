"""Rasterizador de triangulos por lineas de barrido (scanline) con z-buffer.

Como funciona (por triangulo):
  1. Se calcula el rango de filas (y) de pixeles que cubre el triangulo.
  2. Cada arista del triangulo define una "funcion de arista" lineal
         l_i(x, y) = A_i * x + B_i * y + C_i
     que vale 0 sobre la arista, > 0 hacia adentro y < 0 hacia afuera. Las tres
     funciones son ademas las coordenadas baricentricas (l0 + l1 + l2 = 1).
  3. Para cada fila y (centro del pixel y + 0.5) se despeja x en l_i >= 0 para
     las tres aristas: cada una da una cota inferior o superior en x. El pixel
     esta dentro si x_inicio <= x <= x_fin. Asi se generan SOLO los pixeles
     interiores, sin recorrer todo el rectangulo envolvente.
  4. La profundidad de cada pixel es z = l0*z0 + l1*z1 + l2*z2. Si es menor que
     la guardada en el z-buffer, el pixel gana y se dibuja.
  5. Cualquier atributo de vertice (color, normal, posicion) se interpola igual:
     a = l0*a0 + l1*a1 + l2*a2, y se pasa al sombreador.

Cada triangulo se barre por su eje MAS CORTO: por filas si es mas ancho que
alto y por columnas si es mas alto que ancho (se intercambian los papeles de x
e y). Asi el numero de lineas de barrido es minimo aunque el modelo tenga
triangulos muy alargados.

Para que sea rapido en Python no se recorre triangulo por triangulo: los
triangulos se agrupan por numero de lineas de barrido (potencias de 2) y cada
grupo se procesa completo con numpy sobre arreglos (3 aristas, lineas,
num_triangulos). Los fragmentos de todos los grupos se juntan, el z-test se
resuelve una sola vez con np.minimum.at y solo los pixeles ganadores se
sombrean.

Nota de implementacion: los arreglos se organizan con el eje "largo" (numero de
triangulos o de fragmentos) al final, y los atributos se interpolan componente
por componente. En numpy, el broadcasting sobre un eje corto (de 3) es muy
lento, asi que se evita.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

from .framebuffer import Framebuffer

TAMANOS_LOTE = (4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096)
EPS_A = 1e-7  # umbral para considerar paralela al barrido una arista (A ~ 0)
F32 = np.float32

# Un sombreador recibe los atributos interpolados (F, K) de F fragmentos y el
# indice del triangulo de cada fragmento (F,), y devuelve colores (F, 3) en [0,1].
Sombreador = Callable[[np.ndarray, np.ndarray], np.ndarray]


def area_signada(p: np.ndarray) -> np.ndarray:
    """Doble area con signo de triangulos (T,3,2|3). Positiva = antihorario en pantalla."""
    x0, y0 = p[:, 0, 0], p[:, 0, 1]
    x1, y1 = p[:, 1, 0], p[:, 1, 1]
    x2, y2 = p[:, 2, 0], p[:, 2, 1]
    return (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)


def coeficientes_arista(p: np.ndarray, area: np.ndarray) -> np.ndarray:
    """Devuelve (3 coef A|B|C, 3 aristas, T): coeficientes de l0, l1 y l2, ya
    divididos entre el doble del area, de modo que l_i(x, y) = A*x + B*y + C."""
    x0, y0 = p[:, 0, 0], p[:, 0, 1]
    x1, y1 = p[:, 1, 0], p[:, 1, 1]
    x2, y2 = p[:, 2, 0], p[:, 2, 1]
    inv = 1.0 / area
    # l0 = ((x1 - x)(y2 - y) - (x2 - x)(y1 - y)) / area   (opuesta al vertice 0)
    a0, b0, c0 = (y1 - y2) * inv, (x2 - x1) * inv, (x1 * y2 - x2 * y1) * inv
    # l1 = ((x2 - x)(y0 - y) - (x0 - x)(y2 - y)) / area   (opuesta al vertice 1)
    a1, b1, c1 = (y2 - y0) * inv, (x0 - x2) * inv, (x2 * y0 - x0 * y2) * inv
    # l2 = 1 - l0 - l1
    a2, b2, c2 = -(a0 + a1), -(b0 + b1), 1.0 - (c0 + c1)
    return np.array([[a0, a1, a2], [b0, b1, b2], [c0, c1, c2]], dtype=F32)


def rasterizar_triangulos(fb: Framebuffer, pantalla: np.ndarray, atributos: np.ndarray,
                          sombreador: Sombreador, cull: bool = True,
                          ids: np.ndarray | None = None):
    """Dibuja triangulos sobre el framebuffer.

    pantalla  (T,3,3): (sx, sy, z) de cada vertice en pixeles / profundidad NDC
    atributos (T,3,K): atributos por vertice que se interpolan y pasan al sombreador
    sombreador: funcion (atributos_interp (F,K), id_triangulo (F,)) -> color (F,3)
    cull: descartar caras traseras (orientacion horaria en pantalla; como Y va
          hacia abajo, las caras frontales antihorarias del modelo tienen area < 0)
    ids: (T,) identificador que el sombreador recibe por fragmento (por defecto 0..T-1)
    """
    T = pantalla.shape[0]
    if T == 0:
        return
    if ids is None:
        ids = np.arange(T)
    pantalla = pantalla.astype(F32, copy=False)
    atributos = atributos.astype(F32, copy=False)
    area = area_signada(pantalla)
    visibles = area < 0 if cull else area != 0
    # Tambien se descartan los triangulos totalmente fuera de la pantalla
    sx, sy = pantalla[:, :, 0], pantalla[:, :, 1]
    visibles &= (sx.max(axis=1) >= 0) & (sx.min(axis=1) < fb.ancho)
    visibles &= (sy.max(axis=1) >= 0) & (sy.min(axis=1) < fb.alto)
    pantalla, atributos, ids, area = pantalla[visibles], atributos[visibles], ids[visibles], area[visibles]
    if pantalla.shape[0] == 0:
        return

    # Rango de filas y columnas de cada triangulo, acotado a la pantalla (recorte lateral)
    sx, sy = pantalla[:, :, 0], pantalla[:, :, 1]
    xmin = np.clip(np.floor(sx.min(axis=1)), 0, fb.ancho - 1).astype(np.int32)
    xmax = np.clip(np.ceil(sx.max(axis=1)), 0, fb.ancho - 1).astype(np.int32)
    ymin = np.clip(np.floor(sy.min(axis=1)), 0, fb.alto - 1).astype(np.int32)
    ymax = np.clip(np.ceil(sy.max(axis=1)), 0, fb.alto - 1).astype(np.int32)
    coef = coeficientes_arista(pantalla, area)              # (3, 3, T)

    # Eleccion del eje de barrido: el mas corto de cada triangulo. Para los
    # triangulos "altos" se intercambian x <-> y (coeficientes A <-> B y
    # limites) y se barre por columnas; al final se deshace el intercambio.
    alto_bb = ymax - ymin + 1
    ancho_bb = xmax - xmin + 1
    transponer = ancho_bb < alto_bb
    coef_scan = coef.copy()
    coef_scan[0, :, transponer] = coef[1, :, transponer]
    coef_scan[1, :, transponer] = coef[0, :, transponer]
    umin = np.where(transponer, ymin, xmin)   # limites sobre el eje "x" del barrido
    umax = np.where(transponer, ymax, xmax)
    vmin = np.where(transponer, xmin, ymin)   # limites sobre el eje "y" del barrido
    lineas = np.where(transponer, ancho_bb, alto_bb)

    # Agrupar por numero de lineas de barrido (potencia de 2) y generar fragmentos
    bucket = np.searchsorted(np.array(TAMANOS_LOTE), lineas, side="left")
    orden = np.argsort(bucket, kind="stable")
    buckets_unicos, inicios = np.unique(bucket[orden], return_index=True)
    fines = np.append(inicios[1:], orden.size)
    fragmentos = []
    for b, i0, i1 in zip(buckets_unicos, inicios, fines):
        sel = orden[i0:i1]
        if b < len(TAMANOS_LOTE):
            grupos = [(sel, TAMANOS_LOTE[b])]
        else:  # triangulos con mas lineas que el lote maximo: uno por uno
            grupos = [(np.array([t]), int(lineas[t])) for t in sel]
        for s_, tam in grupos:
            frag = _fragmentos_lote(coef_scan[:, :, s_], umin[s_], umax[s_], vmin[s_],
                                    lineas[s_], tam, s_)
            if frag is not None:
                fragmentos.append(frag)
    if not fragmentos:
        return

    # Unir todos los fragmentos candidatos del cuadro y deshacer la transposicion
    u = np.concatenate([f[0] for f in fragmentos])
    v = np.concatenate([f[1] for f in fragmentos])
    tri = np.concatenate([f[2] for f in fragmentos])
    tr = transponer[tri]
    x = np.where(tr, v, u)
    y = np.where(tr, u, v)

    # Baricentricas exactas en el centro de cada pixel (con los coeficientes originales)
    xc = x.astype(F32) + F32(0.5)
    yc = y.astype(F32) + F32(0.5)
    l0 = coef[0, 0, tri] * xc + coef[1, 0, tri] * yc + coef[2, 0, tri]
    l1 = coef[0, 1, tri] * xc + coef[1, 1, tri] * yc + coef[2, 1, tri]
    l2 = 1.0 - l0 - l1
    z_f = l0 * pantalla[tri, 0, 2] + l1 * pantalla[tri, 1, 2] + l2 * pantalla[tri, 2, 2]
    plano = y * fb.ancho + x

    # Z-test: el fragmento mas cercano por pixel gana (incluyendo lo ya dibujado).
    # Si dos fragmentos empatan exactamente en z (arista compartida) ambos se
    # consideran ganadores; escriben el mismo pixel y el resultado es el mismo.
    zbuf = fb.profundidad.reshape(-1)
    np.minimum.at(zbuf, plano, z_f)
    gana = zbuf[plano] == z_f
    if not gana.any():
        return
    idx = np.nonzero(gana)[0]
    plano_g, tri_g = plano[idx], tri[idx]
    l0, l1, l2 = l0[idx], l1[idx], l2[idx]

    # Interpolar atributos (componente por componente) y sombrear SOLO los
    # pixeles ganadores, una sola vez por cuadro
    K = atributos.shape[2]
    a = atributos[tri_g]                                    # (F, 3, K)
    attr_interp = np.empty((idx.shape[0], K), dtype=F32)
    for k in range(K):
        attr_interp[:, k] = l0 * a[:, 0, k] + l1 * a[:, 1, k] + l2 * a[:, 2, k]
    color = sombreador(attr_interp, ids[tri_g])
    color8 = np.clip(color * 255.0, 0, 255).astype(np.uint8)
    fb.color.reshape(-1, 3)[plano_g] = color8


def _fragmentos_lote(coef: np.ndarray, xmin: np.ndarray, xmax: np.ndarray, ymin: np.ndarray,
                     lineas: np.ndarray, tam_h: int, indices_tri: np.ndarray):
    """Genera los fragmentos de un lote de triangulos con a lo mas `tam_h` lineas
    de barrido. Aqui "x" es el eje a lo largo de la linea e "y" el eje de barrido
    (pueden venir intercambiados por el llamador).

    coef (3, 3, n): coeficientes (A|B|C, arista, triangulo)
    Devuelve (x, y, tri) o None: coordenadas del pixel e indice global del
    triangulo de cada fragmento.
    """
    n = coef.shape[2]
    A = coef[0][:, None, :]                                   # (3,1,n)
    B = coef[1][:, None, :]
    C = coef[2][:, None, :]
    j = np.arange(tam_h, dtype=np.int32)
    yc = (ymin[None, :] + j[:, None]).astype(F32) + F32(0.5)  # (th,n) centros de fila

    # Para cada arista y fila: l_i(x) = A*x + val, con val = B*y + C
    val = B * yc[None, :, :] + C                              # (3,th,n)
    with np.errstate(divide="ignore", invalid="ignore"):
        q = -val / A                                          # x donde l_i = 0
    positivo = A > EPS_A
    negativo = A < -EPS_A
    paralela = ~positivo & ~negativo
    # A > 0: x >= q (cota inferior);  A < 0: x <= q (cota superior)
    lo = np.where(positivo, q, -np.inf).max(axis=0)           # (th,n)
    hi = np.where(negativo, q, np.inf).min(axis=0)
    # Arista paralela al barrido: la fila entera esta dentro o fuera segun val
    fuera = (paralela & (val < 0)).any(axis=0)
    lo[fuera] = np.inf
    # Filas que exceden la altura real del triangulo
    lo[j[:, None] >= lineas[None, :]] = np.inf

    # De centros de pixel (x + 0.5) a indices enteros de pixel, acotados
    # (se acota en float antes de pasar a entero para que +-inf no desborde)
    x_ini = np.clip(np.ceil(lo - 0.5), xmin[None, :], xmax[None, :] + 1).astype(np.int64)
    x_fin = np.clip(np.floor(hi - 0.5), xmin[None, :] - 1, xmax[None, :]).astype(np.int64)
    cuenta = np.clip(x_fin - x_ini + 1, 0, None)              # pixeles por fila (th,n)
    total = int(cuenta.sum())
    if total == 0:
        return None

    # Expandir cada fila a sus pixeles: fila_id repetido `cuenta` veces + desplazamiento
    cuenta_f = cuenta.reshape(-1)
    fila_id = np.repeat(np.arange(tam_h * n), cuenta_f)
    inicio_acum = np.cumsum(cuenta_f) - cuenta_f
    desplazamiento = np.arange(total) - np.repeat(inicio_acum, cuenta_f)
    tri_i = fila_id % n
    jj = fila_id // n
    x = x_ini.reshape(-1)[fila_id] + desplazamiento
    y = ymin[tri_i] + jj
    return x, y, indices_tri[tri_i]

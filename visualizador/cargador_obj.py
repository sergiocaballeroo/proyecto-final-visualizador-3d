"""Lector de archivos .obj "simples" (Wavefront) y su .mtl asociado.

Soporta:
  v  x y z            posiciones
  vn x y z            normales
  vt u v              (se ignoran, la botella no tiene UVs)
  f  a b c [d ...]    caras con formatos a, a/b, a//c, a/b/c; se triangulan en abanico
  mtllib archivo.mtl  material
  usemtl nombre
"""
from __future__ import annotations

import os

import numpy as np

from .malla import Malla, Material


def _leer_mtl(ruta: str) -> dict[str, Material]:
    materiales: dict[str, Material] = {}
    actual: Material | None = None
    if not os.path.exists(ruta):
        return materiales
    with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
        for linea in f:
            partes = linea.split()
            if not partes or partes[0].startswith("#"):
                continue
            clave = partes[0]
            if clave == "newmtl":
                actual = Material(nombre=partes[1])
                materiales[partes[1]] = actual
            elif actual is None:
                continue
            elif clave == "Ka":
                actual.ka = np.array(partes[1:4], dtype=float)
            elif clave == "Kd":
                actual.kd = np.array(partes[1:4], dtype=float)
            elif clave == "Ks":
                actual.ks = np.array(partes[1:4], dtype=float)
            elif clave == "Ns":
                actual.brillo = float(partes[1])
    return materiales


def _indice(token: str, total: int) -> int:
    """Convierte un indice .obj (1-based, negativos relativos) a 0-based."""
    i = int(token)
    return i - 1 if i > 0 else total + i


def cargar_obj(ruta: str) -> Malla:
    vertices: list[list[float]] = []
    normales: list[list[float]] = []
    caras: list[list[int]] = []
    caras_normales: list[list[int]] = []
    materiales: dict[str, Material] = {}
    material_actual: Material | None = None
    nombre = ""
    directorio = os.path.dirname(os.path.abspath(ruta))

    with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
        for linea in f:
            partes = linea.split()
            if not partes or partes[0].startswith("#"):
                continue
            clave = partes[0]
            if clave == "v":
                vertices.append([float(x) for x in partes[1:4]])
            elif clave == "vn":
                normales.append([float(x) for x in partes[1:4]])
            elif clave == "o" or clave == "g":
                nombre = nombre or " ".join(partes[1:])
            elif clave == "mtllib":
                materiales.update(_leer_mtl(os.path.join(directorio, " ".join(partes[1:]))))
            elif clave == "usemtl":
                material_actual = materiales.get(partes[1], material_actual)
            elif clave == "f":
                idx_v: list[int] = []
                idx_n: list[int] = []
                for token in partes[1:]:
                    campos = token.split("/")
                    idx_v.append(_indice(campos[0], len(vertices)))
                    if len(campos) >= 3 and campos[2] != "":
                        idx_n.append(_indice(campos[2], len(normales)))
                    else:
                        idx_n.append(-1)
                # Triangulacion en abanico: (0,1,2), (0,2,3), ...
                for k in range(1, len(idx_v) - 1):
                    caras.append([idx_v[0], idx_v[k], idx_v[k + 1]])
                    caras_normales.append([idx_n[0], idx_n[k], idx_n[k + 1]])

    v = np.asarray(vertices, dtype=np.float64)
    c = np.asarray(caras, dtype=np.int64)
    cn = np.asarray(caras_normales, dtype=np.int64)
    n = np.asarray(normales, dtype=np.float64) if normales else np.zeros((0, 3))

    # Si alguna cara no tiene normales, calculamos normales por vertice promediando
    # las normales de las caras adyacentes y las usamos para esas caras.
    if cn.size and (cn < 0).any():
        n_calc = _normales_por_vertice(v, c)
        base = n.shape[0]
        n = np.concatenate([n, n_calc], axis=0) if n.size else n_calc
        sin_normal = cn < 0
        cn = np.where(sin_normal, c + base, cn)

    if n.size:
        longitud = np.linalg.norm(n, axis=1, keepdims=True)
        n = n / np.where(longitud == 0, 1.0, longitud)

    material = material_actual or Material()
    return Malla(vertices=v, normales=n, caras=c, caras_normales=cn,
                 material=material, nombre=nombre)


def _normales_por_vertice(v: np.ndarray, c: np.ndarray) -> np.ndarray:
    p0, p1, p2 = v[c[:, 0]], v[c[:, 1]], v[c[:, 2]]
    nf = np.cross(p1 - p0, p2 - p0)
    acumulado = np.zeros_like(v)
    for k in range(3):
        np.add.at(acumulado, c[:, k], nf)
    longitud = np.linalg.norm(acumulado, axis=1, keepdims=True)
    return acumulado / np.where(longitud == 0, 1.0, longitud)

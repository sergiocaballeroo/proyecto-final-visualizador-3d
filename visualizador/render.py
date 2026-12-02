"""Orquestador del pipeline de renderizado.

Une las etapas en orden para producir un cuadro:
    espacio del objeto --(modelo)--> mundo --(vista)--> camara --(proyeccion)--> recorte
    --(recorte near, division perspectiva, viewport)--> pixeles --(rasterizador + sombreador)--> imagen

La interfaz grafica solo necesita llamar a `Renderizador.renderizar(rotacion, modo)`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .iluminacion import blinn_phong, gouraud, lambert, phong
from .iluminacion.luz import Luz
from .malla import Malla
from .pipeline.espacio_camara import matriz_proyeccion
from .pipeline.espacio_mundo import matriz_vista
from .pipeline.espacio_objeto import matriz_modelo, transformar_normales, transformar_puntos
from .pipeline.espacio_recorte import EPS_NEAR, a_viewport, division_perspectiva, recorte_y_viewport
from .raster.framebuffer import Framebuffer
from .raster.lineas import dibujar_lineas
from .raster.triangulos import rasterizar_triangulos

MODOS = ("wireframe", "lambert", "gouraud", "phong", "blinn_phong")
NOMBRES_MODOS = {
    "wireframe": "Wireframe",
    "lambert": "Plano (Lambert)",
    "gouraud": "Gouraud",
    "phong": "Phong",
    "blinn_phong": "Blinn-Phong",
}


@dataclass
class Camara:
    ojo: tuple = (0.0, 0.0, 3.2)
    objetivo: tuple = (0.0, 0.0, 0.0)
    arriba: tuple = (0.0, 1.0, 0.0)
    fov: float = 45.0
    near: float = 0.1
    far: float = 100.0


@dataclass
class Renderizador:
    malla: Malla
    ancho: int = 480
    alto: int = 480
    camara: Camara = field(default_factory=Camara)
    luz: Luz = field(default_factory=Luz)
    color_base: np.ndarray = field(default_factory=lambda: np.array([0.55, 0.78, 0.95]))
    color_wire: tuple = (235, 235, 235)
    escala_objetivo: float = 2.0   # altura deseada del modelo en unidades de mundo

    def __post_init__(self):
        self.fb = Framebuffer(self.ancho, self.alto)
        # El modelo se centra en su bbox y se escala para que su dimension mayor
        # mida `escala_objetivo`; asi cualquier .obj se ve del mismo tamano.
        self.centro_modelo = self.malla.centro()
        mayor = float(self.malla.tamano().max())
        s = self.escala_objetivo / mayor if mayor > 0 else 1.0
        self.escala = (s, s, s)
        self.m_vista = matriz_vista(self.camara.ojo, self.camara.objetivo, self.camara.arriba)
        self.m_proy = matriz_proyeccion(self.camara.fov, self.ancho / self.alto,
                                        self.camara.near, self.camara.far)
        self.aristas = self.malla.aristas_unicas()

    # ------------------------------------------------------------------ pipeline
    def transformar(self, rotacion):
        """Devuelve (pos_cam (N,3), norm_cam (M,3), clip (N,4)) para la pose dada."""
        m_modelo = matriz_modelo(self.escala, rotacion, (0.0, 0.0, 0.0), self.centro_modelo)
        m_modelo_vista = self.m_vista @ m_modelo                     # objeto -> camara
        pos_cam = transformar_puntos(m_modelo_vista, self.malla.vertices)[:, :3]
        norm_cam = transformar_normales(m_modelo_vista, self.malla.normales)
        clip = transformar_puntos(self.m_proy, pos_cam)              # camara -> recorte
        return pos_cam, norm_cam, clip

    def renderizar(self, rotacion=(0.0, 0.0, 0.0), modo: str = "phong",
                   superponer_wire: bool = False) -> Framebuffer:
        if modo not in MODOS:
            raise ValueError(f"modo desconocido: {modo}")
        self.fb.limpiar()
        pos_cam, norm_cam, clip = self.transformar(rotacion)
        caras, caras_n = self.malla.caras, self.malla.caras_normales

        if modo != "wireframe":
            clip_tri = clip[caras]                 # (T,3,4)
            pos_tri = pos_cam[caras]               # (T,3,3)
            norm_tri = norm_cam[caras_n]           # (T,3,3)
            mat = self.malla.material

            if modo == "lambert":
                colores = lambert.color_por_cara(pos_tri, self.luz, mat, self.color_base)
                atributos = np.zeros((caras.shape[0], 3, 1))
                sombreador = lambert.sombreador_plano(colores)
            elif modo == "gouraud":
                atributos = gouraud.color_por_vertice(norm_tri, pos_tri, self.luz, mat, self.color_base)
                sombreador = gouraud.sombreador_gouraud
            elif modo == "phong":
                atributos = phong.atributos_por_vertice(norm_tri, pos_tri)
                sombreador = phong.crear_sombreador(self.luz, mat, self.color_base)
            else:  # blinn_phong
                atributos = blinn_phong.atributos_por_vertice(norm_tri, pos_tri)
                sombreador = blinn_phong.crear_sombreador(self.luz, mat, self.color_base)

            # `origen` conserva el indice del triangulo original aunque el recorte
            # near divida alguno; asi el sombreador plano encuentra su color.
            pantalla, atributos, origen = recorte_y_viewport(clip_tri, atributos, self.ancho, self.alto)
            rasterizar_triangulos(self.fb, pantalla, atributos, sombreador, cull=True, ids=origen)

        if modo == "wireframe" or superponer_wire:
            self._dibujar_wireframe(clip, respetar_z=(modo != "wireframe"))
        return self.fb

    def _dibujar_wireframe(self, clip: np.ndarray, respetar_z: bool):
        a, b = self.aristas[:, 0], self.aristas[:, 1]
        # Solo aristas con ambos extremos delante del plano near
        ok = (clip[a, 3] > EPS_NEAR) & (clip[b, 3] > EPS_NEAR)
        a, b = a[ok], b[ok]
        usados = np.unique(np.concatenate([a, b]))
        px = np.zeros((clip.shape[0], 3))
        px[usados] = a_viewport(division_perspectiva(clip[usados]), self.ancho, self.alto)
        p0, p1 = px[a], px[b]
        prof = np.stack([p0[:, 2], p1[:, 2]], axis=1) if respetar_z else None
        dibujar_lineas(self.fb, p0[:, :2], p1[:, :2], self.color_wire, profundidad=prof)

"""Framebuffer: buffer de color y buffer de profundidad (z-buffer).

El buffer de color es una imagen (alto, ancho, 3) en uint8.
El z-buffer guarda, por pixel, la profundidad mas cercana dibujada hasta ahora;
inicia en +infinito para que cualquier fragmento la supere.
"""
import numpy as np
from PIL import Image


class Framebuffer:
    def __init__(self, ancho: int, alto: int, fondo=(24, 26, 32)):
        self.ancho = ancho
        self.alto = alto
        self.fondo = np.array(fondo, dtype=np.uint8)
        self.color = np.empty((alto, ancho, 3), dtype=np.uint8)
        self.profundidad = np.empty((alto, ancho), dtype=np.float32)
        self._fondo_img = np.broadcast_to(self.fondo, self.color.shape).copy()
        self.limpiar()

    def limpiar(self):
        np.copyto(self.color, self._fondo_img)
        self.profundidad.fill(np.inf)

    def a_imagen(self) -> Image.Image:
        return Image.fromarray(self.color, mode="RGB")

    def guardar(self, ruta: str):
        self.a_imagen().save(ruta)

"""Animacion: secuencia de poses (rotaciones) para 5 segundos a 24 fps, en loop.

Cada cuadro i (0..119) define los angulos de rotacion sobre X, Y y Z. Cada eje
da un numero ENTERO de vueltas en el ciclo completo, asi el ultimo cuadro
empalma con el primero y el loop no "salta".
"""
from dataclasses import dataclass

import numpy as np


@dataclass
class Animacion:
    duracion_s: float = 5.0
    fps: int = 24
    vueltas: tuple[float, float, float] = (1.0, 2.0, 1.0)  # vueltas en X, Y, Z por ciclo
    cuadro: int = 0

    @property
    def total_cuadros(self) -> int:
        return int(round(self.duracion_s * self.fps))

    @property
    def intervalo_ms(self) -> int:
        return int(round(1000.0 / self.fps))

    def pose(self, cuadro: int | None = None) -> tuple[float, float, float]:
        """Angulos (rx, ry, rz) en radianes del cuadro indicado (o el actual)."""
        i = self.cuadro if cuadro is None else cuadro
        t = (i % self.total_cuadros) / self.total_cuadros  # fraccion del ciclo [0,1)
        vx, vy, vz = self.vueltas
        return (2.0 * np.pi * vx * t, 2.0 * np.pi * vy * t, 2.0 * np.pi * vz * t)

    def siguiente(self) -> tuple[float, float, float]:
        """Avanza un cuadro (con loop) y devuelve la pose del nuevo cuadro."""
        self.cuadro = (self.cuadro + 1) % self.total_cuadros
        return self.pose()

    def cuadro_por_tiempo(self, segundos: float) -> int:
        """Cuadro que corresponde a un tiempo transcurrido (en loop). Permite que
        el ciclo dure exactamente `duracion_s` aunque algun cuadro se dibuje tarde."""
        return int(segundos * self.fps) % self.total_cuadros

    def reiniciar(self):
        self.cuadro = 0

    def secuencia(self) -> list[tuple[float, float, float]]:
        """Las 120 poses completas, por si se quiere precalcular."""
        return [self.pose(i) for i in range(self.total_cuadros)]

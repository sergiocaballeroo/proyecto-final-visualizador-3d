"""Punto de entrada del visualizador 3D.

Uso:
    python main.py                      # abre modelos/botella.obj
    python main.py ruta/a/otro.obj      # abre otro archivo .obj simple
"""
import os
import sys

from visualizador.cargador_obj import cargar_obj
from visualizador.interfaz import VentanaVisualizador

RAIZ = os.path.dirname(os.path.abspath(__file__))
MODELO_POR_DEFECTO = os.path.join(RAIZ, "modelos", "botella.obj")


def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else MODELO_POR_DEFECTO
    malla = cargar_obj(ruta)
    print(f"Modelo '{malla.nombre or os.path.basename(ruta)}': {malla.num_vertices} vertices, "
          f"{malla.num_triangulos} triangulos, material {malla.material.nombre}")
    VentanaVisualizador(malla, titulo=f"Visualizador 3D - {os.path.basename(ruta)}").ejecutar()


if __name__ == "__main__":
    main()

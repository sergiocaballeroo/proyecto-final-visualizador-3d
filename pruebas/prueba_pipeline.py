"""Prueba del pipeline sin interfaz grafica.

Carga la botella, renderiza un cuadro en cada modo, guarda salida/<modo>.png y
reporta el tiempo promedio por cuadro de la animacion (debe ser < 41.7 ms para
sostener 24 fps). Ejecutar desde la raiz del proyecto:

    python pruebas/prueba_pipeline.py
"""
import os
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from visualizador.animacion import Animacion  # noqa: E402
from visualizador.cargador_obj import cargar_obj  # noqa: E402
from visualizador.render import MODOS, Renderizador  # noqa: E402


def main():
    malla = cargar_obj(os.path.join(RAIZ, "modelos", "botella.obj"))
    print(f"Malla '{malla.nombre}': {malla.num_vertices} vertices, "
          f"{malla.num_triangulos} triangulos, material {malla.material.nombre}")

    salida = os.path.join(RAIZ, "salida")
    os.makedirs(salida, exist_ok=True)
    r = Renderizador(malla)
    anim = Animacion()
    pose_demo = anim.pose(17)  # una pose "interesante" de la animacion

    for modo in MODOS:
        t0 = time.perf_counter()
        fb = r.renderizar(pose_demo, modo)
        dt = (time.perf_counter() - t0) * 1000
        ruta = os.path.join(salida, f"{modo}.png")
        fb.guardar(ruta)
        print(f"  {modo:12s} {dt:7.1f} ms -> {ruta}")

    fb = r.renderizar(pose_demo, "phong", superponer_wire=True)
    fb.guardar(os.path.join(salida, "phong_wire.png"))

    print("\nTiempo promedio por cuadro sobre el ciclo completo (120 cuadros):")
    for modo in MODOS:
        t0 = time.perf_counter()
        for i in range(anim.total_cuadros):
            r.renderizar(anim.pose(i), modo)
        prom = (time.perf_counter() - t0) * 1000 / anim.total_cuadros
        ok = "OK" if prom < 1000 / anim.fps else "LENTO"
        print(f"  {modo:12s} {prom:7.1f} ms/cuadro  ({1000 / prom:5.1f} fps) {ok}")


if __name__ == "__main__":
    main()

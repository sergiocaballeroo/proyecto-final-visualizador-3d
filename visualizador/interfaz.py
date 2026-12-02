"""Interfaz grafica (tkinter) del visualizador.

Este archivo NO contiene matematicas del pipeline ni de iluminacion: solo arma
la ventana, lee los controles y llama a `Renderizador.renderizar(...)`, que
devuelve un framebuffer que aqui se convierte en imagen para mostrarla.

Controles:
  - Modo de visualizacion (radio): Wireframe, Plano (Lambert), Gouraud, Phong, Blinn-Phong.
  - Animacion (check): gira el modelo sobre X, Y y Z durante 5 s a 24 fps, en loop.
  - Superponer wireframe (check): dibuja las aristas sobre el modelo sombreado.
  - Rotacion manual X/Y/Z (sliders): activos cuando la animacion esta apagada.
  - Resolucion (menu): tamano interno del framebuffer.
"""
from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk

from PIL import ImageTk

from .animacion import Animacion
from .malla import Malla
from .render import MODOS, NOMBRES_MODOS, Renderizador

RESOLUCIONES = (360, 420, 480, 600)
RESOLUCION_INICIAL = 480  # el framebuffer se muestra a su tamano nativo (sin escalar)


class VentanaVisualizador:
    def __init__(self, malla: Malla, titulo: str = "Visualizador 3D - Botella"):
        self.malla = malla
        self.animacion = Animacion(duracion_s=5.0, fps=24)
        self.renderizador = Renderizador(malla, ancho=RESOLUCION_INICIAL, alto=RESOLUCION_INICIAL)

        self.raiz = tk.Tk()
        self.raiz.title(titulo)
        self.raiz.resizable(False, False)

        # ---- variables de los controles
        self.var_modo = tk.StringVar(value="phong")
        self.var_animar = tk.BooleanVar(value=True)
        self.var_wire = tk.BooleanVar(value=False)
        self.var_rx = tk.DoubleVar(value=0.0)
        self.var_ry = tk.DoubleVar(value=30.0)
        self.var_rz = tk.DoubleVar(value=0.0)
        self.var_res = tk.IntVar(value=RESOLUCION_INICIAL)
        self.var_estado = tk.StringVar(value="")

        self._construir()
        self._t_inicio_anim = time.perf_counter()
        self._fps_hist: list[float] = []
        self.raiz.after(10, self._tick)

    # ------------------------------------------------------------------ UI
    def _construir(self):
        cuerpo = ttk.Frame(self.raiz, padding=8)
        cuerpo.grid(row=0, column=0, sticky="nsew")

        self.lienzo = tk.Label(cuerpo, bg="#181a20")
        self.lienzo.grid(row=0, column=0, rowspan=2, padx=(0, 10))
        self._crear_imagen_tk()

        panel = ttk.Frame(cuerpo)
        panel.grid(row=0, column=1, sticky="n")

        ttk.Label(panel, text="Visualizacion", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        for modo in MODOS:
            ttk.Radiobutton(panel, text=NOMBRES_MODOS[modo], value=modo,
                            variable=self.var_modo, command=self._redibujar).pack(anchor="w", padx=8)

        ttk.Separator(panel, orient="horizontal").pack(fill="x", pady=8)
        ttk.Checkbutton(panel, text="Animacion (5 s, 24 fps, loop)", variable=self.var_animar,
                        command=self._cambio_animacion).pack(anchor="w")
        ttk.Checkbutton(panel, text="Superponer wireframe", variable=self.var_wire,
                        command=self._redibujar).pack(anchor="w")
        ttk.Button(panel, text="Reiniciar animacion", command=self._reiniciar).pack(anchor="w", pady=(4, 0))

        ttk.Separator(panel, orient="horizontal").pack(fill="x", pady=8)
        ttk.Label(panel, text="Rotacion manual (grados)", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.sliders = []
        for etiqueta, var in (("X", self.var_rx), ("Y", self.var_ry), ("Z", self.var_rz)):
            fila = ttk.Frame(panel)
            fila.pack(anchor="w", fill="x")
            ttk.Label(fila, text=etiqueta, width=2).pack(side="left")
            s = ttk.Scale(fila, from_=0, to=360, variable=var, orient="horizontal", length=170,
                          command=lambda _v: self._redibujar())
            s.pack(side="left")
            self.sliders.append(s)

        ttk.Separator(panel, orient="horizontal").pack(fill="x", pady=8)
        fila = ttk.Frame(panel)
        fila.pack(anchor="w")
        ttk.Label(fila, text="Resolucion").pack(side="left")
        menu = ttk.OptionMenu(fila, self.var_res, self.var_res.get(), *RESOLUCIONES,
                              command=lambda _v: self._cambiar_resolucion())
        menu.pack(side="left", padx=6)

        ttk.Label(cuerpo, textvariable=self.var_estado, foreground="#555").grid(
            row=1, column=1, sticky="sw", pady=(8, 0))

        self._cambio_animacion()

    # ------------------------------------------------------------------ eventos
    def _cambio_animacion(self):
        estado = "disabled" if self.var_animar.get() else "normal"
        for s in self.sliders:
            s.state(["disabled"] if estado == "disabled" else ["!disabled"])
        if self.var_animar.get():
            self._t_inicio_anim = time.perf_counter() - self.animacion.cuadro / self.animacion.fps
        else:
            self._redibujar()

    def _reiniciar(self):
        self.animacion.reiniciar()
        self._t_inicio_anim = time.perf_counter()
        self._redibujar()

    def _cambiar_resolucion(self):
        n = int(self.var_res.get())
        self.renderizador = Renderizador(self.malla, ancho=n, alto=n)
        self._crear_imagen_tk()
        self._redibujar()

    def _crear_imagen_tk(self):
        """Una sola PhotoImage reutilizable: cada cuadro se pega encima (es mucho
        mas barato que crear una imagen nueva por cuadro)."""
        fb = self.renderizador.fb
        self._imagen_tk = ImageTk.PhotoImage(fb.a_imagen())
        self.lienzo.configure(image=self._imagen_tk, width=fb.ancho, height=fb.alto)

    def _pose_actual(self):
        if self.var_animar.get():
            return self.animacion.pose()
        import math  # solo conversion de unidades para los sliders
        return (math.radians(self.var_rx.get()), math.radians(self.var_ry.get()),
                math.radians(self.var_rz.get()))

    # ------------------------------------------------------------------ bucle
    def _tick(self):
        """Se ejecuta ~24 veces por segundo mientras la animacion esta activa."""
        if self.var_animar.get():
            transcurrido = time.perf_counter() - self._t_inicio_anim
            self.animacion.cuadro = self.animacion.cuadro_por_tiempo(transcurrido)
            dt = self._redibujar()
            espera = max(1, self.animacion.intervalo_ms - int(dt * 1000))
        else:
            espera = 50
        self.raiz.after(espera, self._tick)

    def _redibujar(self) -> float:
        t0 = time.perf_counter()
        fb = self.renderizador.renderizar(self._pose_actual(), self.var_modo.get(),
                                          superponer_wire=self.var_wire.get())
        self._imagen_tk.paste(fb.a_imagen())
        dt = time.perf_counter() - t0

        self._fps_hist.append(dt)
        self._fps_hist = self._fps_hist[-24:]
        prom = sum(self._fps_hist) / len(self._fps_hist)
        self.var_estado.set(
            f"{NOMBRES_MODOS[self.var_modo.get()]} | cuadro {self.animacion.cuadro + 1:3d}/"
            f"{self.animacion.total_cuadros} | {prom * 1000:5.1f} ms/cuadro ({1 / prom:4.1f} fps) | "
            f"{self.malla.num_triangulos} tri")
        return dt

    def ejecutar(self):
        self.raiz.mainloop()

# Proyecto final: visualizador de modelos 3D en Python

Visualizador de archivos `.obj` con el pipeline de renderizado escrito por software (numpy) y una interfaz en tkinter. No usa OpenGL, Open3D, MeshLib ni ninguna librería de graficación 3D. El modelo de prueba es una botella de agua modelada en Blender (`modelos/botella.obj`).

![Ventana del visualizador](capturas/ventana.png)

| Requisito del proyecto | Dónde |
|---|---|
| 1. Leer un `.obj` simple | `visualizador/cargador_obj.py` (v, vn, f, mtllib; triangula quads) |
| 2a. Espacio del objeto | `visualizador/pipeline/espacio_objeto.py` (matriz de modelo) |
| 2b. Espacio del mundo | `visualizador/pipeline/espacio_mundo.py` (matriz de vista, lookAt) |
| 2c. Espacio de la cámara | `visualizador/pipeline/espacio_camara.py` (proyección en perspectiva) |
| 2d. Espacio de recorte | `visualizador/pipeline/espacio_recorte.py` (recorte near, división perspectiva, viewport) |
| 3a. Wireframe | `visualizador/raster/lineas.py` (DDA) |
| 3b. Plano (Lambert) | `visualizador/iluminacion/lambert.py` |
| 3c. Gouraud | `visualizador/iluminacion/gouraud.py` |
| 3d. Phong | `visualizador/iluminacion/phong.py` |
| 3e. Blinn-Phong | `visualizador/iluminacion/blinn_phong.py` |
| 4. Animación 5 s a 24 fps en loop, tres ejes | `visualizador/animacion.py` |
| Controles de iluminación y animación | `visualizador/interfaz.py` (sin matemáticas del pipeline) |

Documentos del proyecto:

- [docs/JUSTIFICACION.md](docs/JUSTIFICACION.md): justificación de cada decisión de diseño e implementación.
- [docs/EXPLICACION.md](docs/EXPLICACION.md): cómo funciona el pipeline paso a paso, con las fórmulas.
- [docs/DIAGRAMA.md](docs/DIAGRAMA.md): diagramas de flujo (mermaid) del cuadro, la rasterización, la iluminación y la interfaz.
- [docs/PROMPTS.md](docs/PROMPTS.md): prompts usados para generar el proyecto.

## Cómo ejecutarlo

Requisitos: Python 3.10 o superior (probado con 3.12), numpy y Pillow. tkinter viene con Python.

```
git clone https://github.com/sergiocaballeroo/proyecto-final-visualizador-3d
cd proyecto-final-visualizador-3d
pip install -r requirements.txt
python main.py
```

Otras formas de usarlo:

```
python main.py otro_modelo.obj        # abre cualquier .obj simple (v, vn, f)
python pruebas/prueba_pipeline.py     # sin ventana: genera salida/*.png y mide ms por cuadro
```

## Controles de la interfaz

| Control | Efecto |
|---|---|
| Visualización (botones de opción) | Wireframe, Plano (Lambert), Gouraud, Phong, Blinn-Phong |
| Animación | Gira el modelo sobre X, Y y Z durante 5 s a 24 fps (120 cuadros) y repite |
| Superponer wireframe | Dibuja las aristas sobre el modelo sombreado |
| Reiniciar animación | Vuelve al cuadro 0 |
| Rotación manual X/Y/Z | Sliders activos cuando la animación está apagada |
| Resolución | Tamaño interno del framebuffer (360 a 600 px) |

La barra inferior muestra el modo, el cuadro actual, los milisegundos por cuadro y los fps reales.

## Cómo funciona, en corto

1. El `.obj` se lee a arreglos numpy; las caras de cuatro vértices se parten en triángulos (912 caras → 1728 triángulos).
2. Cada cuadro, la matriz de modelo (centrar, escalar, rotar) lleva el objeto al mundo, la matriz de vista lo lleva a la cámara y la de proyección al espacio de recorte. Las tres se multiplican y se aplican a los 866 vértices de una vez.
3. Se recorta contra el plano cercano (Sutherland-Hodgman), se divide entre w y se pasa a píxeles.
4. Un rasterizador por líneas de barrido calcula, con coordenadas baricéntricas, qué píxeles cubre cada triángulo. Un z-buffer decide qué queda al frente.
5. La iluminación es el modelo de Phong (ambiente + difuso + especular). Lo que cambia por modo es dónde se evalúa: por cara (Lambert), por vértice interpolando color (Gouraud) o por píxel interpolando la normal (Phong con vector reflejado, Blinn-Phong con vector medio).
6. La animación son 120 poses con vueltas enteras en cada eje; la interfaz elige el cuadro según el tiempo transcurrido para que el ciclo dure 5 s exactos.

## Estructura

```
main.py                       Punto de entrada: abre la ventana con el modelo
requirements.txt              numpy, Pillow
modelos/                      botella.obj y botella.mtl (exportados de Blender)
visualizador/
  cargador_obj.py             Lector de .obj y .mtl
  malla.py                    Estructura de la malla y del material
  pipeline/                   espacio_objeto, espacio_mundo, espacio_camara, espacio_recorte
  iluminacion/                luz (fórmula común), lambert, gouraud, phong, blinn_phong
  raster/                     framebuffer (color + z-buffer), lineas (DDA), triangulos (scanline)
  animacion.py                120 poses, 5 s a 24 fps, loop
  render.py                   Une las etapas para producir un cuadro
  interfaz.py                 Ventana tkinter y controles
pruebas/prueba_pipeline.py    Prueba sin ventana y medición de rendimiento
capturas/                     Imágenes de cada modo y de la ventana
docs/                         Justificación, explicación, diagramas y prompts
```

## Capturas

| Wireframe | Plano (Lambert) | Gouraud |
|---|---|---|
| ![Wireframe](capturas/wireframe.png) | ![Lambert](capturas/lambert.png) | ![Gouraud](capturas/gouraud.png) |

| Phong | Blinn-Phong |
|---|---|
| ![Phong](capturas/phong.png) | ![Blinn-Phong](capturas/blinn_phong.png) |

## Rendimiento

Medido con `pruebas/prueba_pipeline.py` a 480x480, promedio sobre el ciclo completo de 120 cuadros, en una laptop con Windows 11, Python 3.12 y numpy 2.1:

| Modo | ms por cuadro | fps |
|---|---|---|
| Wireframe | 14 | 73 |
| Plano (Lambert) | 27 | 36 |
| Gouraud | 27 | 37 |
| Phong | 40 | 25 |
| Blinn-Phong | 40 | 25 |

Para sostener 24 fps se necesitan menos de 41.7 ms por cuadro. Si una máquina no lo alcanza, basta con bajar la resolución en la interfaz.

## Autor

Sergio Jair Caballero Martínez. Computación Gráfica e Interacción Humano Computadora, Facultad de Ingeniería, UNAM. Diciembre de 2026.

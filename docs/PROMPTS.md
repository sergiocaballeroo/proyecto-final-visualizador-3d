# Prompts usados para generar el proyecto

Proyecto final. Visualizador de modelos 3D en Python.
Sergio Jair Caballero Martínez. 2026-12-02.

## Herramienta

El proyecto se generó con **Claude Code** (Anthropic), modelo Claude Fable 5.1, desde la terminal de Windows 11. Claude Code trabaja directamente sobre la carpeta del proyecto: busca archivos, crea y edita código, ejecuta pruebas, mide tiempos y publica en GitHub.

El trabajo se hizo en una sola sesión, por etapas. Cada etapa tiene su prompt; se ejecutan en orden y al final se obtiene el proyecto tal como está publicado. Las decisiones que cada prompt fija se explican en `JUSTIFICACION.md`.

## Etapa 1: localizar el modelo y planear

Se usó el modo de planeación de Claude Code (`/plan`) para que primero investigara y propusiera una estructura antes de escribir código.

```
Entre mis archivos ya había entregado un proyecto final en el cual modelamos una botella
con Blender, luego le aplicamos cosas. Necesito que busques el .obj pero esta vez me
ayudes a hacerlo en Python.
```

Resultado: encontró `botella.obj` y `botella.mtl` en Descargas, revisó su contenido (866 vértices, 912 caras, formato `v//vn`, material PlasticoBotella) y qué Python y librerías había instaladas (3.12 con numpy, Pillow y tkinter; sin pygame).

## Etapa 2: requisitos de la tarea

Se le pasó el enunciado completo para que el plan cubriera cada punto.

```
Esta vez con estas instrucciones:

Proyecto Final. Computación Gráfica e Interacción Humano-Computadora.
Se deberá implementar en Python un visualizador de modelos 3D.
El modelo 3D de prueba será una botella de agua de uso diario. El visualizador deberá
implementar lo siguiente:
1. Leer un archivo .obj "simple".
2. Implementar las etapas del pipeline de renderizado.
   a. Espacio del objeto
   b. Espacio del mundo
   c. Espacio de la cámara
   d. Espacio de recorte
3. Una vez establecidos todos los marcos de referencia, la visualización del objeto
   permitirá visualizarlo de las siguientes maneras:
   a. Visualización del wireframe.
   b. Visualización del modelo bajo iluminación Plano (Lambert).
   c. Visualización del modelo bajo iluminación y sombreado de Gouraud.
   d. Visualización del modelo bajo iluminación y sombreado de Phong.
   e. Visualización del modelo bajo iluminación y sombreado de Blinn Phong.
4. Definir una secuencia de posiciones de tal manera que se pueda apreciar una animación
   del modelo de 5 segundos a 24 fps, donde el modelo gire sobre sus tres ejes. Y que
   este se repita en loop.
Notas:
- La interfaz gráfica deberá contar con controles para activar o desactivar los
  diferentes tipos de iluminación, así como la animación.
- Cada una de las implementaciones de las transformadas de los diferentes espacios,
  modelos de iluminación y animación deberán estar implementados en archivos
  independientes y separados de la interfaz gráfica.
- El uso de librerías de graficación 3D como OpenGL, MeshLib, Open3D o similares no
  está permitido.
```

Resultado: un plan con la estructura de carpetas (`pipeline/`, `iluminacion/`, `raster/`, `animacion.py`, `interfaz.py`), la decisión de usar tkinter y numpy, y una meta de rendimiento (menos de 42 ms por cuadro para sostener 24 fps). Se aprobó el plan y se pidió crear el proyecto en el Escritorio, sin repositorio en ese momento.

## Etapa 3: implementación y optimización

Esta etapa la ejecutó Claude Code a partir del plan aprobado, sin prompts adicionales. Escribió los módulos en el orden del pipeline, probó cada uno con `pruebas/prueba_pipeline.py` y midió los tiempos. La primera versión tardaba entre 105 y 187 ms por cuadro; en varias iteraciones de perfilado llegó a 14 ms (wireframe), 27 ms (Lambert, Gouraud) y 40 ms (Phong, Blinn-Phong) a 480x480. Las optimizaciones están explicadas en `EXPLICACION.md`, sección 10.

Durante esta etapa se hizo una petición que cambió la forma de documentar:

```
Oye, pero sí me gustaría entender cómo lo hiciste.
```

Resultado: comentarios explicativos en cada archivo y el documento `EXPLICACION.md`, que recorre el pipeline paso a paso.

## Etapa 4: explicación del código y del algoritmo

```
O sea todo el código, quiero que me ayudes a explicarlo. Ábrelo en Visual Studio Code
para verlo por favor.
```

```
A nivel algoritmo, ¿cómo funciona esto?
```

Resultado: explicación archivo por archivo con el proyecto abierto en VS Code, y una explicación del algoritmo (matrices homogéneas, lookAt, proyección, Sutherland-Hodgman, baricéntricas, scanline, z-buffer, modelo de Phong y sus cuatro variantes, animación por tiempo).

## Etapa 5: diagrama de flujo

```
Me gustaría que hagas un diagrama de flujo de esto.
```

Resultado: `DIAGRAMA.md` con cuatro diagramas en mermaid (flujo de un cuadro, rasterización, iluminación por modo y bucle de la interfaz).

## Etapa 6: repositorio y documentación

```
¿Puedes poner público el repo e ir haciendo la documentación similar a como lo hicimos
para el examen 1?
```

Resultado: `README.md`, `docs/JUSTIFICACION.md` y este archivo, con el mismo formato que el examen 1, y publicación del repositorio público en GitHub.

## Cómo seguir

Si se hace un cambio posterior, el prompt correspondiente se anexa al final de este archivo con su resultado, y si cambia el rendimiento se vuelve a correr `python pruebas/prueba_pipeline.py` para actualizar la tabla del README.

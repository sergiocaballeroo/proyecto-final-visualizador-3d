# Diagramas de flujo del visualizador

Los diagramas estan en mermaid: GitHub, VS Code (con la extension Markdown Preview Mermaid) y muchos editores los renderizan.

## 1. Flujo de un cuadro (pipeline completo)

```mermaid
flowchart TD
  A([Inicio del cuadro]) --> B["Limpiar framebuffer<br/>color = fondo, z = infinito<br/><i>framebuffer.py</i>"]
  B --> C["Pose del cuadro<br/>rx, ry, rz = 2π · vueltas · t,  t = i/120<br/><i>animacion.py</i>"]
  C --> D["Espacio del objeto → mundo<br/>M = T · Rz · Ry · Rx · S · T(−centro)<br/><i>pipeline/espacio_objeto.py</i>"]
  D --> E["Mundo → cámara<br/>V = lookAt(ojo, objetivo, arriba)<br/><i>pipeline/espacio_mundo.py</i>"]
  E --> F["Cámara → recorte<br/>P = perspectiva(fov, aspecto, near, far)<br/>p_clip = P · V · M · p_obj<br/><i>pipeline/espacio_camara.py</i>"]
  F --> G{Modo}
  G -->|Wireframe| W["Aristas únicas → ÷w → viewport<br/>DDA vectorizado<br/><i>raster/lineas.py</i>"]
  G -->|Sombreado| H["Atributos por vértice según modo<br/>Plano: color por cara<br/>Gouraud: color por vértice<br/>Phong / Blinn: normal + posición"]
  H --> I["Recorte near (Sutherland-Hodgman)<br/>÷w → NDC → viewport en píxeles<br/><i>pipeline/espacio_recorte.py</i>"]
  I --> J["Rasterizar triángulos<br/>scanline + z-buffer<br/><i>raster/triangulos.py</i>"]
  J --> K["Sombrear solo píxeles ganadores<br/><i>iluminacion/luz.py</i>"]
  K --> L{¿Superponer wireframe?}
  L -->|Sí| W
  L -->|No| M
  W --> M([Mostrar framebuffer en tkinter])
```

## 2. Rasterización de un lote de triángulos (`raster/triangulos.py`)

```mermaid
flowchart TD
  A["Triángulos en píxeles: T × 3 vértices × (sx, sy, z)"] --> B["Área con signo de cada triángulo"]
  B --> C{"¿área < 0?<br/>(cara frontal)"}
  C -->|No| X["Descartar: cara trasera<br/>(backface culling)"]
  C -->|Sí| D["Coeficientes de arista<br/>l_i(x, y) = A_i·x + B_i·y + C_i"]
  D --> E{"¿Más alto<br/>que ancho?"}
  E -->|Sí| F["Intercambiar x ↔ y<br/>barrer por columnas"]
  E -->|No| G["Barrer por filas"]
  F --> H
  G --> H["Agrupar por número de líneas<br/>(4, 8, 16, …, 4096)"]
  H --> I["Por cada línea y arista:<br/>val = B·y + C<br/>A > 0 ⇒ x ≥ −val/A (cota inferior)<br/>A < 0 ⇒ x ≤ −val/A (cota superior)"]
  I --> J["x_inicio = máx. cotas inferiores<br/>x_fin = mín. cotas superiores"]
  J --> K["Expandir cada línea a sus píxeles<br/>(repeat + cumsum, sin bucles)"]
  K --> L["Baricéntricas en el centro del píxel<br/>z = l0·z0 + l1·z1 + l2·z2"]
  L --> M["Z-test con np.minimum.at<br/>gana si z == zbuf[píxel]"]
  M --> N["Interpolar atributos de los ganadores<br/>a = l0·a0 + l1·a1 + l2·a2"]
  N --> O["Sombreador → color (F × 3)"]
  O --> P["Escribir color en el framebuffer"]
```

## 3. Iluminación: misma fórmula, cuatro modos

```mermaid
flowchart TD
  F["Modelo de Phong (<i>iluminacion/luz.py</i>)<br/>I = Ka·Ia + Kd·Id·máx(N·L, 0) + Ks·Is·spec^n"]
  F --> A{Modo}
  A -->|"Plano (Lambert)"| B["Se evalúa 1 vez por triángulo<br/>N = normal de la cara, P = centro<br/>sin término especular<br/>el rasterizador no interpola nada<br/><i>lambert.py</i>"]
  A -->|Gouraud| C["Se evalúa 1 vez por vértice<br/>N = normal del vértice<br/>el rasterizador interpola el COLOR<br/><i>gouraud.py</i>"]
  A -->|Phong| D["Se evalúa 1 vez por píxel<br/>el rasterizador interpola N y P<br/>N se renormaliza<br/>spec = R·V,  R = 2(N·L)N − L<br/><i>phong.py</i>"]
  A -->|Blinn-Phong| E["Se evalúa 1 vez por píxel<br/>el rasterizador interpola N y P<br/>spec = N·H,  H = norm(L + V)<br/><i>blinn_phong.py</i>"]
```

## 4. Bucle de la interfaz (`interfaz.py`)

```mermaid
flowchart TD
  A([tick]) --> B{¿Animación activa?}
  B -->|Sí| C["cuadro = ⌊segundos · 24⌋ mod 120<br/>pose = animacion.pose(cuadro)"]
  B -->|No| D["pose = sliders X, Y, Z"]
  C --> E["renderizador.renderizar(pose, modo, wire)"]
  D --> E
  E --> F["PhotoImage.paste(framebuffer)<br/>actualizar barra de estado (ms, fps)"]
  F --> G["Programar siguiente tick<br/>espera = 42 ms − tiempo de render"]
  G --> A
```

# Como funciona el visualizador, paso a paso

Este documento explica el proyecto en el orden en que viaja un cuadro: del
archivo `.obj` a los pixeles de la ventana. Cada seccion dice que hace el
archivo, por que esta ahi y que formula usa.

## Idea general

Una tarjeta grafica dibuja un modelo 3D con una cadena de pasos llamada
pipeline. Aqui esa cadena esta escrita a mano con numpy:

```
.obj -> Malla -> [modelo] -> mundo -> [vista] -> camara -> [proyeccion] -> recorte
     -> [recorte near + division + viewport] -> pixeles -> [rasterizador + sombreador] -> imagen
```

Los corchetes son transformaciones; cada una vive en su propio archivo dentro
de `visualizador/pipeline/`. La imagen final es un arreglo numpy de
480x480x3 bytes (el *framebuffer*) que tkinter muestra tal cual.

Las posiciones se manejan en coordenadas homogeneas: un punto (x, y, z) se
guarda como (x, y, z, 1) para que traslacion, rotacion, escala y proyeccion
sean todas una multiplicacion por una matriz 4x4 y se puedan encadenar
multiplicando matrices.

## 1. Lectura del `.obj` (`cargador_obj.py`, `malla.py`)

Un `.obj` es texto con lineas:

- `v x y z`: posicion de un vertice.
- `vn x y z`: una normal (vector perpendicular a la superficie, unitario).
- `f a//n b//n c//n [d//n]`: una cara. Cada token es `indice_vertice//indice_normal`, con indices que empiezan en 1.
- `mtllib`/`usemtl`: material. El `.mtl` trae Ka, Kd, Ks y Ns que se usan en la iluminacion.

La botella tiene 866 vertices, 818 normales y 912 caras (816 de ellas son
cuadrilateros). Como el rasterizador solo entiende triangulos, cada cara de n
vertices se parte en abanico: (0,1,2), (0,2,3), ... Resultado: 1728 triangulos.
Todo termina en arreglos numpy: `vertices (N,3)`, `normales (M,3)`,
`caras (T,3)` y `caras_normales (T,3)`.

## 2. Espacio del objeto (`pipeline/espacio_objeto.py`)

Las coordenadas del `.obj` estan en el sistema propio del modelo (la botella
mide 0.08 x 0.24 x 0.08 "metros" con la base en y = 0). La **matriz de modelo**
lleva esas coordenadas al mundo:

```
M = T(traslacion) * Rz * Ry * Rx * S(escala) * T(-centro)
```

Se lee de derecha a izquierda: primero se resta el centro de la caja envolvente
para que el modelo gire sobre si mismo, luego se escala (la botella se agranda
para que su lado mayor mida 2 unidades), se rota en X, Y y Z y por ultimo se
traslada. Las rotaciones son las matrices clasicas con seno y coseno.

Las normales no se transforman con M sino con la **inversa transpuesta** de su
parte 3x3 (`transformar_normales`). Con escalas uniformes da lo mismo, pero es
la forma correcta en general: si no, una escala no uniforme deformaria las
normales y la iluminacion saldria mal.

## 3. Espacio del mundo a camara (`pipeline/espacio_mundo.py`)

La **matriz de vista** (lookAt) mueve todo el mundo para que la camara quede en
el origen mirando hacia -Z con +Y arriba. Se construye con tres vectores
unitarios: `f` (hacia donde mira), `r = f x arriba` (derecha) y `u = r x f`
(arriba real). La matriz tiene esos vectores como filas y una traslacion de
`-ojo`. La camara del proyecto esta en (0, 0, 3.2) mirando al origen.

A partir de aqui todas las cuentas de iluminacion se hacen en este espacio
porque el observador esta en (0,0,0), lo que simplifica el vector "hacia el
ojo": V = -P.

## 4. Espacio de camara a recorte (`pipeline/espacio_camara.py`)

La **matriz de proyeccion en perspectiva** (misma forma que la de OpenGL)
convierte la piramide de vision (fov 45 grados, near 0.1, far 100) en un cubo.
Lo importante: deja la profundidad en `w`. Un punto (x, y, z, w) en este
espacio de recorte todavia no esta dividido; esa division es lo que produce
la perspectiva (lo lejano se ve pequeno).

## 5. Espacio de recorte a pixeles (`pipeline/espacio_recorte.py`)

Tres cosas pasan aqui:

1. **Recorte contra el plano near.** Un vertice con `w <= 0` esta detras de la
   camara y al dividir entre `w` explotaria. Los triangulos totalmente detras
   se descartan; los que cruzan el plano se recortan con Sutherland-Hodgman
   (se recorre cada arista y se insertan los puntos de corte), lo que puede
   dejar un cuadrilatero que se vuelve a triangular. Los atributos de los
   vertices se interpolan en el corte. La funcion devuelve ademas `origen`, el
   indice del triangulo original de cada pieza, para que el sombreado plano
   sepa de que cara viene.
2. **Division perspectiva:** (x/w, y/w, z/w). El resultado son coordenadas
   normalizadas de dispositivo (NDC) en [-1, 1].
3. **Viewport:** de NDC a pixeles. `sx = (x+1)/2 * ancho`,
   `sy = (1-y)/2 * alto` (la y se invierte porque en una imagen la fila 0 es
   la de arriba). `z` se conserva para el z-buffer.

El recorte contra los planos laterales no se hace geometricamente: el
rasterizador acota cada triangulo a los limites de la pantalla, que para
visualizar es equivalente y mas barato.

## 6. Rasterizacion (`raster/triangulos.py`, `raster/framebuffer.py`)

Rasterizar es decidir que pixeles cubre cada triangulo y con que profundidad.

**Coordenadas baricentricas.** Para un triangulo con vertices P0, P1, P2 y un
punto P, existen tres numeros (l0, l1, l2) con l0 + l1 + l2 = 1 tales que
`P = l0*P0 + l1*P1 + l2*P2`. Cada `l_i` es el area del subtriangulo opuesto al
vertice i dividida entre el area total. El punto esta dentro si las tres son
mayores o iguales a cero. Ademas sirven para interpolar cualquier cosa
definida en los vertices (profundidad, color, normal) con la misma formula.

Como `l_i` es lineal en (x, y), se escribe como `l_i(x, y) = A_i x + B_i y + C_i`
con coeficientes calculados una vez por triangulo (`coeficientes_arista`).

**Lineas de barrido (scanline).** Para cada fila de pixeles que cruza el
triangulo se despeja x en las tres desigualdades `l_i(x, y) >= 0`: cada arista
da una cota inferior o superior, y el intervalo [x_inicio, x_fin] que queda
son exactamente los pixeles interiores de esa fila. Asi no se recorre el
rectangulo envolvente completo. Como la botella tiene muchos triangulos altos
y delgados, cada triangulo se barre por su eje mas corto (si es mas alto que
ancho, se intercambian x e y y se barre por columnas).

**Z-buffer.** El framebuffer tiene, ademas del color, un arreglo de
profundidad inicializado en infinito. Para cada fragmento (pixel candidato)
se interpola `z = l0*z0 + l1*z1 + l2*z2`; el fragmento gana el pixel solo si
su z es menor que la guardada. Esto resuelve que las caras de atras no se
dibujen encima de las de adelante, sin importar el orden de los triangulos.
Antes del z-buffer se descartan ademas las caras traseras (*backface
culling*): si los vertices quedan en sentido horario en pantalla, el
triangulo esta mirando al otro lado.

**Vectorizacion.** Python puro seria demasiado lento para 1728 triangulos a
24 fps. La estrategia es nunca iterar triangulo por triangulo ni pixel por
pixel: los triangulos se agrupan por numero de lineas de barrido (potencias
de 2) y cada grupo se procesa como un arreglo (3 aristas, lineas,
triangulos). Los fragmentos de todos los grupos se juntan, el z-test se hace
una sola vez con `np.minimum.at` y solo los pixeles ganadores se sombrean.
Un detalle que importo mucho: numpy es lento al hacer broadcasting sobre un
eje de tamano 3 (por ejemplo (P,3) * (P,1)), asi que la iluminacion y la
interpolacion trabajan con x, y, z como arreglos separados.

**Wireframe** (`raster/lineas.py`). Las aristas unicas de la malla se proyectan
y se dibujan con DDA: para una linea con `N = max(|dx|, |dy|) + 1` pasos, x e y
avanzan `dx/N` y `dy/N` por paso y se redondean al pixel. Esta hecho para todas
las aristas a la vez con una rejilla (aristas, N_max). Cuando el wireframe se
superpone al modelo sombreado, las lineas respetan el z-buffer con un pequeno
sesgo para que ganen a la cara sobre la que estan.

## 7. Iluminacion (`iluminacion/`)

Todos los modos usan el **modelo de Phong** (no confundir con el *sombreado*
de Phong), evaluado en `luz.py`:

```
I = Ka*Ia + Kd*Id*max(N.L, 0) + Ks*Is*especular
```

- `N`: normal unitaria en el punto. `L`: direccion del punto a la luz.
  `V`: direccion del punto al observador (en camara es `-P` normalizado).
- Ambiente `Ka*Ia`: luz base para que nada quede negro.
- Difuso `Kd*Id*max(N.L,0)`: ley de Lambert, la superficie se ve mas clara
  cuanto mas de frente recibe la luz.
- Especular: el brillo. Phong usa el vector reflejado `R = 2(N.L)N - L` y
  `max(R.V,0)^n`; Blinn-Phong usa el vector medio `H = (L+V)/|L+V|` y
  `max(N.H,0)^n`. `n` es el exponente de brillo (Ns = 250 en el `.mtl`,
  por eso el reflejo es pequeno y nitido, como plastico).

Ka, Kd, Ks y Ns salen del `.mtl`; la luz es puntual, blanca, en (0.4, 0.5, 0.6)
en espacio de camara (arriba a la derecha del observador). El color base de
la botella es un azul claro que multiplica a Ka y Kd.

Lo que cambia entre modos es **donde** se evalua la formula y **que** se
interpola:

| Modo | Donde se calcula la luz | Que interpola el rasterizador | Aspecto |
|---|---|---|---|
| Plano / Lambert (`lambert.py`) | Una vez por triangulo, con la normal de la cara y su centro, solo ambiente + difuso | Nada: color constante | Se ven las facetas |
| Gouraud (`gouraud.py`) | Una vez por vertice, con la normal del vertice (modelo completo) | El color | Suave, pero el brillo se difumina o se pierde entre vertices |
| Phong (`phong.py`) | Una vez por pixel | La normal y la posicion; la normal se renormaliza por pixel | Brillo nitido y correcto |
| Blinn-Phong (`blinn_phong.py`) | Una vez por pixel | Igual que Phong | Brillo un poco mas amplio, y mas barato de calcular |

En el codigo esto se refleja en el "sombreador": una funcion que el
rasterizador llama con los atributos ya interpolados de los pixeles
ganadores. Para Lambert ignora los atributos y devuelve el color de la cara;
para Gouraud devuelve el atributo tal cual (ya es color); para Phong y Blinn
recibe normal + posicion y llama a `iluminar`.

## 8. Animacion (`animacion.py`)

Una animacion de 5 s a 24 fps son 120 poses. El cuadro `i` tiene
`t = i / 120` y rota `2*pi*vueltas_eje*t` en cada eje. Cada eje da un numero
entero de vueltas por ciclo (X: 1, Y: 2, Z: 1), de modo que el cuadro 120
coincide con el 0 y el loop no salta. La interfaz no cuenta cuadros: pregunta
que cuadro corresponde al tiempo transcurrido (`cuadro_por_tiempo`), asi el
ciclo dura exactamente 5 s aunque una maquina lenta se salte algun cuadro.

## 9. Orquestacion e interfaz (`render.py`, `interfaz.py`, `main.py`)

`render.py` es el unico que conoce todas las etapas: dado un angulo de
rotacion y un modo, arma la matriz de modelo, la multiplica con la de vista,
transforma vertices y normales, proyecta, recorta, prepara los atributos del
modo elegido y rasteriza. Devuelve el framebuffer.

`interfaz.py` solo construye la ventana tkinter (radios de modo, checks de
animacion y wireframe, sliders, resolucion), llama a `renderizar` y pega el
resultado en una `PhotoImage` reutilizable. No contiene ninguna matematica del
pipeline ni de iluminacion, como pide la tarea.

## 10. Rendimiento, por que esta asi

El objetivo era 24 fps (41.7 ms por cuadro) con 1728 triangulos a 480x480 sin
ninguna libreria 3D. Las decisiones que lo hicieron posible, en orden de
impacto:

1. Procesar lotes de triangulos como arreglos numpy en vez de bucles Python.
2. Barrer por lineas en lugar de evaluar todo el rectangulo envolvente, y
   elegir el eje corto de cada triangulo.
3. Resolver el z-buffer una vez por cuadro y sombrear solo los pixeles que
   ganaron (en vez de sombrear fragmentos que luego quedan tapados).
4. Trabajar con componentes x, y, z separadas en float32 para evitar el
   broadcasting lento sobre ejes de tamano 3.
5. En la interfaz, mostrar el framebuffer a tamano nativo y reutilizar la
   `PhotoImage` (escalar y recrearla costaba 20 ms por cuadro).

Con eso, Phong y Blinn-Phong quedan en unos 40 ms por cuadro en la prueba sin
ventana y entre 30 y 38 ms dentro de la ventana; los demas modos bastante por
debajo.

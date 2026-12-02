# Justificación de las decisiones de diseño e implementación

Proyecto final. Visualizador de modelos 3D en Python.
Sergio Jair Caballero Martínez. 2026-12-02.

Para cada decisión explico qué hice y por qué lo hice así. Al final están las limitaciones.

## 1. Decisiones generales

### 1.1 Todo el pipeline está escrito a mano con numpy, sin librerías 3D

El proyecto no usa OpenGL, Open3D, MeshLib ni nada parecido. Las únicas librerías son numpy (para las operaciones con matrices y arreglos), Pillow (solo para convertir el arreglo de píxeles en una imagen que tkinter pueda mostrar) y tkinter (la ventana). Las transformaciones, el recorte, la rasterización, el z-buffer y la iluminación están en archivos del proyecto.

Lo hice así porque es lo que pide la tarea: implementar las etapas del pipeline, no usarlas ya hechas. numpy no es una librería de graficación; es una calculadora de arreglos, y la usé para que las operaciones con miles de vértices y píxeles corran en C y no en bucles de Python.

### 1.2 La interfaz es tkinter

Elegí tkinter porque viene incluido con Python, así el proyecto se ejecuta con `python main.py` sin instalar nada más que numpy y Pillow. Consideré pygame, pero no estaba instalado y además dibuja con su propio motor; con tkinter queda claro que la imagen la produje yo píxel por píxel y la ventana solo la muestra.

### 1.3 El modelo de prueba es mi botella de Blender

Es la misma botella que modelé para el proyecto anterior, exportada a `.obj`. Tiene 866 vértices, 818 normales y 912 caras, de las cuales 816 son cuadriláteros. No tiene coordenadas de textura, lo cual está bien porque la tarea no pide texturas.

### 1.4 Cada etapa está en su propio archivo, separada de la interfaz

La estructura es `pipeline/` con un archivo por espacio (objeto, mundo, cámara, recorte), `iluminacion/` con un archivo por modelo (Lambert, Gouraud, Phong, Blinn-Phong) más uno con la fórmula común, `raster/` con el framebuffer, las líneas y los triángulos, y `animacion.py`. El archivo `render.py` une todo y `interfaz.py` solo tiene la ventana.

Lo hice así porque la tarea lo pide explícitamente, y porque me sirvió para probar cada pieza por separado: `pruebas/prueba_pipeline.py` renderiza sin ventana y mide el tiempo de cada modo.

## 2. Decisiones del pipeline

### 2.1 Coordenadas homogéneas y matrices 4x4

Cada vértice se maneja como (x, y, z, 1). Así la traslación, la rotación, la escala y la proyección son todas matrices 4x4 y se pueden multiplicar entre sí. La cadena completa objeto → mundo → cámara → recorte es un solo producto de matrices que se aplica a los 866 vértices de una vez.

### 2.2 El modelo se centra y se escala automáticamente

Antes de rotar, resto el centro de la caja envolvente y escalo el modelo para que su lado mayor mida 2 unidades. Lo hice así para que la botella gire sobre su propio centro (si no, giraría alrededor de su base, que está en y = 0 en el archivo) y para que cualquier `.obj` que se abra se vea del mismo tamaño en pantalla sin ajustar la cámara.

### 2.3 Cámara fija con lookAt y proyección en perspectiva

La cámara está en (0, 0, 3.2) mirando al origen, con un campo de visión de 45 grados. Usé la matriz de perspectiva con la misma forma que la de OpenGL porque es la estándar y es fácil de verificar contra la bibliografía. La cámara no se mueve porque la tarea pide que gire el modelo, no la cámara; la animación y los sliders cambian la matriz de modelo.

### 2.4 Recorte: contra el plano cercano sí, contra los laterales no

Implementé el recorte contra el plano cercano con Sutherland-Hodgman porque es el único indispensable: un vértice detrás de la cámara tiene w negativo y al dividir produce coordenadas sin sentido. Contra los planos laterales no recorto geométricamente; el rasterizador acota cada triángulo a los límites de la pantalla, que para visualizar da el mismo resultado y es más barato.

## 3. Decisiones de rasterización

### 3.1 Coordenadas baricéntricas

Para saber qué píxeles cubre un triángulo y para interpolar la profundidad, el color o la normal uso coordenadas baricéntricas. Un punto está dentro del triángulo si sus tres pesos son positivos, y cualquier dato definido en los vértices se interpola con esos mismos pesos. Es una sola idea que resuelve dos problemas.

### 3.2 Barrido por líneas en lugar de rectángulo envolvente

Mi primera versión evaluaba las baricéntricas en todo el rectángulo que envuelve al triángulo. Era lenta porque la botella tiene cientos de triángulos muy altos y delgados que desperdician casi todo su rectángulo. Cambié a un barrido por líneas: para cada fila despejo en qué píxel entra y en qué píxel sale el triángulo, y genero solo esos. Además cada triángulo se barre por su eje más corto (por columnas si es más alto que ancho), lo que reduce todavía más el trabajo.

### 3.3 Z-buffer en vez de ordenar triángulos

Guardo por cada píxel la profundidad más cercana que se ha dibujado y solo pinto un fragmento si está más cerca. Lo elegí porque no depende del orden de los triángulos y funciona aunque se intersequen, a diferencia del algoritmo del pintor. Antes del z-buffer descarto las caras que miran hacia atrás, que son la mitad.

### 3.4 Wireframe con DDA

Las aristas se dibujan con el algoritmo DDA: se dan tantos pasos como píxeles tiene la arista en su eje más largo y se redondea cada posición. Lo hice vectorizado para todas las aristas a la vez. Cuando el wireframe se superpone al modelo sombreado, las líneas respetan el z-buffer con un sesgo pequeño para que no las tape la cara sobre la que están.

### 3.5 Nada se recorre en bucles de Python

En ningún momento hay un `for` por triángulo ni por píxel. Los triángulos se agrupan por número de líneas de barrido y cada grupo se procesa como un arreglo completo; los píxeles candidatos de todo el cuadro se juntan, el z-test se hace una sola vez y solo los píxeles que ganaron se sombrean. Esta decisión es la que hace la diferencia entre 190 milisegundos por cuadro (mi primera versión) y 27.

### 3.6 Los vectores se manejan como x, y, z separados

Descubrí midiendo que numpy es muy lento cuando multiplica un arreglo de forma (P, 3) por uno de forma (P, 1): tarda 25 veces más que sumar dos arreglos del mismo tamaño, porque su bucle interno es de solo tres elementos. Por eso la iluminación y la interpolación trabajan con tres arreglos separados para x, y y z. No es lo más elegante de leer, pero está explicado en los comentarios y fue necesario para llegar a 24 fps.

## 4. Decisiones de iluminación

### 4.1 Una sola fórmula para los cuatro modos

El modelo de iluminación (ambiente + difuso + especular) está una sola vez en `luz.py`. Lambert, Gouraud, Phong y Blinn-Phong no repiten la fórmula: lo que cambia es dónde se evalúa (por cara, por vértice o por píxel) y qué interpola el rasterizador (nada, el color, o la normal y la posición). Lo hice así para que la comparación entre modos sea justa, porque la única diferencia es la que la teoría dice que debe ser.

### 4.2 Los coeficientes del material salen del archivo .mtl

Ka, Kd, Ks y el exponente de brillo (Ns = 250) se leen del `.mtl` que exportó Blender. Con ese exponente el reflejo es pequeño y nítido, como en un plástico. El color base azul claro lo fijé yo porque el `.mtl` solo trae un gris; se multiplica por Ka y Kd.

### 4.3 Luz puntual fija respecto a la cámara

La luz está en (0.4, 0.5, 0.6) en el espacio de la cámara, es decir, arriba y a la derecha del observador, y no gira con el modelo. Lo hice así para que al girar la botella se vea cómo el brillo recorre la superficie, que es justamente lo que permite distinguir Gouraud de Phong.

### 4.4 Sin brillo especular en las zonas sin luz difusa

Si la superficie no recibe luz difusa (N·L menor o igual que cero), el término especular se fuerza a cero. Sin esto aparecen brillos en la cara oculta de la botella, que es un error conocido de implementar Phong al pie de la letra.

## 5. Animación

### 5.1 120 poses con vueltas enteras

Cinco segundos a 24 cuadros por segundo son 120 cuadros. Cada eje gira un número entero de vueltas por ciclo (X una, Y dos, Z una) para que el cuadro 120 sea idéntico al cuadro 0 y el loop no tenga salto.

### 5.2 El cuadro se calcula a partir del tiempo, no de un contador

La ventana no cuenta cuadros: pregunta qué cuadro corresponde al tiempo transcurrido desde que empezó la animación. Así el ciclo dura exactamente 5 segundos aunque la computadora sea lenta; si un cuadro tarda más de lo debido se salta al siguiente en lugar de atrasar toda la animación.

## 6. Interfaz

### 6.1 Radios para el modo, casillas para animación y wireframe superpuesto

Los cinco modos van en botones de opción porque son excluyentes entre sí. La animación y el wireframe superpuesto van en casillas porque se activan y desactivan de forma independiente. Agregué sliders de rotación manual (activos solo con la animación apagada) para poder detener la botella en la pose que uno quiera y comparar los modos con calma.

### 6.2 Barra de estado con cuadro y fps reales

Abajo se muestra el modo, el cuadro actual sobre 120, los milisegundos por cuadro y los fps. Lo puse para poder demostrar que la animación corre a 24 fps y no solo afirmarlo.

### 6.3 Selector de resolución

El framebuffer se puede cambiar entre 360 y 600 píxeles. En mi laptop 480 alcanza 24 fps en todos los modos; si otra máquina no lo logra, basta con bajar a 420 o 360 sin tocar código.

### 6.4 La imagen se muestra a tamaño natural y se reutiliza

Medí que escalar la imagen a 600 píxeles y crear una imagen de tkinter nueva en cada cuadro costaba 20 milisegundos, la mitad del presupuesto. Ahora el framebuffer se muestra a su tamaño natural y se pega sobre la misma imagen de tkinter cada cuadro.

## 7. Limitaciones

- La interpolación de atributos es lineal en pantalla, no corregida por perspectiva. Con la cámara a esta distancia la diferencia no se nota, pero con un objeto muy cerca las normales interpoladas se desviarían un poco.
- Solo se recorta geométricamente contra el plano cercano; el recorte lateral se hace acotando a la pantalla.
- No hay texturas ni sombras proyectadas; la tarea no las pide y el `.obj` no tiene coordenadas de textura.
- El rendimiento depende de la máquina. Los tiempos reportados son de una laptop con Windows 11; en una máquina más lenta hay que bajar la resolución.
- El lector de `.obj` es "simple", como pide la tarea: lee v, vn, f y el material, e ignora texturas, grupos y curvas.

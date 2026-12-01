# Práctica 2 — Ingesta, calibración y procesamiento de imágenes con ROS 2

Paquete de ROS 2 Jazzy (`practica_2`) que:

1. Publica las imágenes de una cámara USB con `usb_cam` y las muestra con `rqt_image_view`.
2. Se suscribe a ese topic y guarda en disco **10 imágenes distintas entre sí**.
3. Calibra la cámara con `camera_calibration` y un tablero de ajedrez.
4. Aplica la calibración a cada fotograma con OpenCV (`cv_bridge` + `cv2.undistort`) y publica la imagen corregida.

**Autores:** Hugo Rey y Xabier Urrutia

---

## Resultado

A la izquierda, la imagen original de la cámara (`/usb_cam/image_raw`). A la derecha, la imagen corregida con la calibración (`/usb_cam/image_corregida`): los bordes del folio, curvados por la distorsión de la lente, salen rectos.

![Imagen original y corregida](resultados/resultado.jpeg)

El proceso completo está documentado en [`resultados/Video proceso.pdf`](resultados/Video%20proceso.pdf).

---

## Requisitos

- Entorno Docker de la asignatura (ROS 2 Jazzy + VS Code), en el contenedor de laboratorio, que es el que tiene acceso a la cámara
- Paquetes de ROS 2: `usb_cam`, `rqt_image_view`, `camera_calibration`, `cv_bridge`
- Python: `python3-opencv`, `python3-yaml`, `numpy`
- Una cámara USB y un tablero de ajedrez impreso

Para arrancar el entorno:

```bash
./lab.sh iniciar --lab        # Linux
lab.bat iniciar --lab         # Windows
```

---

## Estructura del repositorio

```
ros2_practica_2/
├── practica_2/                        # Paquete de ROS 2
│   ├── practica_2/
│   │   ├── __init__.py
│   │   ├── recolector_imagenes.py     # Nodo que captura 10 imágenes distintas
│   │   ├── detector_cambios.py        # Decide si dos imágenes son distintas
│   │   ├── guardado_imagenes.py       # Escribe las imágenes en disco
│   │   └── aplicador_calibracion.py   # Nodo que corrige la distorsión
│   ├── launch/
│   │   └── camara.launch.py           # usb_cam + rqt_image_view
│   ├── config/
│   │   └── calibracion_camara.yaml    # Calibración obtenida (tarea 3)
│   ├── imagenes/                      # Las 10 imágenes capturadas (tarea 2)
│   ├── resource/practica_2
│   ├── package.xml
│   ├── setup.py
│   └── setup.cfg
├── resultados/
│   ├── resultado.jpeg                 # Imagen original frente a corregida
│   └── Video proceso.pdf              # Proceso completo de la práctica
└── README.md
```

---

## Instalación y compilación

Dentro del contenedor, con el repositorio en `~/ros_workspace/src/ros2_practica_2`:

```bash
# Permisos de la cámara (solo la primera vez; después hay que salir y volver a entrar)
sudo usermod -aG video laboratorio

cd ~/ros_workspace
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install --packages-select practica_2
source install/setup.bash
```

En cada terminal nueva hay que repetir `source ~/ros_workspace/install/setup.bash`.

> Los nodos `recolector_imagenes` y `aplicador_calibracion` usan rutas relativas (`imagenes/` y `config/`), así que hay que lanzarlos desde la carpeta del paquete:
>
> ```bash
> cd ~/ros_workspace/src/ros2_practica_2/practica_2
> ```

---

## Uso

### 1. Publicar las imágenes de la cámara

```bash
ros2 launch practica_2 camara.launch.py
```

Arranca `usb_cam` en el namespace `usb_cam`, que publica en `/usb_cam/image_raw`, y abre `rqt_image_view` sobre ese topic. La cámara se configura a 640×480 y 30 fps en formato **MJPEG** (`mjpeg2rgb`): en YUYV, sin comprimir, los fotogramas llegan incompletos si el ancho de banda USB es limitado y la imagen sale verde o cortada.

Para comprobar que funciona:

```bash
ros2 topic hz /usb_cam/image_raw
rqt_graph
```

### 2. Capturar 10 imágenes distintas

Con la cámara ya publicando, en otra terminal y desde la carpeta del paquete:

```bash
cd ~/ros_workspace/src/ros2_practica_2/practica_2
ros2 run practica_2 recolector_imagenes
```

Se abre una ventana con la imagen de la cámara. Cada vez que pulsas la **barra espaciadora** (con la ventana seleccionada), el nodo guarda el fotograma actual en `imagenes/imagen_00.png … imagen_09.png`. Cuando completa las 10, se cierra solo. Si ya existen imágenes, se sobrescriben.

**Cómo se asegura de que las imágenes son distintas** (`DetectorCambios`):

1. Cada fotograma se pasa a escala de grises y se le aplica un desenfoque gaussiano (núcleo 21×21) para eliminar el ruido del sensor.
2. Se calcula la diferencia absoluta con la última imagen guardada y se umbraliza: un píxel cuenta como cambiado si difiere más de **25** niveles.
3. La imagen solo se guarda si ha cambiado más del **15 %** de los píxeles. Si no, el nodo avisa de que es demasiado parecida y no la guarda: cambia la escena y vuelve a pulsar.

Estos valores son constantes con nombre al principio de `detector_cambios.py`.

### 3. Calibrar la cámara

> La calibración ya está hecha y guardada en `config/calibracion_camara.yaml`. Para probar la tarea 4 puedes saltarte este paso. Si recalibras, se sobrescribe el fichero del repositorio.

Cierra antes la ventana de `rqt_image_view`, porque tapa el calibrador. Ajusta `--size` (esquinas interiores, 8×6 en un tablero de 9×7 casillas) y `--square` (lado de la casilla en metros) a tu tablero:

```bash
ros2 run camera_calibration cameracalibrator --size 8x6 --square 0.025 \
  --no-service-check --ros-args -r image:=/usb_cam/image_raw
```

`--no-service-check` evita el error `no camera service available`, ya que el resultado se guarda a mano en lugar de enviarlo a la cámara.

Mueve el tablero por toda la imagen (esquinas, bordes y centro), cerca y lejos, e inclinado, hasta que X, Y, Size y Skew estén en verde. Pulsa **CALIBRATE** y después **SAVE**. **No pulses COMMIT.** Luego, desde la carpeta del paquete:

```bash
mkdir -p config
tar -xzf /tmp/calibrationdata.tar.gz -C /tmp ost.yaml
cp /tmp/ost.yaml config/calibracion_camara.yaml
```

### 4. Aplicar la calibración

Con la cámara publicando, desde la carpeta del paquete:

```bash
cd ~/ros_workspace/src/ros2_practica_2/practica_2
ros2 run practica_2 aplicador_calibracion
```

El nodo:

- lee `camera_matrix` y `distortion_coefficients` de `config/calibracion_camara.yaml`,
- convierte cada `sensor_msgs/Image` a OpenCV con `cv_bridge`,
- corrige la distorsión con `cv2.undistort`,
- y publica el resultado en `/usb_cam/image_corregida`, conservando la cabecera original.

Para comparar la imagen original y la corregida, cada una en una terminal:

```bash
ros2 run rqt_image_view rqt_image_view /usb_cam/image_raw
ros2 run rqt_image_view rqt_image_view /usb_cam/image_corregida
```

En la corregida, las líneas rectas (bordes del folio y del tablero) tienen que verse rectas, también cerca de los bordes de la imagen.

---

## Nodos y topics

| Nodo | Suscribe | Publica | Notas |
|---|---|---|---|
| `usb_cam` | — | `/usb_cam/image_raw` | Lanzado por `camara.launch.py` |
| `visor_imagenes` (`rqt_image_view`) | `/usb_cam/image_raw` | — | Lanzado por `camara.launch.py` |
| `recolector_imagenes` | `/usb_cam/image_raw` | — | Abre una ventana propia; guarda PNG en `imagenes/` |
| `aplicador_calibracion` | `/usb_cam/image_raw` | `/usb_cam/image_corregida` | Lee `config/calibracion_camara.yaml` |

---

## Problemas frecuentes

| Síntoma | Solución |
|---|---|
| `ls /dev/video*` no muestra nada dentro del contenedor | Estás en el contenedor `desktop`: arranca el de laboratorio con `--lab` |
| `Cannot open device /dev/video0` | Permisos: `sudo usermod -aG video laboratorio` y volver a entrar, o `sudo chmod 666 /dev/video*` |
| Imagen verde o cortada | La cámara está en YUYV: usa `camara.launch.py`, que la pone en MJPEG |
| `no camera service available` en el calibrador | Añadir `--no-service-check` |
| El recolector no guarda nada | Comprueba con `ros2 topic hz /usb_cam/image_raw` que la cámara publica, y que la ventana del recolector está seleccionada al pulsar espacio |
| `FileNotFoundError` en `aplicador_calibracion` | No lo estás lanzando desde la carpeta del paquete |
| `Package 'practica_2' not found` | Falta `source ~/ros_workspace/install/setup.bash` en esa terminal |

---

## Normas de código

- Programación orientada a objetos, con responsabilidades separadas: recolector, detector y guardador
- Docstrings en todas las clases y funciones, y comentarios que explican el porqué
- Type hints en parámetros, retornos y atributos
- PEP-8: `snake_case` para variables y funciones, `PascalCase` para clases, `_privados` con barra baja
- Sin números mágicos: umbrales, rutas, topics y número de imágenes como constantes con nombre

---

## Licencia

Apache-2.0

# Práctica 2 — Ingesta, calibración y procesamiento de imágenes con ROS 2

Paquete de ROS 2 Jazzy (`practica_2`) que:

1. Publica las imágenes de una cámara USB con `usb_cam` y las muestra con `rqt_image_view`.
2. Se suscribe a ese topic y guarda en disco **10 imágenes distintas entre sí**.
3. Calibra la cámara con `camera_calibration` y un tablero de ajedrez.
4. Aplica la calibración a cada fotograma con OpenCV (`cv_bridge` + `cv2.undistort`) y publica la imagen corregida.

**Autores:** Hugo Rey y Xabier Urrutia

---

## Requisitos

- Entorno Docker de la asignatura (ROS 2 Jazzy + VS Code)
- Paquetes de ROS 2: `usb_cam`, `rqt_image_view`, `camera_calibration`, `cv_bridge`
- Python: `python3-opencv`, `python3-yaml`, `numpy`
- Una cámara USB y un tablero de ajedrez impreso

Para arrancar el entorno:

```bash
./lab.sh iniciar        # Linux
lab.bat iniciar         # Windows
```

---

## Estructura del paquete

```
practica_2/
├── practica_2/
│   ├── __init__.py
│   ├── recolector_imagenes.py     # Nodo que captura 10 imágenes distintas
│   ├── detector_cambios.py        # Decide si dos imágenes son distintas
│   ├── guardado_imagenes.py       # Escribe las imágenes en disco
│   └── aplicador_calibracion.py   # Nodo que corrige la distorsión
├── launch/
│   └── camara.launch.py           # usb_cam + rqt_image_view
├── config/
│   └── calibracion_camara.yaml    # Resultado de la calibración
├── resource/practica_2
├── package.xml
├── setup.py
└── setup.cfg
```

---

## Compilación

Desde la raíz del workspace:

```bash
colcon build --packages-select practica_2
source install/setup.bash
```

---

## Uso

### 1. Publicar las imágenes de la cámara

```bash
ros2 launch practica_2 camara.launch.py
```

Arranca `usb_cam` en el namespace `usb_cam`, que publica en `/usb_cam/image_raw`, y abre `rqt_image_view` sobre ese topic.

Para comprobar que funciona:

```bash
ros2 topic hz /usb_cam/image_raw
rqt_graph
```

### 2. Capturar 10 imágenes distintas

Con la cámara ya publicando, en otra terminal:

```bash
ros2 run practica_2 recolector_imagenes
```

Se abre una ventana con la imagen de la cámara. Cada vez que pulsas la **barra espaciadora** (con la ventana seleccionada), el nodo guarda el fotograma actual en `imagenes/imagen_00.png … imagen_09.png`, en una carpeta relativa al directorio desde el que se lanza. Cuando completa las 10, se cierra solo.

**Cómo se asegura de que las imágenes son distintas** (`DetectorCambios`):

1. Cada fotograma se pasa a escala de grises y se le aplica un desenfoque gaussiano (núcleo 21×21) para eliminar el ruido del sensor.
2. Se calcula la diferencia absoluta con la última imagen guardada y se umbraliza: un píxel cuenta como cambiado si difiere más de **25** niveles.
3. La imagen solo se guarda si ha cambiado más del **15 %** de los píxeles. Si no, el nodo avisa de que es demasiado parecida y no la guarda: cambia la escena y vuelve a pulsar.

Estos valores son constantes con nombre al principio de `detector_cambios.py`.

### 3. Calibrar la cámara

Cierra antes la ventana de `rqt_image_view` (tapa el calibrador). Ajusta `--size` (esquinas
interiores) y `--square` (lado de la casilla en metros) a tu tablero:

```bash
ros2 run camera_calibration cameracalibrator --size 8x6 --square 0.025 \
  --no-service-check --ros-args -r image:=/usb_cam/image_raw
```

`--no-service-check` evita el error `no camera service available`, ya que el resultado se guarda
a mano en lugar de enviarlo a la cámara.

Mueve el tablero por toda la imagen hasta que X, Y, Size y Skew estén en verde, pulsa
**CALIBRATE** y después **SAVE**. Luego, desde la carpeta del paquete:

```bash
mkdir -p config
tar -xzf /tmp/calibrationdata.tar.gz -C /tmp ost.yaml
cp /tmp/ost.yaml config/calibracion_camara.yaml
```

### 4. Aplicar la calibración

Con la cámara publicando, desde el directorio que contiene `config/`:

```bash
ros2 run practica_2 aplicador_calibracion
```

El nodo:

- lee `camera_matrix` y `distortion_coefficients` de `config/calibracion_camara.yaml`,
- convierte cada `sensor_msgs/Image` a OpenCV con `cv_bridge`,
- corrige la distorsión con `cv2.undistort`,
- y publica el resultado en `/usb_cam/image_corregida`, conservando la cabecera original.

Para ver la imagen corregida:

```bash
ros2 run rqt_image_view rqt_image_view /usb_cam/image_corregida
```

---

## Nodos y topics

| Nodo | Suscribe | Publica |
|---|---|---|
| `usb_cam` | — | `/usb_cam/image_raw` |
| `recolector_imagenes` | `/usb_cam/image_raw` | — (escribe PNG en `imagenes/`) |
| `aplicador_calibracion` | `/usb_cam/image_raw` | `/usb_cam/image_corregida` |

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
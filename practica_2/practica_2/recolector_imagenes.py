"""
RecolectorImagenes.py

Se suscribe al topic de la cámara, muestra la imagen en una ventana y guarda
en disco la imagen actual cada vez que se pulsa la barra espaciadora, hasta
tener 10 imágenes distintas entre sí.
"""

from typing import Optional

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import Image

from practica_2.detector_cambios import DetectorCambios
from practica_2.guardado_imagenes import GuardadorImagenes

# Configuración del nodo
NODO: str = "recolector_imagenes"
TOPIC_IMAGEN: str = "/usb_cam/image_raw"

# Capacidad de la cola de suscripción
TAMANO_COLA: int = 10

# Número de imágenes distintas que hay que capturar
NUMERO_IMAGENES: int = 10

# Codificación de la imagen de OpenCV: BGR de 8 bits
CODIFICACION_OPENCV: str = "bgr8"

# Ventana donde se muestra la cámara y se leen las teclas
VENTANA: str = "Recolector de imagenes (ESPACIO = capturar)"

# Cada cuánto se refresca la ventana y se lee el teclado, en segundos (~30 fps)
PERIODO_VENTANA_SEGUNDOS: float = 0.03

# Milisegundos que cv2.waitKey espera una tecla. Mínimo para no bloquear el nodo
ESPERA_TECLA_MS: int = 1

# Código de la barra espaciadora que devuelve cv2.waitKey
TECLA_CAPTURA: int = ord(" ")


class RecolectorImagenes(Node):
    """Nodo que guarda la imagen actual de la cámara al pulsar la barra espaciadora."""

    def __init__(self, numero_imagenes: int = NUMERO_IMAGENES) -> None:
        """Inicializa los componentes, la suscripción a la cámara y el refresco de la ventana.

        Args:
            numero_imagenes: Cantidad de imágenes distintas que se capturan.
        """
        super().__init__(NODO)
        self._numero_imagenes = numero_imagenes
        self._puente = CvBridge()
        self._detector = DetectorCambios()
        self._guardador = GuardadorImagenes()
        self._imagenes_guardadas: int = 0
        # Último fotograma recibido: es el que se guarda al pulsar la tecla
        self._imagen_actual: Optional[np.ndarray] = None
        # Se guarda preprocesada para no repetir el preprocesado en cada comparación
        self._ultima_preprocesada: Optional[np.ndarray] = None

        self.create_subscription(Image, TOPIC_IMAGEN, self._imagen_recibida, TAMANO_COLA)
        # La ventana se refresca con un temporizador para que imshow y waitKey se
        # ejecuten en el mismo hilo que el resto de callbacks del nodo
        self.create_timer(PERIODO_VENTANA_SEGUNDOS, self._actualizar_ventana)
        self.get_logger().info(
            f"Escuchando {TOPIC_IMAGEN}. Pulsa ESPACIO en la ventana para capturar")

    @property
    def completado(self) -> bool:
        """Indica si ya se han guardado todas las imágenes."""
        return self._imagenes_guardadas >= self._numero_imagenes

    def _imagen_recibida(self, mensaje: Image) -> None:
        """Convierte la imagen recibida a OpenCV y la guarda como fotograma actual.

        Args:
            mensaje: Imagen publicada por usb_cam.
        """
        self._imagen_actual = self._puente.imgmsg_to_cv2(
            mensaje, desired_encoding=CODIFICACION_OPENCV)

    def _actualizar_ventana(self) -> None:
        """Muestra el fotograma actual y captura si se ha pulsado la barra espaciadora."""
        if self._imagen_actual is None:
            return

        cv2.imshow(VENTANA, self._imagen_actual)
        # waitKey es lo que procesa los eventos de la ventana; sin él no se dibuja
        if cv2.waitKey(ESPERA_TECLA_MS) == TECLA_CAPTURA:
            self._capturar()

    def _capturar(self) -> None:
        """Guarda el fotograma actual si es distinto de la última imagen guardada."""
        if self.completado or self._imagen_actual is None:
            return

        imagen = self._imagen_actual
        preprocesada = self._detector.preprocesar(imagen)
        # La primera imagen siempre se guarda: no hay ninguna con la que compararla
        if (self._ultima_preprocesada is not None
                and not self._detector.es_distinta(self._ultima_preprocesada, preprocesada)):
            self.get_logger().warn(
                "Imagen demasiado parecida a la anterior: cambia la escena y vuelve a pulsar")
            return

        ruta = self._guardador.guardar(self._imagenes_guardadas, imagen)
        self._imagenes_guardadas += 1
        self._ultima_preprocesada = preprocesada
        self.get_logger().info(
            f"Imagen {self._imagenes_guardadas}/{self._numero_imagenes} guardada en {ruta}")


def main() -> None:
    """Inicializa ROS 2, ejecuta el nodo hasta guardar todas las imágenes y lo cierra."""
    rclpy.init()
    nodo = RecolectorImagenes()
    try:
        # spin_once en lugar de spin para poder salir al completar la captura
        while rclpy.ok() and not nodo.completado:
            rclpy.spin_once(nodo)
        nodo.get_logger().info("Captura completada")
    except (KeyboardInterrupt, ExternalShutdownException):
        pass  # Cierre normal con Ctrl+C
    finally:
        cv2.destroyAllWindows()
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()

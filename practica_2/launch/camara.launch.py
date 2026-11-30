"""
Camara.launch.py

Tarea 1: arranca el publicador de imágenes de usb_cam y el visor rqt_image_view
para mostrar las imágenes de la cámara.
"""

from launch import LaunchDescription
from launch_ros.actions import Node

# Espacio de nombres de la cámara. usb_cam publica en "image_raw" (relativo),
# así que el topic final es /usb_cam/image_raw, el mismo del ejemplo de clase
# consumir_datos_camara.py
ESPACIO_NOMBRES_CAMARA: str = "usb_cam"
TOPIC_IMAGEN: str = f"/{ESPACIO_NOMBRES_CAMARA}/image_raw"

# Configuración de la captura. Se usa MJPEG (comprimido) porque en YUYV
# (sin comprimir) los fotogramas llegan incompletos si el ancho de banda USB es limitado
DISPOSITIVO_VIDEO: str = "/dev/video0"
FORMATO_PIXEL: str = "mjpeg2rgb"
ANCHO_IMAGEN: int = 640
ALTO_IMAGEN: int = 480
FOTOGRAMAS_POR_SEGUNDO: float = 30.0


def generate_launch_description() -> LaunchDescription:
    """Describe los nodos que se lanzan: el publicador de la cámara y el visor.

    Returns:
        Descripción del lanzamiento con los dos nodos.
    """
    return LaunchDescription(
        [
            # Publicador: lee la cámara y publica cada fotograma como sensor_msgs/Image
            Node(
                package="usb_cam",
                executable="usb_cam_node_exe",
                name="usb_cam",
                namespace=ESPACIO_NOMBRES_CAMARA,
                output="screen",
                parameters=[
                    {
                        "video_device": DISPOSITIVO_VIDEO,
                        "pixel_format": FORMATO_PIXEL,
                        "image_width": ANCHO_IMAGEN,
                        "image_height": ALTO_IMAGEN,
                        "framerate": FOTOGRAMAS_POR_SEGUNDO,
                    }
                ],
            ),
            # Visor: se suscribe al topic de la cámara y muestra las imágenes en una ventana
            Node(
                package="rqt_image_view",
                executable="rqt_image_view",
                name="visor_imagenes",
                arguments=[TOPIC_IMAGEN],
                output="screen",
            ),
        ]
    )

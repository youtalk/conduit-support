"""camera_jpeg: the JPEG copy of a camera, ``<image>/compressed`` beside ``<image>``.

Does what ``image_transport republish`` does with ``compressed``, with one subscription
that lives as long as the node. ``republish`` makes its subscription when the first viewer
comes and destroys it when the last one leaves. Over ``rmw_zenoh_cpp`` (0.10.6) destroying
it while an image arrives can leave Zenoh's receive thread waiting for itself: the node
stays in the graph, and sends no picture until it is started again.

An image is read and encoded only while somebody looks at the JPEG copy.
"""

import numpy as np
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import CompressedImage, Image

from conduit_demo.jpeg import encode, format_name


class CameraJpeg(Node):

    def __init__(self):
        super().__init__('camera_jpeg')
        topic = self.declare_parameter('image', '/camera/image_raw').value
        self._quality = int(self.declare_parameter('jpeg_quality', 95).value)
        self._refused = None
        self._pub = self.create_publisher(CompressedImage, f'{topic}/compressed', 1)
        # Serialized (raw=True): an image nobody looks at costs a copy and no more.
        self.create_subscription(Image, topic, self._on_image, 1, raw=True)

    def _on_image(self, data):
        if self._pub.get_subscription_count() == 0:
            return
        image = deserialize_message(data, Image)
        pixels = np.frombuffer(image.data, dtype=np.uint8)
        jpeg = encode(pixels, image.width, image.height, image.step, image.encoding,
                      self._quality)
        if jpeg is None:
            if self._refused != image.encoding:
                self._refused = image.encoding
                self.get_logger().warning(f'No JPEG of a {image.encoding} image')
            return
        msg = CompressedImage()
        msg.header = image.header
        msg.format = format_name(image.encoding)
        msg.data = jpeg
        self._pub.publish(msg)


def main():
    rclpy.init()
    node = CameraJpeg()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

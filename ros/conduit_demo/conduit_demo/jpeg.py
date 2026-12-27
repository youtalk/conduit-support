"""A ``sensor_msgs/Image``'s pixels as JPEG, without ROS: for the ``camera_jpeg`` node."""

import cv2
import numpy as np

# Channels of an encoding this module knows, and how OpenCV's BGR comes out of it.
ENCODINGS = {
    'rgb8': (3, cv2.COLOR_RGB2BGR),
    'bgr8': (3, None),
    'mono8': (1, None),
}


def encode(pixels, width, height, step, encoding, quality=95):
    """Return the JPEG bytes of an image, or None for an encoding or a size it cannot be.

    ``pixels`` is the message's data as uint8; ``step`` is the length of a row in bytes and
    may be longer than the row's pixels.
    """
    if encoding not in ENCODINGS:
        return None
    channels, to_bgr = ENCODINGS[encoding]
    row = width * channels
    if width == 0 or height == 0 or step < row or pixels.size < step * height:
        return None
    rows = pixels[:step * height].reshape(height, step)[:, :row]
    image = np.ascontiguousarray(rows).reshape(height, width, channels)
    if to_bgr is not None:
        image = cv2.cvtColor(image, to_bgr)
    done, jpeg = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return jpeg.tobytes() if done else None


def format_name(encoding):
    """Return the ``format`` that ``compressed_image_transport`` gives such a JPEG."""
    return f'{encoding}; jpeg compressed {"mono8" if encoding == "mono8" else "bgr8"}'

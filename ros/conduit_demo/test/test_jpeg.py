"""The JPEG copy of a camera's image, tested without ROS."""

import numpy as np
import pytest

cv2 = pytest.importorskip('cv2')

from conduit_demo.jpeg import encode, format_name  # noqa: E402

WIDTH, HEIGHT = 32, 24


def decoded(jpeg):
    return cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)


def red_over_blue(encoding, padding=0):
    """An image whose upper half is red and whose lower half is blue."""
    red, blue = ((255, 0, 0), (0, 0, 255)) if encoding == 'rgb8' else ((0, 0, 255), (255, 0, 0))
    image = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
    image[:HEIGHT // 2], image[HEIGHT // 2:] = red, blue
    rows = image.reshape(HEIGHT, WIDTH * 3)
    return np.pad(rows, ((0, 0), (0, padding)), constant_values=77).reshape(-1)


@pytest.mark.parametrize('encoding', ['rgb8', 'bgr8'])
@pytest.mark.parametrize('padding', [0, 8])
def test_colors_and_size_survive(encoding, padding):
    jpeg = encode(red_over_blue(encoding, padding), WIDTH, HEIGHT, WIDTH * 3 + padding, encoding)
    image = decoded(jpeg)
    assert image.shape == (HEIGHT, WIDTH, 3)
    # OpenCV decodes to BGR.
    assert np.abs(image[4, 4].astype(int) - (0, 0, 255)).max() <= 12
    assert np.abs(image[20, 28].astype(int) - (255, 0, 0)).max() <= 12


def test_a_gray_image():
    pixels = np.full(WIDTH * HEIGHT, 90, dtype=np.uint8)
    image = decoded(encode(pixels, WIDTH, HEIGHT, WIDTH, 'mono8'))
    assert np.abs(image.astype(int) - 90).max() <= 3


def test_what_has_no_jpeg():
    pixels = np.zeros(WIDTH * HEIGHT * 4, dtype=np.uint8)
    assert encode(pixels, WIDTH, HEIGHT, WIDTH * 4, '32FC1') is None
    assert encode(pixels, 0, 0, 0, 'rgb8') is None
    assert encode(pixels[:100], WIDTH, HEIGHT, WIDTH * 3, 'rgb8') is None, 'Cut short'
    assert encode(pixels, WIDTH, HEIGHT, WIDTH, 'rgb8') is None, 'A row shorter than its pixels'


def test_the_format_is_the_one_of_compressed_image_transport():
    assert format_name('rgb8') == 'rgb8; jpeg compressed bgr8'
    assert format_name('mono8') == 'mono8; jpeg compressed mono8'

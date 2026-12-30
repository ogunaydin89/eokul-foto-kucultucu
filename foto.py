"""The photo work: open, find the face, crop to 133x171 and save a JPG that e-Okul accepts."""
import io
import os

import cv2
import numpy as np
from PIL import Image, ImageOps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET_WIDTH, TARGET_HEIGHT = 133, 171
TARGET_RATIO = TARGET_WIDTH / TARGET_HEIGHT
MAX_SIDE = 2400            # the photo is worked on at this size at most
DETECT_SIDE = 1000
MIN_BYTES, MAX_BYTES = 25 * 1024, 50 * 1024


def load_cascade():
    # OpenCV cannot open every path with Turkish letters, so the model is read by Python.
    with open(os.path.join(BASE_DIR, 'haarcascade_frontalface_default.xml'), encoding='utf-8') as f:
        storage = cv2.FileStorage(f.read(), cv2.FILE_STORAGE_READ | cv2.FILE_STORAGE_MEMORY)
    cascade = cv2.CascadeClassifier()
    if not cascade.read(storage.getFirstTopLevelNode()):
        raise RuntimeError('Yüz bulma modeli açılamadı.')
    return cascade


face_cascade = load_cascade()


def open_photo(data):
    """The photo upright, on white where it was transparent, at most MAX_SIDE long."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    if img.mode in ('RGBA', 'LA', 'PA') or 'transparency' in img.info:
        img = img.convert('RGBA')
        white = Image.new('RGBA', img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(white, img)
    img = img.convert('RGB')
    img.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    return img


def find_face(img):
    scale = min(1.0, DETECT_SIDE / max(img.size))
    small = img.convert('L').resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))))
    faces = face_cascade.detectMultiScale(np.asarray(small), scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    if len(faces) == 0:
        return None
    return [float(v) / scale for v in max(faces, key=lambda f: f[2] * f[3])]


def crop_box(width, height, face):
    """The 133:171 box. The face stays in the middle; near an edge the box gets smaller instead of moving."""
    largest = min(width, height * TARGET_RATIO)
    if face is None:
        w = largest
        h = w / TARGET_RATIO
        x, y = (width - w) / 2, (height - h) / 2
    else:
        fx, fy, fw, fh = face
        cx, cy = fx + fw / 2, fy + fh / 2
        centred = 2 * min(cx, width - cx)
        w = min(fh * 2.5 * TARGET_RATIO, largest, max(centred, fw * 1.3))
        h = w / TARGET_RATIO
        x = min(max(cx - w / 2, 0), width - w)
        y = min(max(cy - h * 0.45, 0), height - h)
    return x, y, w, h


def desktop_dir():
    try:
        import winreg          # the real Desktop, also when OneDrive has moved it
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as key:
            path = os.path.expandvars(winreg.QueryValueEx(key, 'Desktop')[0])
        if os.path.isdir(path):
            return path
    except (ImportError, OSError):
        pass
    home = os.path.expanduser('~')
    for name in ('Desktop', 'Masaüstü'):
        if os.path.isdir(os.path.join(home, name)):
            return os.path.join(home, name)
    return home


def output_dir():
    return os.path.join(desktop_dir(), 'eOkul_Hazir_Fotograflar')


def jpeg_bytes(img):
    """e-Okul wants more than 20 KB: aim for 25-50 KB."""
    def encode(**options):
        out = io.BytesIO()
        img.save(out, 'JPEG', **options)
        return out.getvalue()
    quality = 100
    data = encode(quality=quality)
    while len(data) > MAX_BYTES and quality > 10:
        quality -= 5
        data = encode(quality=quality, optimize=True)
    if len(data) < MIN_BYTES:
        data = encode(quality=quality, exif=b'Exif\x00\x00' + b'A' * (MIN_BYTES - len(data) + 1024))
    return data


def finish(img, box):
    """The chosen part of the photo at e-Okul's size."""
    x, y, w, h = box
    return img.resize((TARGET_WIDTH, TARGET_HEIGHT), Image.Resampling.LANCZOS, box=(x, y, x + w, y + h))


def save_photo(img, box, filename):
    stem = os.path.splitext(os.path.basename(filename))[0]
    folder, data = output_dir(), jpeg_bytes(finish(img, box))
    os.makedirs(folder, exist_ok=True)
    path, n = os.path.join(folder, stem + '_eOkul.jpg'), 2
    while os.path.exists(path):          # never over another photo
        path, n = os.path.join(folder, f'{stem}_eOkul ({n}).jpg'), n + 1
    with open(path, 'xb') as f:
        f.write(data)
    return path, len(data)

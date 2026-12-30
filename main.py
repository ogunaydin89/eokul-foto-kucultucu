"""e-Okul Fotoğraf Küçültücü: the window. The photo work is in foto.py. Photos never leave the computer."""
import os
import sys

from PIL import Image
from PyQt6.QtCore import QPointF, QRectF, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices, QImage, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PyQt6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                             QPushButton, QVBoxLayout, QWidget)

import foto

WAITING, SAVED, SKIPPED, FAILED = '', '✅', '⏭', '⚠'
EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.heic', '.heif')
STYLE = '''
QWidget { background: #f4f6f8; color: #1f2933; font-size: 11pt; }
QListWidget { background: white; border: 1px solid #cbd2d9; border-radius: 8px; padding: 4px; }
QListWidget::item { padding: 7px; border-radius: 5px; }
QListWidget::item:selected { background: #d6e8fa; color: #1f2933; }
QPushButton { background: white; border: 1px solid #9aa5b1; border-radius: 8px; padding: 10px 18px; }
QPushButton:hover { background: #e8eef4; }
QPushButton:disabled { color: #9aa5b1; border-color: #d5dbe1; }
QPushButton#save { background: #1f7a4d; color: white; border: none; font-weight: bold; }
QPushButton#save:hover { background: #196640; }
QPushButton#save:disabled { background: #b7cfc2; }
'''


def pixmap(img):
    img = img.convert('RGB')
    data = img.tobytes()
    return QPixmap.fromImage(QImage(data, img.width, img.height, img.width * 3, QImage.Format.Format_RGB888).copy())


class CropView(QWidget):
    """The photo with the crop box: drag it to move, pull a corner or turn the wheel to resize."""
    changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setMinimumSize(420, 420)
        self.setMouseTracking(True)
        self.photo, self.box, self.grip = None, None, None

    def show_photo(self, photo, box=None):
        self.photo, self.box, self.grip = photo, QRectF(*box) if box else None, None
        self.update()

    def place(self):
        """Scale and top left corner of the photo on the screen."""
        s = min(self.width() / self.photo.width(), self.height() / self.photo.height())
        return s, QPointF((self.width() - self.photo.width() * s) / 2, (self.height() - self.photo.height() * s) / 2)

    def on_screen(self):
        s, o = self.place()
        return QRectF(self.box.x() * s + o.x(), self.box.y() * s + o.y(), self.box.width() * s, self.box.height() * s)

    def set_box(self, x, y, w):
        pw, ph = self.photo.width(), self.photo.height()
        w = max(min(w, pw, ph * foto.TARGET_RATIO), min(40, pw, ph * foto.TARGET_RATIO))
        h = w / foto.TARGET_RATIO
        self.box = QRectF(min(max(x, 0), pw - w), min(max(y, 0), ph - h), w, h)
        self.update()
        self.changed.emit()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor('#e4e8ec'))
        if not self.photo:
            p.setPen(QColor('#52606d'))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 'Fotoğrafları buraya sürükleyin\nya da "Fotoğraf Ekle"ye basın')
            return
        s, o = self.place()
        p.drawPixmap(QRectF(o.x(), o.y(), self.photo.width() * s, self.photo.height() * s), self.photo, QRectF(self.photo.rect()))
        r = self.on_screen()
        p.setClipRect(QRectF(o.x(), o.y(), self.photo.width() * s, self.photo.height() * s))
        shade = QColor(0, 0, 0, 130)
        p.fillRect(QRectF(0, 0, self.width(), r.top()), shade)
        p.fillRect(QRectF(0, r.bottom(), self.width(), self.height() - r.bottom()), shade)
        p.fillRect(QRectF(0, r.top(), r.left(), r.height()), shade)
        p.fillRect(QRectF(r.right(), r.top(), self.width() - r.right(), r.height()), shade)
        p.setClipping(False)
        p.setPen(QPen(QColor('white'), 2))
        p.drawRect(r)
        p.setBrush(QColor('#1f7a4d'))
        for c in (r.topLeft(), r.topRight(), r.bottomLeft(), r.bottomRight()):
            p.drawEllipse(c, 8, 8)

    def grip_at(self, pos):
        """The corner under the mouse as (right, bottom), 'move' inside the box, else None."""
        if not self.photo:
            return None
        r = self.on_screen()
        for right in (0, 1):
            for bottom in (0, 1):
                c = QPointF(r.right() if right else r.left(), r.bottom() if bottom else r.top())
                if (pos - c).manhattanLength() < 22:
                    return right, bottom
        return 'move' if r.contains(pos) else None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.grip = self.grip_at(event.position())
            self.start, self.start_box = event.position(), QRectF(self.box) if self.box else None

    def mouseMoveEvent(self, event):
        if self.grip is None:
            g = self.grip_at(event.position())
            shapes = {None: Qt.CursorShape.ArrowCursor, 'move': Qt.CursorShape.SizeAllCursor}
            self.setCursor(shapes[g] if g in shapes else
                           Qt.CursorShape.SizeFDiagCursor if g[0] == g[1] else Qt.CursorShape.SizeBDiagCursor)
            return
        d, b = (event.position() - self.start) / self.place()[0], self.start_box
        if self.grip == 'move':
            self.set_box(b.x() + d.x(), b.y() + d.y(), b.width())
            return
        right, bottom = self.grip          # the opposite corner stays where it is
        grow = max(d.x() if right else -d.x(), (d.y() if bottom else -d.y()) * foto.TARGET_RATIO)
        room_x = self.photo.width() - b.left() if right else b.right()
        room_y = self.photo.height() - b.top() if bottom else b.bottom()
        w = max(min(b.width() + grow, room_x, room_y * foto.TARGET_RATIO), 40)
        self.set_box(b.left() if right else b.right() - w, b.top() if bottom else b.bottom() - w / foto.TARGET_RATIO, w)

    def mouseReleaseEvent(self, event):
        self.grip = None

    def wheelEvent(self, event):
        if self.box:
            w = self.box.width() * (0.95 if event.angleDelta().y() > 0 else 1 / 0.95)
            c = self.box.center()
            self.set_box(c.x() - w / 2, c.y() - w / foto.TARGET_RATIO / 2, w)


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('e-Okul Fotoğraf Küçültücü')
        self.setAcceptDrops(True)
        self.img = None
        self.list = QListWidget()
        self.list.setFixedWidth(250)
        self.list.currentItemChanged.connect(lambda item, _: self.open_item(item))
        add = QPushButton('Fotoğraf Ekle')
        add.clicked.connect(self.choose)
        self.view = CropView()
        self.view.changed.connect(self.show_result)
        self.result = QLabel()
        self.result.setFixedSize(foto.TARGET_WIDTH + 4, foto.TARGET_HEIGHT + 4)
        self.result.setStyleSheet('background: white; border: 2px solid #cbd2d9;')
        self.folder = QPushButton('Klasörü Aç')
        self.folder.clicked.connect(self.open_folder)
        self.skip = QPushButton('Atla')
        self.skip.clicked.connect(lambda: self.leave(SKIPPED))
        self.save = QPushButton('Kaydet')
        self.save.setObjectName('save')
        self.save.clicked.connect(self.save_photo)
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QShortcut(QKeySequence(key), self, self.save.click)
        self.status = QLabel()
        self.status.setWordWrap(True)

        left = QVBoxLayout()
        left.addWidget(add)
        left.addWidget(self.list)
        right = QVBoxLayout()
        right.addWidget(QLabel("e-Okul'da görünecek hâli"))
        right.addWidget(self.result, alignment=Qt.AlignmentFlag.AlignHCenter)
        right.addStretch()
        for button in (self.folder, self.skip, self.save):
            right.addWidget(button)
        top = QHBoxLayout()
        top.addLayout(left)
        top.addWidget(self.view, 1)
        top.addLayout(right)
        whole = QVBoxLayout(self)
        whole.setContentsMargins(14, 14, 14, 10)
        whole.addLayout(top, 1)
        whole.addWidget(self.status)
        self.nothing_open('Fotoğraf bekleniyor.')
        self.resize(1080, 700)

    # adding photos
    def choose(self):
        names = ' '.join('*' + e for e in EXTENSIONS)
        self.add(QFileDialog.getOpenFileNames(self, 'Fotoğraf Ekle', '', f'Fotoğraflar ({names})')[0])

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.add([u.toLocalFile() for u in event.mimeData().urls()])

    def add(self, paths):
        for path in paths:
            if path.lower().endswith(EXTENSIONS):
                item = QListWidgetItem(os.path.basename(path))
                item.setData(Qt.ItemDataRole.UserRole, path)
                item.setData(Qt.ItemDataRole.UserRole + 1, WAITING)
                item.setToolTip(path)
                self.list.addItem(item)
        if self.img is None:
            self.open_next()

    # working through the list
    def state(self, item):
        return item.data(Qt.ItemDataRole.UserRole + 1)

    def mark(self, item, state):
        item.setData(Qt.ItemDataRole.UserRole + 1, state)
        item.setText(f'{state} {os.path.basename(item.data(Qt.ItemDataRole.UserRole))}'.strip())

    def open_next(self):
        n, start = self.list.count(), max(self.list.currentRow(), 0)
        for i in range(n):
            row = (start + i) % n
            if self.state(self.list.item(row)) == WAITING:
                if row == self.list.currentRow():
                    self.open_item(self.list.item(row))
                else:
                    self.list.setCurrentRow(row)
                return
        saved = sum(self.state(self.list.item(i)) == SAVED for i in range(n))
        if n:
            self.nothing_open(f'Bitti. {saved} fotoğraf kaydedildi: {foto.output_dir()}')

    def nothing_open(self, text):
        self.img = None
        self.view.show_photo(None)
        self.result.clear()
        self.save.setEnabled(False)
        self.skip.setEnabled(False)
        self.status.setText(text)

    def open_item(self, item):
        if item is None:
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with open(path, 'rb') as f:
                img = foto.open_photo(f.read())
            face = foto.find_face(img)
        except Exception as e:
            self.mark(item, FAILED)
            unknown = isinstance(e, Image.UnidentifiedImageError)
            self.nothing_open(f'{os.path.basename(path)} açılamadı. ' + (
                'JPG ya da PNG kullanın; iPhone fotoğrafıysa (HEIC) önce JPG yapın.' if unknown else str(e)))
            self.skip.setEnabled(True)
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.img = img
        self.view.show_photo(pixmap(img), foto.crop_box(img.width, img.height, face))
        self.show_result()
        self.save.setEnabled(True)
        self.skip.setEnabled(True)
        self.status.setText('Yüz bulundu. Gerekirse kutuyu sürükleyin ya da köşesinden çekin.' if face else
                            'Yüz bulunamadı. Kutuyu yüzün üstüne kendiniz getirin.')

    def box(self):
        b = self.view.box
        return b.x(), b.y(), b.width(), b.height()

    def show_result(self):
        self.result.setPixmap(pixmap(foto.finish(self.img, self.box())))

    def leave(self, state):
        item = self.list.currentItem()
        if self.state(item) != FAILED:
            self.mark(item, state)
        self.open_next()

    def save_photo(self):
        item = self.list.currentItem()
        try:
            path, size = foto.save_photo(self.img, self.box(), item.data(Qt.ItemDataRole.UserRole))
        except OSError as e:
            self.status.setText(f'Kaydedilemedi: {e}')
            return
        self.leave(SAVED)
        if self.img:
            self.status.setText(f'Kaydedildi: {os.path.basename(path)} ({size / 1024:.0f} KB). ' + self.status.text())

    def open_folder(self):
        os.makedirs(foto.output_dir(), exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(foto.output_dir()))


def main():
    app = QApplication(sys.argv[:1] or ['eokul'])
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    window = Window()
    window.show()
    return app.exec()


if __name__ == '__main__':
    main()

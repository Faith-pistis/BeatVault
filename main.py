import csv
import json
import math
import os
import queue
import sys
import threading
import time
import zipfile
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import soundcard as sc
import soundfile as sf
import sounddevice as sd
from PySide6.QtCore import Qt, QTimer, QSize, Signal, QObject
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QPushButton, QSizePolicy, QTableWidget, QTableWidgetItem,
    QTextEdit, QVBoxLayout, QWidget, QProgressBar, QAbstractItemView,
    QSplitter, QScrollArea, QDialog, QMenu, QRadioButton, QButtonGroup, QInputDialog
)

# Use a permanent user-data folder instead of the script/exe folder.
# This is critical for PyInstaller one-file builds because __file__ can point
# to a temporary extraction folder that disappears when the app closes.
def get_app_dir():
    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / "BeatVault"
    return Path.home() / "AppData" / "Roaming" / "BeatVault"

APP_DIR = get_app_dir()
AUDIO_DIR = APP_DIR / "audio"
EXPORT_DIR = APP_DIR / "exports"
DB_FILE = APP_DIR / "beatvault_library.json"
APP_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

PURPLE = "#8b3cff"
PURPLE_DARK = "#2b1654"
BG = "#050b16"
PANEL = "#101827"
PANEL_2 = "#151e2d"
BORDER = "#263248"
TEXT = "#f3f4ff"
MUTED = "#a8b0c8"
RED = "#ff3e38"
GREEN = "#6fd33f"


def icon_pix(kind: str, color="#e8e9ff", size=22) -> QIcon:
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(color), max(1.7, size / 14))
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    s = size
    if kind == "music":
        p.drawLine(int(.35*s), int(.25*s), int(.35*s), int(.72*s)); p.drawLine(int(.35*s), int(.25*s), int(.72*s), int(.18*s)); p.drawLine(int(.72*s), int(.18*s), int(.72*s), int(.62*s))
        p.drawEllipse(int(.19*s), int(.64*s), int(.27*s), int(.22*s)); p.drawEllipse(int(.56*s), int(.55*s), int(.27*s), int(.22*s))
    elif kind == "plus":
        p.drawRoundedRect(int(.18*s), int(.18*s), int(.64*s), int(.64*s), 4, 4); p.drawLine(int(.5*s), int(.32*s), int(.5*s), int(.68*s)); p.drawLine(int(.32*s), int(.5*s), int(.68*s), int(.5*s))
    elif kind == "tag":
        path = QPainterPath(); path.moveTo(.2*s,.42*s); path.lineTo(.43*s,.2*s); path.lineTo(.8*s,.2*s); path.lineTo(.8*s,.58*s); path.lineTo(.55*s,.82*s); path.closeSubpath(); p.drawPath(path); p.drawEllipse(int(.6*s), int(.32*s), int(.08*s), int(.08*s))
    elif kind == "gear":
        p.drawEllipse(int(.28*s), int(.28*s), int(.44*s), int(.44*s)); p.drawEllipse(int(.42*s), int(.42*s), int(.16*s), int(.16*s))
        for a in range(0,360,45):
            x1=.5*s+math.cos(math.radians(a))*.34*s; y1=.5*s+math.sin(math.radians(a))*.34*s
            x2=.5*s+math.cos(math.radians(a))*.45*s; y2=.5*s+math.sin(math.radians(a))*.45*s
            p.drawLine(int(x1),int(y1),int(x2),int(y2))
    elif kind == "play":
        p.setBrush(QColor(color)); path=QPainterPath(); path.moveTo(.36*s,.25*s); path.lineTo(.75*s,.5*s); path.lineTo(.36*s,.75*s); path.closeSubpath(); p.drawPath(path)
    elif kind == "stop":
        p.setBrush(QColor(color)); p.drawRect(int(.34*s), int(.34*s), int(.32*s), int(.32*s))
    elif kind == "save":
        p.drawRoundedRect(int(.18*s), int(.15*s), int(.64*s), int(.7*s), 3, 3); p.drawRect(int(.3*s), int(.15*s), int(.35*s), int(.22*s)); p.drawRect(int(.32*s), int(.55*s), int(.36*s), int(.3*s))
    elif kind == "trash":
        p.drawLine(int(.25*s), int(.32*s), int(.75*s), int(.32*s)); p.drawRoundedRect(int(.32*s), int(.34*s), int(.36*s), int(.44*s), 3, 3); p.drawLine(int(.41*s), int(.24*s), int(.59*s), int(.24*s)); p.drawLine(int(.43*s), int(.43*s), int(.43*s), int(.7*s)); p.drawLine(int(.57*s), int(.43*s), int(.57*s), int(.7*s))
    elif kind == "wave":
        for i,h in enumerate([.25,.55,.85,.45,.7]):
            x=(.22+i*.14)*s; p.drawLine(int(x), int((1-h)/2*s), int(x), int((1+h)/2*s))
    elif kind == "export":
        p.drawRoundedRect(int(.22*s), int(.35*s), int(.56*s), int(.43*s), 3, 3); p.drawLine(int(.5*s), int(.16*s), int(.5*s), int(.55*s)); p.drawLine(int(.38*s), int(.28*s), int(.5*s), int(.16*s)); p.drawLine(int(.62*s), int(.28*s), int(.5*s), int(.16*s))
    elif kind == "folder":
        p.drawRoundedRect(int(.16*s), int(.28*s), int(.68*s), int(.5*s), 4, 4); p.drawLine(int(.16*s), int(.36*s), int(.42*s), int(.36*s))
    elif kind == "search":
        p.drawEllipse(int(.22*s), int(.2*s), int(.38*s), int(.38*s)); p.drawLine(int(.54*s), int(.54*s), int(.78*s), int(.78*s))
    p.end(); return QIcon(pix)

@dataclass
class Beat:
    name: str = "AMPIANO"
    date: str = "2026-05-08"
    vibe: str = "CHILL, HAPPY, DANCE"
    genre: str = "Amapiano, Afropiano, Afrobeats"
    bpm: str = "113"
    key: str = "C# Min"
    tags: str = "Amapiano, Afropiano, Afrobeats"
    notes: str = "Smooth Amapiano vibe with log drums and airy melodies."
    audio: str = ""
    duration: str = "0:10"

class WaveformWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.samples = np.zeros(1600)
        self.recording = False
        self.elapsed = 0
        self.total = 10
        self.play_progress = 0.0
        self.playing = False
        self.setMinimumHeight(112)

    def set_play_progress(self, progress, playing=True):
        self.play_progress = max(0.0, min(1.0, float(progress or 0.0)))
        self.playing = bool(playing)
        self.update()

    def clear_play_progress(self):
        self.play_progress = 0.0
        self.playing = False
        self.update()

    def set_samples(self, x):
        arr = np.asarray(x) if x is not None else np.zeros(1)
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        if arr.size:
            self.samples = arr.astype(float)
        else:
            self.samples = np.zeros(1600)
        self.update()

    def load_audio_file(self, audio_text):
        path = Path(audio_text or "")
        if not path.is_absolute():
            path = APP_DIR / path
        if not path.exists():
            self.set_samples(np.zeros(1600))
            return
        try:
            data, sr = sf.read(str(path), always_2d=True)
            mono = data.mean(axis=1)
            self.set_samples(mono)
        except Exception:
            self.set_samples(np.zeros(1600))

    def _envelope(self, width):
        x = np.asarray(self.samples, dtype=float)
        if x.size == 0:
            return np.zeros(width), np.zeros(width)
        x = x - np.mean(x)
        mx = float(np.max(np.abs(x))) if x.size else 0.0
        if mx > 1e-9:
            x = x / mx
        bins = max(80, min(width, 700))
        edges = np.linspace(0, len(x), bins + 1).astype(int)
        hi, lo = [], []
        for a, b in zip(edges[:-1], edges[1:]):
            seg = x[a:max(a+1, b)]
            hi.append(float(np.max(seg)))
            lo.append(float(np.min(seg)))
        return np.asarray(hi), np.asarray(lo)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(1, 1, -1, -1)
        p.fillRect(r, QColor("#0b1423"))

        p.setPen(QPen(QColor("#1e2a3e"), 1))
        for i in range(0, r.width(), 22):
            p.drawLine(r.left()+i, r.top(), r.left()+i, r.bottom())
        for i in range(0, r.height(), 22):
            p.drawLine(r.left(), r.top()+i, r.right(), r.top()+i)

        mid = r.center().y()
        hi, lo = self._envelope(max(100, r.width() - 10))
        n = len(hi)
        p.setPen(QPen(QColor(PURPLE), 1.4))
        for i in range(n):
            px = r.left() + 5 + i * (r.width() - 10) / max(1, n - 1)
            y1 = mid - hi[i] * r.height() * 0.42
            y2 = mid - lo[i] * r.height() * 0.42
            p.drawLine(int(px), int(y1), int(px), int(y2))

        p.setPen(QPen(QColor("#a970ff"), 1))
        p.drawLine(r.left()+4, mid, r.right()-4, mid)

        if self.playing or self.play_progress > 0:
            x = r.left() + 5 + self.play_progress * (r.width() - 10)
            p.setPen(QPen(QColor("#ffffff"), 2))
            p.drawLine(int(x), r.top()+4, int(x), r.bottom()-4)
            p.setBrush(QColor(PURPLE))
            p.setPen(QPen(QColor("#ffffff"), 1))
            p.drawEllipse(int(x)-6, r.top()+8, 12, 12)

        p.setPen(QPen(QColor(TEXT), 1))
        p.setFont(QFont("Segoe UI", 9))
        if self.recording:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(RED), 2))
            p.drawEllipse(r.left()+14, r.top()+15, 16, 16)
            p.setPen(QPen(QColor(TEXT), 1))
            p.drawText(r.left()+38, r.top()+28, "REC")
        p.drawText(r.right()-105, r.top()+28, f"00:{int(self.elapsed):02d} / 00:10")
        p.end()


class LevelMeter(QWidget):
    def __init__(self): super().__init__(); self.level=0; self.setFixedWidth(26)
    def set_level(self,l): self.level=max(0,min(1,l)); self.update()
    def paintEvent(self,e):
        p=QPainter(self); r=self.rect().adjusted(5,5,-5,-24); p.fillRect(r,QColor("#0a111e"));
        h=int(r.height()*self.level); p.fillRect(r.left()+4, r.bottom()-h, r.width()-8, h, QColor("#b9f63b"))
        p.setPen(QPen(QColor(BORDER),1)); p.drawRoundedRect(r,4,4); p.drawText(self.rect().adjusted(0,0,0,-2),Qt.AlignBottom|Qt.AlignHCenter,"◔"); p.end()

class Recorder(QObject):
    done=Signal(str, object); level=Signal(float, object); error=Signal(str)
    def __init__(self):
        super().__init__(); self.stop_flag=False; self.thread=None

    def record(self, source_mode, device_id, seconds=10, filename_prefix="AMPIANO"):
        """Record from Windows loopback or a selected input device.

        source_mode:
          - loopback: selected Windows output/speaker captured through WASAPI loopback.
          - input: selected input device captured through sounddevice/PortAudio.
          - asio: selected ASIO input device if PortAudio exposes ASIO on this PC.

        Note: Some Python/PortAudio builds do not include ASIO support. If Focusrite USB ASIO
        does not appear in the device list, use the Focusrite WDM input/Loopback input,
        WASAPI loopback, or a virtual cable.
        """
        self.stop_flag=False

        def run():
            try:
                frames=[]
                start=time.time()

                if source_mode in ("input", "asio"):
                    if device_id in ("", None):
                        raise RuntimeError("No input device selected.")

                    dev = int(device_id)
                    info = sd.query_devices(dev, 'input')
                    sr = int(float(info.get('default_samplerate') or 48000))
                    max_ch = int(info.get('max_input_channels', 1))
                    channels = max(1, min(2, max_ch))

                    with sd.InputStream(device=dev, channels=channels, samplerate=sr, dtype="float32", blocksize=1024) as stream:
                        while time.time()-start < seconds and not self.stop_flag:
                            data, overflowed = stream.read(1024)
                            if data.ndim == 1:
                                data = data.reshape(-1, 1)
                            mono=data.mean(axis=1)
                            frames.append(data.copy())
                            self.level.emit(float(np.sqrt(np.mean(mono*mono))*8), mono)

                else:
                    sr=48000
                    speakers=sc.all_speakers()
                    sp=next((s for s in speakers if s.name==device_id), sc.default_speaker())
                    with sc.get_microphone(id=str(sp.name), include_loopback=True).recorder(samplerate=sr, channels=2) as mic:
                        while time.time()-start < seconds and not self.stop_flag:
                            data=mic.record(numframes=1024)
                            mono=data.mean(axis=1)
                            frames.append(data.copy())
                            self.level.emit(float(np.sqrt(np.mean(mono*mono))*8), mono)

                audio=np.concatenate(frames,axis=0) if frames else np.zeros((1,2), dtype=np.float32)
                stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
                safe_prefix = "".join(ch for ch in filename_prefix if ch.isalnum() or ch in ("_", "-")).strip() or "BEAT"
                path=AUDIO_DIR/f"{safe_prefix}_{stamp}.wav"
                sf.write(path, audio, sr)
                self.done.emit(str(path), audio.mean(axis=1))
            except Exception as ex:
                self.error.emit(str(ex))

        self.thread=threading.Thread(target=run,daemon=True); self.thread.start()

    def stop(self):
        self.stop_flag=True



class BarChartWidget(QWidget):
    def __init__(self, title="Beats made by month", parent=None):
        super().__init__(parent)
        self.title = title
        self.data = []
        self.setMinimumHeight(300)

    def set_data(self, data):
        self.data = data
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(18, 18, -18, -18)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#0d1625"))
        p.drawRoundedRect(rect, 14, 14)

        p.setPen(QColor(TEXT))
        title_font = QFont("Segoe UI", 14, QFont.Bold)
        p.setFont(title_font)
        p.drawText(rect.adjusted(18, 12, -18, -10), Qt.AlignTop | Qt.AlignLeft, self.title)

        plot = rect.adjusted(42, 58, -26, -45)
        p.setPen(QPen(QColor("#263248"), 1))
        p.drawLine(plot.left(), plot.bottom(), plot.right(), plot.bottom())
        p.drawLine(plot.left(), plot.top(), plot.left(), plot.bottom())

        if not self.data:
            p.setPen(QColor(MUTED))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(plot, Qt.AlignCenter, "No beat dates available yet.")
            p.end()
            return

        max_val = max(v for _, v in self.data) or 1
        count = len(self.data)
        gap = 10
        bar_w = max(14, int((plot.width() - gap * (count + 1)) / max(1, count)))

        label_font = QFont("Segoe UI", 8)
        value_font = QFont("Segoe UI", 9, QFont.Bold)

        for i, (label, value) in enumerate(self.data):
            x = plot.left() + gap + i * (bar_w + gap)
            h = int((value / max_val) * max(1, plot.height() - 20))
            y = plot.bottom() - h
            grad_color = QColor(PURPLE)
            p.setPen(Qt.NoPen)
            p.setBrush(grad_color)
            p.drawRoundedRect(x, y, bar_w, h, 6, 6)

            p.setPen(QColor(TEXT))
            p.setFont(value_font)
            p.drawText(x - 4, max(plot.top(), y - 22), bar_w + 8, 18, Qt.AlignCenter, str(value))

            p.setPen(QColor(MUTED))
            p.setFont(label_font)
            p.save()
            p.translate(x + bar_w / 2, plot.bottom() + 8)
            p.rotate(-35)
            p.drawText(-45, 0, 90, 20, Qt.AlignCenter, label)
            p.restore()

        p.end()


class StatsDialog(QDialog):
    def __init__(self, beats, parent=None):
        super().__init__(parent)
        self.setWindowTitle("BeatVault Statistics")
        self.resize(980, 680)
        self.setMinimumSize(780, 560)
        self.beats = beats
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        header = QLabel("Statistics")
        header.setFont(QFont("Segoe UI", 24, QFont.Bold))
        header.setStyleSheet(f"color:{PURPLE};")
        layout.addWidget(header)

        cards = QHBoxLayout()
        total_beats = len(beats)
        beats_with_audio = sum(1 for b in beats if str(getattr(b, "audio", "") or "").strip())
        total_seconds = beats_with_audio * 10
        unique_genres = len({g.strip().lower() for b in beats for g in str(b.genre).split(",") if g.strip()})
        unique_tags = len({t.strip().lower() for b in beats for t in str(b.tags).split(",") if t.strip()})

        for title, value, sub in [
            ("Total Beats", total_beats, "Saved in catalog"),
            ("Audio Recorded", f"{total_seconds}s", f"{beats_with_audio} beat(s) with audio"),
            ("Genres", unique_genres, "Unique genre labels"),
            ("Tags", unique_tags, "Unique tags"),
        ]:
            card = QFrame()
            card.setObjectName("panel")
            card.setMinimumHeight(95)
            cv = QVBoxLayout(card)
            cv.setContentsMargins(16, 12, 16, 12)
            lab = QLabel(title)
            lab.setObjectName("muted")
            val = QLabel(str(value))
            val.setFont(QFont("Segoe UI", 22, QFont.Bold))
            val.setStyleSheet(f"color:{TEXT};")
            small = QLabel(sub)
            small.setObjectName("purple")
            cv.addWidget(lab)
            cv.addWidget(val)
            cv.addWidget(small)
            cards.addWidget(card)
        layout.addLayout(cards)

        self.month_chart = BarChartWidget("Beats made each month")
        self.month_chart.set_data(self.monthly_counts())
        layout.addWidget(self.month_chart, 1)

        self.year_chart = BarChartWidget("Beats made each year")
        self.year_chart.set_data(self.yearly_counts())
        layout.addWidget(self.year_chart, 1)

        close = QPushButton("Close")
        close.setObjectName("primary")
        close.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(close)
        layout.addLayout(row)

    def parse_date(self, value):
        value = str(value or "").strip()
        for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(value, fmt)
            except Exception:
                pass
        return None

    def monthly_counts(self):
        counts = {}
        for b in self.beats:
            dt = self.parse_date(getattr(b, "date", ""))
            if dt:
                key = dt.strftime("%Y-%m")
                counts[key] = counts.get(key, 0) + 1
        return sorted(counts.items())[-18:]

    def yearly_counts(self):
        counts = {}
        for b in self.beats:
            dt = self.parse_date(getattr(b, "date", ""))
            if dt:
                key = dt.strftime("%Y")
                counts[key] = counts.get(key, 0) + 1
        return sorted(counts.items())



class MiniPlayheadWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.progress = 0.0
        self.playing = False
        self.setFixedSize(54, 18)

    def set_progress(self, progress, playing=True):
        self.progress = max(0.0, min(1.0, float(progress or 0.0)))
        self.playing = bool(playing)
        self.update()

    def clear(self):
        self.progress = 0.0
        self.playing = False
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(2, 7, -2, -7)
        p.setPen(QPen(QColor("#263248"), 2))
        p.drawLine(r.left(), r.center().y(), r.right(), r.center().y())
        x = r.left() + self.progress * max(1, r.width())
        p.setPen(QPen(QColor(PURPLE), 3))
        p.drawLine(r.left(), r.center().y(), int(x), r.center().y())
        p.setBrush(QColor("#ffffff" if self.playing else PURPLE))
        p.setPen(QPen(QColor(PURPLE), 1))
        p.drawEllipse(int(x)-5, self.rect().center().y()-5, 10, 10)
        p.end()



class AttachAudioDialog(QDialog):
    AUDIO_EXTS = {".wav", ".mp3", ".flac", ".aiff", ".aif"}

    def __init__(self, start_dir=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Attach audio file")
        self.resize(880, 620)
        self.setStyleSheet(STYLE)
        self.history = []
        self.forward_stack = []
        self.selected_file = None
        self.current_dir = Path(start_dir or Path.home()).expanduser()
        if not self.current_dir.exists():
            self.current_dir = Path.home()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        nav = QHBoxLayout()
        self.back_btn = QPushButton("←")
        self.forward_btn = QPushButton("→")
        self.up_btn = QPushButton("↑")
        for b in (self.back_btn, self.forward_btn, self.up_btn):
            b.setFixedWidth(38)
            nav.addWidget(b)
        self.path_edit = QLineEdit(str(self.current_dir))
        nav.addWidget(self.path_edit, 1)
        go_btn = QPushButton("Go")
        go_btn.setFixedWidth(52)
        nav.addWidget(go_btn)
        layout.addLayout(nav)

        body = QHBoxLayout()
        self.places = QListWidget()
        self.places.setFixedWidth(180)
        self.places.setObjectName("places")
        self.populate_places()
        self.places.itemClicked.connect(self.open_place)
        body.addWidget(self.places)

        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.SingleSelection)
        body.addWidget(self.list, 1)
        layout.addLayout(body, 1)

        bottom = QHBoxLayout()
        bottom.addWidget(QLabel("File name:"))
        self.file_name = QLineEdit()
        bottom.addWidget(self.file_name, 1)
        self.open_btn = QPushButton("Open")
        self.cancel_btn = QPushButton("Cancel")
        bottom.addWidget(self.open_btn)
        bottom.addWidget(self.cancel_btn)
        layout.addLayout(bottom)

        hint = QLabel("Audio Files (*.wav, *.mp3, *.flac, *.aiff, *.aif)")
        hint.setObjectName("muted")
        layout.addWidget(hint)

        self.back_btn.clicked.connect(self.go_back)
        self.forward_btn.clicked.connect(self.go_forward)
        self.up_btn.clicked.connect(self.go_up)
        go_btn.clicked.connect(lambda: self.navigate(Path(self.path_edit.text()), push=True))
        self.list.itemDoubleClicked.connect(self.open_item)
        self.list.itemClicked.connect(self.select_item)
        self.open_btn.clicked.connect(self.accept_selection)
        self.cancel_btn.clicked.connect(self.reject)
        self.refresh()

    def populate_places(self):
        self.places.clear()
        home = Path.home()
        places = [
            ("This PC", home),
            ("Desktop", home / "Desktop"),
            ("Documents", home / "Documents"),
            ("Downloads", home / "Downloads"),
            ("Music", home / "Music"),
            ("Videos", home / "Videos"),
        ]

        # Add available drives on Windows.
        try:
            import string
            for letter in string.ascii_uppercase:
                drive = Path(f"{letter}:/")
                if drive.exists():
                    places.append((f"Local Disk ({letter}:)", drive))
        except Exception:
            pass

        seen = set()
        for label, path in places:
            key = str(path).lower()
            if key in seen:
                continue
            seen.add(key)
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, str(path))
            self.places.addItem(item)

    def open_place(self, item):
        path = Path(item.data(Qt.UserRole))
        if path.exists():
            self.navigate(path, push=True)

    def refresh(self):
        self.path_edit.setText(str(self.current_dir))
        self.list.clear()
        self.back_btn.setEnabled(bool(self.history))
        self.forward_btn.setEnabled(bool(self.forward_stack))
        self.up_btn.setEnabled(self.current_dir.parent != self.current_dir)
        try:
            entries = list(self.current_dir.iterdir())
        except Exception as e:
            QMessageBox.warning(self, "Folder error", f"Could not open folder:\n{e}")
            return
        folders = sorted([p for p in entries if p.is_dir()], key=lambda p: p.name.lower())
        files = sorted([p for p in entries if p.is_file() and p.suffix.lower() in self.AUDIO_EXTS], key=lambda p: p.name.lower())
        for p in folders:
            item = QListWidgetItem("📁  " + p.name)
            item.setData(Qt.UserRole, str(p))
            item.setData(Qt.UserRole + 1, "folder")
            self.list.addItem(item)
        for p in files:
            item = QListWidgetItem("🎵  " + p.name)
            item.setData(Qt.UserRole, str(p))
            item.setData(Qt.UserRole + 1, "file")
            self.list.addItem(item)

    def navigate(self, path, push=True):
        path = Path(path).expanduser()
        if not path.exists() or not path.is_dir():
            QMessageBox.warning(self, "Folder not found", "That folder does not exist.")
            return
        if push:
            self.history.append(self.current_dir)
            self.forward_stack.clear()
        self.current_dir = path
        self.refresh()

    def go_back(self):
        if self.history:
            self.forward_stack.append(self.current_dir)
            self.current_dir = self.history.pop()
            self.refresh()

    def go_forward(self):
        if self.forward_stack:
            self.history.append(self.current_dir)
            self.current_dir = self.forward_stack.pop()
            self.refresh()

    def go_up(self):
        parent = self.current_dir.parent
        if parent != self.current_dir:
            self.navigate(parent, push=True)

    def select_item(self, item):
        if item.data(Qt.UserRole + 1) == "file":
            self.file_name.setText(Path(item.data(Qt.UserRole)).name)

    def open_item(self, item):
        path = Path(item.data(Qt.UserRole))
        if item.data(Qt.UserRole + 1) == "folder":
            self.navigate(path, push=True)
        else:
            self.selected_file = path
            self.accept()

    def accept_selection(self):
        name = self.file_name.text().strip()
        if not name:
            item = self.list.currentItem()
            if item and item.data(Qt.UserRole + 1) == "file":
                self.selected_file = Path(item.data(Qt.UserRole))
                self.accept()
                return
            QMessageBox.information(self, "Choose audio", "Select a WAV, MP3, FLAC, AIFF, or AIF file first.")
            return
        path = self.current_dir / name
        if path.exists() and path.suffix.lower() in self.AUDIO_EXTS:
            self.selected_file = path
            self.accept()
        else:
            QMessageBox.warning(self, "Invalid audio file", "Choose an existing audio file with a supported audio extension.")

class StatsTrendWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.beats = []
        self.year = None
        self.setMinimumHeight(320)

    def set_data(self, beats, year=None):
        self.beats = beats
        years = self.available_years()
        self.year = year or (years[-1] if years else None)
        self.update()

    def available_years(self):
        years = []
        for b in self.beats:
            d = str(getattr(b, "date", "") or "")
            if len(d) >= 4 and d[:4].isdigit():
                years.append(int(d[:4]))
        return sorted(set(years))

    def month_counts(self):
        counts = [0] * 12
        if not self.year:
            return counts
        for b in self.beats:
            d = str(getattr(b, "date", "") or "")
            try:
                y = int(d[:4]); m = int(d[5:7])
                if y == self.year and 1 <= m <= 12:
                    counts[m-1] += 1
            except Exception:
                pass
        return counts

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(12, 12, -12, -12)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#0d1625"))
        p.drawRoundedRect(r, 16, 16)
        p.setPen(QColor(TEXT))
        p.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title = f"Beat creation trend for {self.year}" if self.year else "Beat creation trend"
        p.drawText(r.adjusted(20, 14, -20, -10), Qt.AlignTop | Qt.AlignLeft, title)

        plot = r.adjusted(54, 64, -30, -54)
        p.setPen(QPen(QColor("#263248"), 1))
        p.drawLine(plot.left(), plot.bottom(), plot.right(), plot.bottom())
        p.drawLine(plot.left(), plot.top(), plot.left(), plot.bottom())

        counts = self.month_counts()
        max_val = max(counts) if counts else 0
        if max_val == 0:
            p.setPen(QColor(MUTED))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(plot, Qt.AlignCenter, "No beat dates recorded for this year.")
            p.end()
            return

        points = []
        for i, v in enumerate(counts):
            x = plot.left() + int(i * plot.width() / 11)
            y = plot.bottom() - int((v / max_val) * max(1, plot.height() - 20))
            points.append((x, y, v))

        p.setPen(QPen(QColor(PURPLE), 3))
        for a, b in zip(points[:-1], points[1:]):
            p.drawLine(a[0], a[1], b[0], b[1])

        months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
        p.setFont(QFont("Segoe UI", 8))
        for i, (x, y, v) in enumerate(points):
            p.setBrush(QColor(PURPLE))
            p.setPen(QPen(QColor("#ffffff"), 1))
            p.drawEllipse(x-5, y-5, 10, 10)
            p.setPen(QColor(TEXT))
            if v > 0:
                p.drawText(x-15, y-24, 30, 18, Qt.AlignCenter, str(v))
            p.setPen(QColor(MUTED))
            p.drawText(x-18, plot.bottom()+8, 36, 18, Qt.AlignCenter, months[i])
        p.end()

class StatisticsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.beats = []
        self.selected_year = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        header = QLabel("Statistics")
        header.setObjectName("section")
        header.setFont(QFont("Segoe UI", 24, QFont.Bold))
        layout.addWidget(header)

        self.cards = QHBoxLayout()
        layout.addLayout(self.cards)
        self.chart = StatsTrendWidget()
        layout.addWidget(self.chart, 1)

        base = QFrame()
        base.setObjectName("filterBox")
        bl = QVBoxLayout(base)
        bl.setContentsMargins(12, 12, 12, 12)
        bl.addWidget(QLabel("Year"))
        self.year_row = QHBoxLayout()
        bl.addLayout(self.year_row)
        layout.addWidget(base)

    def available_years(self):
        years = []
        for b in self.beats:
            d = str(getattr(b, "date", "") or "")
            if len(d) >= 4 and d[:4].isdigit():
                years.append(int(d[:4]))
        return sorted(set(years))

    def set_beats(self, beats):
        self.beats = beats
        years = self.available_years()
        if self.selected_year not in years:
            self.selected_year = years[-1] if years else None
        self.rebuild_cards()
        self.rebuild_year_tiles()
        self.chart.set_data(self.beats, self.selected_year)

    def rebuild_cards(self):
        while self.cards.count():
            item = self.cards.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        total = len(self.beats)
        beats_with_audio = sum(1 for b in self.beats if str(getattr(b, "audio", "") or "").strip())
        seconds = beats_with_audio * 10
        genres = len({g.strip().lower() for b in self.beats for g in str(b.genre).split(",") if g.strip()})
        years = len(self.available_years())
        for title, value, sub in [
            ("Total Beats", total, "Saved in catalog"),
            ("Audio Recorded", f"{seconds}s", f"{beats_with_audio} beat(s) with audio"),
            ("Genres", genres, "Unique genre labels"),
            ("Years", years, "Date range in catalog"),
        ]:
            card = QFrame()
            card.setObjectName("panel")
            card.setMinimumHeight(96)
            cv = QVBoxLayout(card)
            cv.setContentsMargins(16, 12, 16, 12)
            lab = QLabel(title); lab.setObjectName("muted")
            val = QLabel(str(value)); val.setFont(QFont("Segoe UI", 22, QFont.Bold))
            small = QLabel(sub); small.setObjectName("purple")
            cv.addWidget(lab); cv.addWidget(val); cv.addWidget(small)
            self.cards.addWidget(card)

    def rebuild_year_tiles(self):
        while self.year_row.count():
            item = self.year_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        years = self.available_years()
        if not years:
            empty = QLabel("No valid dates yet.")
            empty.setObjectName("muted")
            self.year_row.addWidget(empty)
            self.year_row.addStretch()
            return
        for y in years:
            b = QPushButton(str(y))
            b.setCheckable(True)
            b.setChecked(y == self.selected_year)
            b.setObjectName("primary" if y == self.selected_year else "")
            b.clicked.connect(lambda checked=False, yr=y: self.select_year(yr))
            self.year_row.addWidget(b)
        self.year_row.addStretch()

    def select_year(self, year):
        self.selected_year = year
        self.rebuild_year_tiles()
        self.chart.set_data(self.beats, self.selected_year)

class AboutPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 26, 26, 26)
        layout.setSpacing(16)
        title = QLabel("About BeatVault")
        title.setObjectName("section")
        title.setFont(QFont("Segoe UI", 26, QFont.Bold))
        layout.addWidget(title)

        body = QTextEdit()
        body.setReadOnly(True)
        body.setPlainText(
            "BeatVault is a Windows beat cataloging application designed for producers, songwriters, and engineers who need a fast way to organize, preview, document, and export beat ideas.\n\n"
            "The app combines beat metadata management with short audio capture, waveform preview, searchable tags, CSV export, and local backup support. It is built to help you keep production ideas organized before they become full sessions, placements, or releases.\n\n"
            "Core capabilities:\n"
            "• Catalog beats by name, date, vibe, genre, BPM, key, tags, and notes.\n"
            "• Record short snippets from Windows output loopback or supported audio-interface inputs.\n"
            "• Attach existing WAV, MP3, FLAC, AIFF, or AIF files.\n"
            "• Preview audio directly from the catalog with a playhead indicator.\n"
            "• Search and filter the catalog in real time.\n"
            "• Export metadata to CSV for archiving, sharing, or spreadsheet workflows.\n"
            "• Create backups to a OneDrive or Google Drive synced folder.\n\n"
            "Audio interface note:\n"
            "BeatVault can record from devices exposed to Windows through WASAPI/WDM and from ASIO devices when the Python audio backend exposes them. Some dedicated ASIO drivers are not visible to Python/PortAudio. In that case, use your interface loopback input, Windows output loopback, or a virtual routing tool such as VB-CABLE or VoiceMeeter.\n\n"
            "BeatVault Python Edition"
        )
        layout.addWidget(body, 1)


class ListManagementPage(QWidget):
    def __init__(self, title, subtitle, parent=None):
        super().__init__(parent)
        self.title_text = title
        self.subtitle_text = subtitle
        self.items = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(14)
        title_lbl = QLabel(title)
        title_lbl.setObjectName("section")
        title_lbl.setFont(QFont("Segoe UI", 24, QFont.Bold))
        layout.addWidget(title_lbl)
        sub = QLabel(subtitle)
        sub.setWordWrap(True)
        sub.setObjectName("muted")
        layout.addWidget(sub)

        self.search = QLineEdit()
        self.search.setPlaceholderText(f"Search {title.lower()}...")
        self.search.textChanged.connect(self.refresh)
        layout.addWidget(self.search)

        self.list = QListWidget()
        layout.addWidget(self.list, 1)

        self.summary = QLabel("")
        self.summary.setObjectName("purple")
        layout.addWidget(self.summary)

    def set_items(self, items):
        self.items = sorted([str(x).strip() for x in items if str(x).strip()], key=lambda s: s.lower())
        self.refresh()

    def refresh(self):
        q = self.search.text().strip().lower()
        self.list.clear()
        shown = 0
        for item in self.items:
            if q and q not in item.lower():
                continue
            self.list.addItem(item)
            shown += 1
        self.summary.setText(f"{shown} shown / {len(self.items)} total")

class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 26, 26, 26)
        layout.setSpacing(14)
        title = QLabel("Settings")
        title.setObjectName("section")
        title.setFont(QFont("Segoe UI", 24, QFont.Bold))
        layout.addWidget(title)
        txt = QTextEdit()
        txt.setReadOnly(True)
        txt.setPlainText(
            "Audio and catalog settings\\n\\n"
            "Recording sources available in BeatVault:\\n"
            "• Windows Output Loopback: records the selected Windows playback device.\\n"
            "• Audio Interface / Mic Input: records supported WDM/WASAPI inputs such as USB microphones, Focusrite inputs, Focusrite loopback channels, VB-CABLE, or VoiceMeeter.\\n"
            "• ASIO Input (if available): appears only if your Python audio backend exposes ASIO devices. Some ASIO drivers are not visible to Python.\\n\\n"
            "Recommended Focusrite setup:\\n"
            "1. Install Focusrite Control and the Focusrite USB driver.\\n"
            "2. Enable Loopback if your interface supports it.\\n"
            "3. In BeatVault, choose Audio Interface / Mic Input and select the Focusrite loopback/input device.\\n"
            "4. If ASIO does not appear, use the WDM/Loopback device or a virtual cable.\\n\\n"
            "Backup/export:\\n"
            "Use Backup / Export to save the catalog and audio snippets to a OneDrive or Google Drive synced folder."
        )
        layout.addWidget(txt, 1)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("BeatVault"); self.beats=[]; self.selected=0; self.rec=Recorder(); self.current_audio=""
        self.rec.done.connect(self.on_record_done); self.rec.level.connect(self.on_level); self.rec.error.connect(lambda m: QMessageBox.warning(self,"Recording error",m))
        self.playing_row = None; self.playing_file = None; self.play_start = 0; self.play_duration = 0; self.preview_btns = {}; self.preview_heads = {}; self.filtered_indices = []; self.playback_timer = QTimer(self); self.playback_timer.timeout.connect(self.check_playback); self.build(); self.apply_responsive_startup_size(); self.load(); self.refresh_table()
    def build(self):
        root=QWidget(); self.setCentralWidget(root); main=QHBoxLayout(root); main.setContentsMargins(10,8,10,10); main.setSpacing(0)
        splitter = QSplitter(Qt.Horizontal); splitter.setChildrenCollapsible(False); main.addWidget(splitter)
        side=QFrame(); side.setObjectName("sidebar"); side.setMinimumWidth(160); side.setMaximumWidth(190); sv=QVBoxLayout(side); sv.setContentsMargins(0,10,0,10); sv.setSpacing(10)
        brand=QHBoxLayout(); brand.addWidget(QLabel("▮▮▮")); title=QLabel("Beat<span style='color:#c23dff'>Vault</span>"); title.setTextFormat(Qt.RichText); title.setFont(QFont("Segoe UI",18,QFont.Bold)); brand.addWidget(title); brand.addStretch(); sv.addLayout(brand)
        self.nav_buttons = {}
        for name,ic,active in [("Library","music",True),("New Beat","plus",False),("Categories","folder",False),("Tags","tag",False),("Statistics","wave",False),("Settings","gear",False),("About","plus",False)]:
            b=QPushButton(name)
            b.setIcon(icon_pix(ic))
            b.setIconSize(QSize(22,22))
            b.setObjectName("navActive" if active else "nav")
            b.setFixedHeight(42)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda checked=False, page=name: self.handle_nav(page))
            self.nav_buttons[name] = b
            sv.addWidget(b)
        sv.addStretch(); backup_box=QFrame(); backup_box.setObjectName("storage"); st=QVBoxLayout(backup_box); st.setContentsMargins(12,12,12,12); exp=QPushButton("Backup / Export"); exp.setIcon(icon_pix("folder")); exp.clicked.connect(self.backup_catalog); st.addWidget(exp); sv.addWidget(backup_box)
        center=QFrame(); center.setObjectName("panel"); center.setMinimumWidth(300); center.setMaximumWidth(410); cv=QVBoxLayout(center); cv.setContentsMargins(14,10,14,10); cv.setSpacing(5)
        head=QLabel("Beat Details"); head.setObjectName("section"); cv.addWidget(head)
        self.name=QLineEdit("AMPIANO"); self.date=QLineEdit("2026-05-08"); self.vibe=QComboBox(); self.vibe.setEditable(True); self.vibe.addItems(["CHILL, HAPPY, DANCE","DARK, ENERGY","WORSHIP, SOULFUL"]); self.genre=QComboBox(); self.genre.setEditable(True); self.genre.addItems(["Amapiano, Afropiano, Afrobeats","Trap, Hip-Hop","CCM, Gospel"])
        self.bpm=QLineEdit("113"); self.key=QComboBox(); self.key.addItems(["A","A#","B","C","C#","D","D#","E","F","F#","G","G#"]); self.key_mode=QComboBox(); self.key_mode.addItems(["Maj","Min"]); self.tags=QComboBox(); self.tags.setEditable(True); self.tags.addItems(["Amapiano, Afropiano, Afrobeats"]); self.notes=QTextEdit("Smooth Amapiano vibe with log drums and airy\nmelodies."); self.notes.setFixedHeight(54)
        def label(t): l=QLabel(t); l.setObjectName("small"); return l
        cv.addWidget(label("Beat Name")); cv.addWidget(self.name); cv.addWidget(label("Date")); cv.addWidget(self.date); cv.addWidget(label("Vibe")); cv.addWidget(self.vibe); cv.addWidget(label("Genre")); cv.addWidget(self.genre)
        row=QHBoxLayout(); left=QVBoxLayout(); keyroot=QVBoxLayout(); keymode=QVBoxLayout(); left.addWidget(label("BPM")); left.addWidget(self.bpm); keyroot.addWidget(label("Key")); keyroot.addWidget(self.key); keymode.addWidget(label("Mode")); keymode.addWidget(self.key_mode); row.addLayout(left,2); row.addLayout(keyroot,1); row.addLayout(keymode,1); cv.addLayout(row)
        cv.addWidget(label("Tags")); cv.addWidget(self.tags); cv.addWidget(label("Notes")); cv.addWidget(self.notes); count=QLabel("48 / 500"); count.setAlignment(Qt.AlignRight); count.setObjectName("muted"); cv.addWidget(count)
        cv.addSpacing(6); cv.addWidget(head2:=QLabel("Audio Capture")); head2.setObjectName("section")
        cv.addWidget(label("Recording Source")); self.source_mode=QComboBox(); self.source_mode.addItems(["Windows Output Loopback", "Audio Interface / Mic Input", "ASIO Input (if available)"]); self.source_mode.currentIndexChanged.connect(self.populate_devices); cv.addWidget(self.source_mode)
        cv.addWidget(label("Input Device")); devrow=QHBoxLayout(); self.device=QComboBox(); self.populate_devices(); refresh=QPushButton("⟳"); refresh.setFixedWidth(34); refresh.clicked.connect(self.populate_devices); devrow.addWidget(self.device); devrow.addWidget(refresh); cv.addLayout(devrow)
        audiorow=QHBoxLayout(); self.wave=WaveformWidget(); self.meter=LevelMeter(); audiorow.addWidget(self.wave); audiorow.addWidget(self.meter); cv.addLayout(audiorow)
        btns=QHBoxLayout(); self.record_btn=QPushButton("●  Record 10 sec"); self.record_btn.setObjectName("primary"); self.record_btn.clicked.connect(self.start_record); attach=QPushButton("🔗  Attach Existing Audio"); attach.clicked.connect(self.attach_audio); self.form_play_btn=QPushButton("▶  Play"); self.form_play_btn.clicked.connect(lambda: self.toggle_play_file(self.file.text(), None, self.form_play_btn)); self.stop_btn=QPushButton("■  Stop"); self.stop_btn.clicked.connect(self.stop_all_audio); btns.addWidget(self.record_btn); btns.addWidget(attach); btns.addWidget(self.form_play_btn); btns.addWidget(self.stop_btn); cv.addLayout(btns)
        cv.addWidget(label("Audio File")); filerow=QHBoxLayout(); self.file=QLineEdit("audio\\AMPIANO_20260508_180237.wav"); ok=QLabel("●"); ok.setStyleSheet(f"color:{GREEN}; font-size:22px"); filerow.addWidget(self.file); filerow.addWidget(ok); cv.addLayout(filerow)
        bottom=QHBoxLayout(); save=QPushButton("Save Beat"); save.setIcon(icon_pix("save")); save.setObjectName("primaryBig"); save.clicked.connect(self.save_current); new=QPushButton("New Beat"); new.setIcon(icon_pix("plus")); new.clicked.connect(self.new_beat); delete=QPushButton("Delete Beat"); delete.setIcon(icon_pix("trash",RED)); delete.setObjectName("danger"); delete.clicked.connect(self.delete_current); bottom.addWidget(save); bottom.addWidget(new); bottom.addWidget(delete); cv.addLayout(bottom)
        right=QFrame(); right.setObjectName("tablepanel"); right.setMinimumWidth(480); rv=QVBoxLayout(right); rv.setContentsMargins(0,0,0,0); rv.setSpacing(0)
        top=QHBoxLayout(); top.setContentsMargins(12,6,8,6); self.top_controls=[]; self.search=QLineEdit(); self.search.setPlaceholderText("Search beats..."); self.search.setMinimumWidth(220); self.search.addAction(icon_pix("search",MUTED), QLineEdit.LeadingPosition); self.search.textChanged.connect(self.apply_search_filters); clear_filters=QPushButton("Clear Filters"); clear_filters.clicked.connect(self.clear_search_filters); export=QPushButton("Export CSV"); export.setIcon(icon_pix("export")); export.setObjectName("export"); export.clicked.connect(self.export_csv); top.addStretch(1); top.addWidget(self.search, 2); top.addWidget(clear_filters); top.addWidget(export); self.top_controls=[self.search, clear_filters, export]; rv.addLayout(top)
        filter_box=QFrame(); filter_box.setObjectName("filterBox"); fl=QHBoxLayout(filter_box); fl.setContentsMargins(12,0,12,8); fl.setSpacing(6)
        self.filter_date=QLineEdit(); self.filter_date.setPlaceholderText("Date")
        self.filter_vibe=QLineEdit(); self.filter_vibe.setPlaceholderText("Vibe")
        self.filter_genre=QLineEdit(); self.filter_genre.setPlaceholderText("Genre")
        self.filter_bpm=QLineEdit(); self.filter_bpm.setPlaceholderText("BPM")
        self.filter_key=QLineEdit(); self.filter_key.setPlaceholderText("Key")
        self.filter_tags=QLineEdit(); self.filter_tags.setPlaceholderText("Tags")
        for w in [self.filter_date,self.filter_vibe,self.filter_genre,self.filter_bpm,self.filter_key,self.filter_tags]:
            w.setMaximumWidth(135); w.textChanged.connect(self.apply_search_filters); fl.addWidget(w)
        fl.addStretch(1); self.filter_box=filter_box; rv.addWidget(filter_box)
        self.table=QTableWidget(0,10)
        self.table.setHorizontalHeaderLabels(["#","Beat Name","Date","Vibe","Genre","BPM","Key","Tags","Audio","⚙"])
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setShowGrid(False)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.table.setTextElideMode(Qt.ElideRight)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Interactive)
        # Column ratios tuned so the Audio column has enough room for wave + play/pause + stop.
        self.table_column_ratios = [0.04, 0.13, 0.09, 0.13, 0.15, 0.055, 0.05, 0.11, 0.14, 0.095]
        hh.setStretchLastSection(False)
        hh.sectionClicked.connect(self.handle_table_header_clicked)
        self.resize_table_columns()
        self.table.clicked.connect(lambda idx: self.load_filtered_row(idx.row()))
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.open_table_context_menu)
        rv.addWidget(self.table)
        self.stats_page=StatisticsPage(); self.stats_page.hide(); rv.addWidget(self.stats_page)
        self.about_page=AboutPage(); self.about_page.hide(); rv.addWidget(self.about_page)
        self.categories_page=ListManagementPage("Categories", "Genres and categories found in your saved beat catalog."); self.categories_page.hide(); rv.addWidget(self.categories_page)
        self.tags_page=ListManagementPage("Tags", "Tags found in your saved beat catalog."); self.tags_page.hide(); rv.addWidget(self.tags_page)
        self.settings_page=SettingsPage(); self.settings_page.hide(); rv.addWidget(self.settings_page)
        foot=QHBoxLayout(); foot.setContentsMargins(16,12,16,12); self.count=QLabel("1 beat"); self.dur=QLabel("Total Duration: 0:10"); self.dur.setObjectName("purple"); foot.addWidget(self.count); foot.addStretch(); foot.addWidget(self.dur); self.footer_widgets=[self.count,self.dur]; rv.addLayout(foot)
        center_scroll = QScrollArea(); center_scroll.setWidgetResizable(True); center_scroll.setFrameShape(QFrame.NoFrame); center_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); center_scroll.setWidget(center); center_scroll.setMinimumWidth(300); center_scroll.setMaximumWidth(410)
        splitter.addWidget(side); splitter.addWidget(center_scroll); splitter.addWidget(right); splitter.setStretchFactor(0, 0); splitter.setStretchFactor(1, 0); splitter.setStretchFactor(2, 1); splitter.setSizes([175, 390, 1100]); self.main_splitter = splitter
        self.statusBar().showMessage("  ✓   Beat saved successfully.")
        self.setStyleSheet(STYLE)

    def apply_responsive_startup_size(self):
        screen = QApplication.primaryScreen()
        if not screen:
            self.resize(1280, 820)
            return
        geo = screen.availableGeometry()
        width = max(1050, int(geo.width() * 0.96))
        height = max(680, int(geo.height() * 0.94))
        width = min(width, 1650)
        height = min(height, 1000)
        self.resize(width, height)
        if geo.width() < 1600 or geo.height() < 900:
            self.showMaximized()
        QTimer.singleShot(0, self.resize_table_columns)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self.resize_table_columns)

    def resize_table_columns(self):
        if not hasattr(self, "table"):
            return
        total = max(600, self.table.viewport().width() - 8)
        ratios = getattr(self, "table_column_ratios", [0.04,0.13,0.09,0.13,0.15,0.055,0.05,0.11,0.19,0.045])
        # Keep the audio controls visible even on smaller screens/DPI scaling.
        min_widths = [30, 84, 68, 82, 90, 44, 38, 72, 142, 32]
        widths = [max(min_widths[i], int(total * ratios[i])) for i in range(10)]
        extra = total - sum(widths)
        if extra > 0:
            widths[8] += int(extra * 0.55)
            widths[4] += extra - int(extra * 0.55)
        for i, w in enumerate(widths):
            self.table.setColumnWidth(i, w)

    def handle_nav(self, page):
        if page == "Library":
            self.show_library_page()
            self.statusBar().showMessage("  Library view selected.")
            return
        if page == "New Beat":
            self.new_beat()
            return
        if page == "Categories":
            self.show_categories_page()
            return
        if page == "Tags":
            self.show_tags_page()
            return
        if page == "Statistics":
            self.show_statistics_page()
            return
        if page == "Settings":
            self.show_settings_page()
            return
        if page == "About":
            self.show_about_page()
            return

    def set_active_nav(self, page):
        for name, btn in getattr(self, "nav_buttons", {}).items():
            btn.setObjectName("navActive" if name == page else "nav")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def hide_content_pages(self):
        if hasattr(self, "stats_page"): self.stats_page.hide()
        if hasattr(self, "about_page"): self.about_page.hide()
        if hasattr(self, "categories_page"): self.categories_page.hide()
        if hasattr(self, "tags_page"): self.tags_page.hide()
        if hasattr(self, "settings_page"): self.settings_page.hide()

    def hide_library_controls(self):
        for w in getattr(self, "top_controls", []):
            w.hide()
        if hasattr(self, "filter_box"): self.filter_box.hide()
        if hasattr(self, "table"): self.table.hide()
        for w in getattr(self, "footer_widgets", []):
            w.hide()

    def show_library_page(self):
        self.set_active_nav("Library")
        for w in getattr(self, "top_controls", []):
            w.show()
        if hasattr(self, "filter_box"): self.filter_box.show()
        if hasattr(self, "table"): self.table.show()
        for w in getattr(self, "footer_widgets", []):
            w.show()
        self.hide_content_pages()
        self.refresh_table()

    def show_statistics_page(self):
        self.set_active_nav("Statistics")
        self.hide_library_controls()
        self.hide_content_pages()
        self.stats_page.set_beats(self.beats)
        self.stats_page.show()
        self.statusBar().showMessage("  Statistics page selected.")

    def show_about_page(self):
        self.set_active_nav("About")
        self.hide_library_controls()
        self.hide_content_pages()
        self.about_page.show()
        self.statusBar().showMessage("  About page selected.")

    def show_categories_page(self):
        self.set_active_nav("Categories")
        self.hide_library_controls()
        self.hide_content_pages()
        cats = sorted({g.strip() for b in self.beats for g in str(b.genre).split(",") if g.strip()}, key=lambda s: s.lower())
        self.categories_page.set_items(cats)
        self.categories_page.show()
        self.statusBar().showMessage("  Categories page selected.")

    def show_tags_page(self):
        self.set_active_nav("Tags")
        self.hide_library_controls()
        self.hide_content_pages()
        tags = sorted({t.strip() for b in self.beats for t in str(b.tags).split(",") if t.strip()}, key=lambda s: s.lower())
        self.tags_page.set_items(tags)
        self.tags_page.show()
        self.statusBar().showMessage("  Tags page selected.")

    def show_settings_page(self):
        self.set_active_nav("Settings")
        self.hide_library_controls()
        self.hide_content_pages()
        self.settings_page.show()
        self.statusBar().showMessage("  Settings page selected.")

    def new_beat(self):
        self.stop_all_audio(silent=True)
        self.selected = len(self.beats)
        self.name.setText("")
        self.date.setText(datetime.now().strftime("%Y-%m-%d"))
        self.vibe.setCurrentText("")
        self.genre.setCurrentText("")
        self.bpm.setText("")
        self.key.setCurrentText("C# Min")
        self.tags.setCurrentText("")
        self.notes.setPlainText("")
        self.file.setText("")
        self.wave.set_samples(np.zeros(800))
        self.meter.set_level(0)
        self.statusBar().showMessage("  +   New beat form ready. Fill it in and click Save Beat.")

    def populate_devices(self):
        self.device.clear()
        mode = self.source_mode.currentText() if hasattr(self, "source_mode") else "Windows Output Loopback"

        if mode.startswith("ASIO"):
            try:
                hostapis = sd.query_hostapis()
                devices = sd.query_devices()
                found = False
                for idx, dev in enumerate(devices):
                    if int(dev.get("max_input_channels", 0)) <= 0:
                        continue
                    host_name = hostapis[int(dev.get("hostapi", 0))].get("name", "")
                    if "ASIO" in host_name.upper():
                        name = f"{idx} | {dev.get('name')} [{host_name}] ({int(dev.get('max_input_channels', 0))} in)"
                        self.device.addItem(name, idx)
                        found = True
                if not found:
                    self.device.addItem("No ASIO input found. Install Focusrite ASIO driver or use WDM/Loopback.", "")
            except Exception as e:
                self.device.addItem(f"ASIO scan failed: {e}", "")

        elif mode.startswith("Audio Interface"):
            try:
                hostapis = sd.query_hostapis()
                for idx, dev in enumerate(sd.query_devices()):
                    if int(dev.get("max_input_channels", 0)) > 0:
                        host_name = hostapis[int(dev.get("hostapi", 0))].get("name", "")
                        name = f"{idx} | {dev.get('name')} [{host_name}] ({int(dev.get('max_input_channels', 0))} in)"
                        self.device.addItem(name, idx)
            except Exception as e:
                self.device.addItem(f"Input device scan failed: {e}", "")
        else:
            try:
                for i,s in enumerate(sc.all_speakers()):
                    self.device.addItem(f"{i} | {s.name}", s.name)
            except Exception:
                self.device.addItem("Default Windows output", "")

    def start_record(self):
        mode_label = self.source_mode.currentText() if hasattr(self, "source_mode") else "Windows Output Loopback"
        device_id = self.device.currentData()
        if device_id is None:
            device_id = self.device.currentText()

        if mode_label.startswith("ASIO") and (device_id in ("", None)):
            QMessageBox.warning(
                self,
                "ASIO device not available",
                "No ASIO input device is available through Python on this PC.\n\n"
                "Try one of these instead:\n"
                "1. Audio Interface / Mic Input using the Focusrite WDM input or Loopback input.\n"
                "2. Windows Output Loopback.\n"
                "3. VB-CABLE / VoiceMeeter virtual input.\n\n"
                "Native Focusrite ASIO capture is not always exposed by Python PortAudio builds."
            )
            return

        self.wave.recording=True; self.wave.elapsed=0; self.record_btn.setEnabled(False); self.t0=time.time(); self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(120)
        if mode_label.startswith("ASIO"):
            source_mode = "asio"
        elif mode_label.startswith("Audio Interface"):
            source_mode = "input"
        else:
            source_mode = "loopback"
        prefix = self.name.text().strip() or "BEAT"
        self.rec.record(source_mode, device_id, 10, prefix)

    def tick(self): self.wave.elapsed=min(10,time.time()-self.t0); self.wave.update()
    def on_level(self,lvl,data): self.meter.set_level(lvl); self.wave.set_samples(data)
    def on_record_done(self,path,data):
        if hasattr(self,'timer'): self.timer.stop()
        self.wave.recording=False; self.record_btn.setEnabled(True); self.current_audio=path; self.file.setText(os.path.relpath(path,APP_DIR)); self.wave.set_samples(data); self.update_audio_buttons(); self.statusBar().showMessage("  ✓   10 second snippet recorded.")
    def current_key_text(self):
        root = self.key.currentText().strip()
        mode = self.key_mode.currentText().strip() if hasattr(self, "key_mode") else ""
        return f"{root} {mode}".strip()

    def set_key_from_text(self, value):
        value = str(value or "").strip()
        parts = value.split()
        root = parts[0] if parts else ""
        mode = parts[1] if len(parts) > 1 else "Min"
        roots = ["A","A#","B","C","C#","D","D#","E","F","F#","G","G#"]
        if root in roots:
            self.key.setCurrentText(root)
        else:
            self.key.setCurrentText("C#")
        self.key_mode.setCurrentText("Maj" if mode.lower().startswith("maj") else "Min")

    def get_beat(self): return Beat(self.name.text(),self.date.text(),self.vibe.currentText(),self.genre.currentText(),self.bpm.text(),self.current_key_text(),self.tags.currentText(),self.notes.toPlainText(),self.file.text(),"0:10")
    def clear_fields_after_save(self):
        """Clear the beat form after a successful save without deleting the saved beat."""
        self.stop_all_audio(silent=True)
        self.selected = len(self.beats)
        self.name.setText("")
        self.date.setText(datetime.now().strftime("%Y-%m-%d"))
        self.vibe.setCurrentText("")
        self.genre.setCurrentText("")
        self.bpm.setText("")
        self.key.setCurrentText("C#"); self.key_mode.setCurrentText("Min")
        self.tags.setCurrentText("")
        self.notes.setPlainText("")
        self.file.setText("")
        self.current_audio = ""
        self.wave.set_samples(np.zeros(800))
        self.meter.set_level(0)
        self.update_audio_buttons()
    def save_current(self):
        b=self.get_beat()
        if not b.name.strip():
            QMessageBox.warning(self, "Missing beat name", "Enter a beat name before saving.")
            return

        name_key = b.name.strip().lower()
        duplicate_index = next((i for i, existing in enumerate(self.beats) if existing.name.strip().lower() == name_key and i != self.selected), None)
        editing_existing = 0 <= self.selected < len(self.beats)
        creating_new = not editing_existing

        if duplicate_index is not None:
            msg = f'A beat named "{b.name}" already exists. Do you want to overwrite the existing beat?'
            choice = QMessageBox.question(self, "Confirm overwrite", msg, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if choice != QMessageBox.Yes:
                self.statusBar().showMessage("  Save cancelled. Existing beat was not overwritten.")
                return
            # Remove the duplicate and reinsert updated beat at the top.
            self.beats.pop(duplicate_index)
        elif editing_existing:
            # Remove the old position and reinsert updated beat at the top.
            self.beats.pop(self.selected)

        # Latest saved beat is always row 1.
        self.beats.insert(0, b)
        self.selected = 0
        self.persist()
        self.refresh_table()
        self.clear_fields_after_save()
        self.statusBar().showMessage("  ✓   Beat saved successfully. Latest beat moved to the top.")
    def load(self):
        self.beats = []
        try:
            if DB_FILE.exists():
                data = json.loads(DB_FILE.read_text(encoding="utf-8"))
                self.beats = [Beat(**x) for x in data]
        except Exception as e:
            QMessageBox.warning(self, "Catalog load warning", f"Could not load saved catalog:\n{e}")
            self.beats = []
        if not self.beats:
            self.beats = [Beat(audio="audio\\AMPIANO_20260508_180237.wav")]

    def persist(self):
        try:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            AUDIO_DIR.mkdir(parents=True, exist_ok=True)
            EXPORT_DIR.mkdir(parents=True, exist_ok=True)
            DB_FILE.write_text(json.dumps([asdict(b) for b in self.beats], indent=2), encoding="utf-8")
        except Exception as e:
            QMessageBox.warning(self, "Catalog save failed", f"Could not save catalog:\n{e}")
    def closeEvent(self, event):
        self.persist()
        event.accept()

    def refresh_table(self):
        self.apply_search_filters()

    def beat_matches_filters(self, beat):
        def contains(value, needle):
            return needle.lower() in str(value or "").lower()
        q = self.search.text().strip().lower() if hasattr(self, 'search') else ""
        if q:
            all_text = " ".join([beat.name, beat.date, beat.vibe, beat.genre, beat.bpm, beat.key, beat.tags, beat.notes, beat.audio]).lower()
            if q not in all_text:
                return False
        checks = [
            (beat.date, getattr(self, 'filter_date', None)),
            (beat.vibe, getattr(self, 'filter_vibe', None)),
            (beat.genre, getattr(self, 'filter_genre', None)),
            (beat.bpm, getattr(self, 'filter_bpm', None)),
            (beat.key, getattr(self, 'filter_key', None)),
            (beat.tags, getattr(self, 'filter_tags', None)),
        ]
        for value, widget in checks:
            if widget and widget.text().strip() and not contains(value, widget.text().strip()):
                return False
        return True

    def apply_search_filters(self):
        if not hasattr(self, 'table'):
            return
        self.filtered_indices = [i for i, b in enumerate(self.beats) if self.beat_matches_filters(b)]
        self.preview_btns = {}
        self.preview_heads = {}
        self.table.setRowCount(len(self.filtered_indices))
        for display_row, beat_index in enumerate(self.filtered_indices):
            b = self.beats[beat_index]
            vals=[str(display_row+1),b.name,b.date,b.vibe,b.genre,b.bpm,b.key,b.tags,"","⋯"]
            for c,v in enumerate(vals):
                it=QTableWidgetItem(v); it.setForeground(QColor(TEXT)); it.setFlags(it.flags() & ~Qt.ItemIsEditable); self.table.setItem(display_row,c,it)
            self.table.setCellWidget(display_row, 8, self.make_audio_controls(beat_index, b))
            self.table.setRowHeight(display_row, 56)
        shown = len(self.filtered_indices)
        total = len(self.beats)
        if shown == total:
            self.count.setText(f"{total} beat" if total==1 else f"{total} beats")
        else:
            self.count.setText(f"{shown} of {total} beats")
        audio_seconds = sum(10 for idx in self.filtered_indices if str(self.beats[idx].audio or "").strip())
        mins, secs = divmod(audio_seconds, 60)
        self.dur.setText(f"Audio Recorded: {mins}:{secs:02d} ({audio_seconds}s)")
        self.resize_table_columns()

    def clear_search_filters(self):
        self.search.clear()
        for w in [self.filter_date,self.filter_vibe,self.filter_genre,self.filter_bpm,self.filter_key,self.filter_tags]:
            w.clear()
        self.apply_search_filters()

    def make_audio_controls(self, row, beat):
        box = QWidget()
        box.setMinimumWidth(100)
        lay = QHBoxLayout(box); lay.setContentsMargins(3,3,3,3); lay.setSpacing(6)
        play = QPushButton("▶")
        play.setFixedSize(32,32)
        play.setMinimumSize(32,32)
        play.setObjectName("roundBtn")
        stop = QPushButton("■")
        stop.setFixedSize(32,32)
        stop.setMinimumSize(32,32)
        stop.setObjectName("roundBtn")
        play.clicked.connect(lambda checked=False, r=row: self.toggle_play_row(r))
        stop.clicked.connect(self.stop_all_audio)
        head = MiniPlayheadWidget()
        lay.addWidget(play, 0, Qt.AlignVCenter)
        lay.addWidget(stop, 0, Qt.AlignVCenter)
        lay.addWidget(head, 0, Qt.AlignVCenter)
        lay.addStretch(1)
        self.preview_btns[row] = (play, stop)
        self.preview_heads[row] = head
        self.update_audio_buttons()
        return box

    def resolve_audio_path(self, audio_text):
        audio_text = (audio_text or '').strip()
        if not audio_text:
            return None
        path = Path(audio_text)
        if not path.is_absolute():
            path = APP_DIR / path
        return path

    def toggle_play_row(self, row):
        if row >= len(self.beats): return
        self.toggle_play_file(self.beats[row].audio, row, None)

    def toggle_play_file(self, audio_text, row=None, button=None):
        path = self.resolve_audio_path(audio_text)
        if self.playing_file and path and Path(self.playing_file) == path:
            self.stop_all_audio()
            return
        self.stop_all_audio(silent=True)
        if not path or not path.exists():
            QMessageBox.information(self, "Audio file missing", "Attach or record an audio file first.")
            return
        try:
            data, sr = sf.read(str(path), always_2d=True)
            sd.play(data, sr)
            self.playing_row = row
            self.playing_file = str(path)
            self.play_start = time.time()
            self.play_duration = len(data) / float(sr) if sr else 0
            if row is None and hasattr(self, "wave"):
                self.wave.set_samples(data.mean(axis=1) if getattr(data, "ndim", 1) > 1 else data)
                self.wave.set_play_progress(0.0, True)
            self.playback_timer.start(80)
            self.statusBar().showMessage("  ▶   Playing audio preview.")
            self.update_audio_buttons(button)
        except Exception as ex:
            QMessageBox.warning(self, "Playback error", str(ex))

    def stop_all_audio(self, silent=False):
        try: sd.stop()
        except Exception: pass
        self.playback_timer.stop()
        self.playing_row = None
        self.playing_file = None
        if hasattr(self, "wave"):
            self.wave.clear_play_progress()
        for head in getattr(self, "preview_heads", {}).values():
            head.clear()
        self.update_audio_buttons()
        if not silent:
            self.statusBar().showMessage("  ■   Audio stopped.")

    def check_playback(self):
        # sounddevice does not expose a reliable global playback state for all backends,
        # so the UI state is driven by the known file duration.
        if self.playing_file and self.play_duration:
            progress = (time.time() - self.play_start) / self.play_duration
            if self.playing_row is None and hasattr(self, "wave"):
                self.wave.set_play_progress(progress, True)
            for r, head in getattr(self, "preview_heads", {}).items():
                if r == self.playing_row:
                    head.set_progress(progress, True)
                else:
                    head.clear()
            if progress >= 1.0:
                self.stop_all_audio(silent=True)

    def update_audio_buttons(self, form_button=None):
        for r, pair in getattr(self, 'preview_btns', {}).items():
            play, stop = pair
            is_playing = (self.playing_row == r)
            play.setText("Ⅱ" if is_playing else "▶")
            stop.setEnabled(is_playing)
            if r in getattr(self, "preview_heads", {}):
                if not is_playing:
                    self.preview_heads[r].clear()
        if hasattr(self, 'form_play_btn'):
            form_path = self.resolve_audio_path(self.file.text())
            same = bool(form_path and self.playing_file and Path(self.playing_file) == form_path)
            self.form_play_btn.setText("❚❚  Pause" if same else "▶  Play")
            if not same and hasattr(self, "wave"):
                self.wave.clear_play_progress()

    def set_combo_text(self, combo, value):
        if combo.findText(value) < 0 and value:
            combo.addItem(value)
        combo.setCurrentText(value)

    def handle_table_header_clicked(self, section):
        if section == 9:
            QMessageBox.information(
                self,
                "Catalog Options",
                "Right-click any beat row to edit its properties or delete it.\n\nUse the search filters above the table to filter by date, vibe, genre, BPM, key, or tags."
            )

    def backup_catalog(self):
        """Cloud backup setup for OneDrive or Google Drive synced folders."""
        dlg = QDialog(self)
        dlg.setWindowTitle("Cloud Backup Setup")
        dlg.resize(560, 360)
        dlg.setStyleSheet(STYLE)
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        title = QLabel("Link BeatVault backup")
        title.setFont(QFont("Segoe UI", 20, QFont.Bold))
        title.setStyleSheet(f"color:{PURPLE};")
        layout.addWidget(title)

        info = QLabel(
            "Choose or paste the cloud folder where BeatVault should save backup zip files.\n\n"
            "Select a folder inside your OneDrive or Google Drive desktop sync folder. "
            "BeatVault will create a complete backup containing the catalog JSON, audio snippets, and exports."
        )
        info.setWordWrap(True)
        info.setObjectName("muted")
        layout.addWidget(info)

        self._cloud_choice = "OneDrive"
        rb_row = QHBoxLayout()
        one = QRadioButton("OneDrive")
        google = QRadioButton("Google Drive")
        one.setChecked(True)
        group = QButtonGroup(dlg)
        group.addButton(one)
        group.addButton(google)
        rb_row.addWidget(one)
        rb_row.addWidget(google)
        rb_row.addStretch()
        layout.addLayout(rb_row)

        path_row = QHBoxLayout()
        path_box = QLineEdit()
        path_box.setPlaceholderText("Choose your OneDrive or Google Drive synced folder...")
        browse = QPushButton("Browse")
        path_row.addWidget(path_box, 1)
        path_row.addWidget(browse)
        layout.addLayout(path_row)

        def guess_folder():
            home = Path.home()
            candidates = []
            if one.isChecked():
                candidates = [home / "OneDrive", home / "OneDrive - Personal"]
            else:
                candidates = [home / "Google Drive", home / "My Drive", home / "GoogleDrive"]
            for c in candidates:
                if c.exists():
                    path_box.setText(str(c))
                    return

        one.toggled.connect(lambda _: guess_folder())
        google.toggled.connect(lambda _: guess_folder())
        guess_folder()

        def browse_folder():
            # Avoid QFileDialog.getExistingDirectory here because the native Windows
            # folder picker can freeze in packaged PySide apps on some PCs.
            current = path_box.text().strip() or str(Path.home())
            folder, ok = QInputDialog.getText(
                dlg,
                "Enter cloud folder path",
                "Paste or type your OneDrive / Google Drive synced folder path:",
                text=current
            )
            if ok and folder.strip():
                path_box.setText(folder.strip().strip('"'))

        browse.setText("Enter Path")
        browse.clicked.connect(browse_folder)

        buttons = QHBoxLayout()
        cancel = QPushButton("Cancel")
        backup_now = QPushButton("Create Backup Now")
        backup_now.setObjectName("primary")
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(backup_now)
        layout.addLayout(buttons)

        cancel.clicked.connect(dlg.reject)

        def create_backup():
            folder = Path(path_box.text().strip())
            if not folder.exists():
                QMessageBox.warning(dlg, "Folder not found", "Choose an existing OneDrive or Google Drive synced folder.")
                return
            try:
                self.persist()
                dest = folder / f"BeatVault_Backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
                with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
                    if DB_FILE.exists():
                        z.write(DB_FILE, arcname="beatvault_library.json")
                    if AUDIO_DIR.exists():
                        for f in AUDIO_DIR.rglob("*"):
                            if f.is_file():
                                z.write(f, arcname=str(Path("audio") / f.relative_to(AUDIO_DIR)))
                    exports_dir = APP_DIR / "exports"
                    if exports_dir.exists():
                        for f in exports_dir.rglob("*"):
                            if f.is_file():
                                z.write(f, arcname=str(Path("exports") / f.relative_to(exports_dir)))
                QMessageBox.information(dlg, "Backup complete", f"Backup created and will sync through your cloud app:\n{dest}")
                self.statusBar().showMessage(f"  ✓   Cloud backup created: {dest}")
                dlg.accept()
            except Exception as e:
                QMessageBox.warning(dlg, "Backup failed", f"Could not create backup:\n{e}")

        backup_now.clicked.connect(create_backup)
        dlg.exec()

    def open_table_context_menu(self, pos):
        row = self.table.rowAt(pos.y())
        if row < 0 or row >= len(getattr(self, "filtered_indices", [])):
            return
        beat_index = self.filtered_indices[row]
        menu = QMenu(self)
        edit_action = menu.addAction("Edit Properties")
        delete_action = menu.addAction("Delete Beat")
        action = menu.exec(self.table.viewport().mapToGlobal(pos))
        if action == edit_action:
            self.load_row(beat_index)
            self.statusBar().showMessage("  Editing selected beat. Update the fields and click Save Beat.")
        elif action == delete_action:
            self.load_row(beat_index)
            self.delete_current()

    def load_filtered_row(self, display_row):
        if display_row < 0 or display_row >= len(getattr(self, 'filtered_indices', [])):
            return
        self.load_row(self.filtered_indices[display_row])

    def load_row(self,row):
        if row>=len(self.beats): return
        self.selected=row; b=self.beats[row]; self.name.setText(b.name); self.date.setText(b.date); self.set_combo_text(self.vibe,b.vibe); self.set_combo_text(self.genre,b.genre); self.bpm.setText(b.bpm); self.set_key_from_text(b.key); self.set_combo_text(self.tags,b.tags); self.notes.setPlainText(b.notes); self.file.setText(b.audio); self.wave.load_audio_file(b.audio); self.update_audio_buttons()
    def delete_current(self):
        if not self.beats or self.selected < 0 or self.selected >= len(self.beats):
            QMessageBox.information(self, "No beat selected", "Select a beat before deleting.")
            return
        beat_name = self.beats[self.selected].name or "this beat"
        choice = QMessageBox.question(
            self,
            "Confirm delete",
            f'Delete "{beat_name}" from BeatVault? This cannot be undone.',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if choice != QMessageBox.Yes:
            self.statusBar().showMessage("  Delete cancelled.")
            return
        self.stop_all_audio(silent=True)
        self.beats.pop(self.selected)
        self.selected = min(max(0, self.selected - 1), max(0, len(self.beats) - 1))
        self.persist()
        self.refresh_table()
        self.clear_fields_after_save()
        self.statusBar().showMessage("  ✓   Beat deleted.")
    def attach_audio(self):
        start_dir = getattr(self, "_last_attach_dir", str(Path.home()))
        dlg = AttachAudioDialog(start_dir=start_dir, parent=self)
        if dlg.exec() == QDialog.Accepted and dlg.selected_file:
            src = Path(dlg.selected_file)
            self._last_attach_dir = str(src.parent)
            if not src.exists():
                QMessageBox.warning(self, "File not found", "The selected audio file could not be found.")
                return
            try:
                AUDIO_DIR.mkdir(exist_ok=True)
                safe_name = "".join(ch for ch in src.stem if ch.isalnum() or ch in ("_", "-", " ")).strip() or "attached_audio"
                dest = AUDIO_DIR / f"{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{src.suffix.lower()}"
                shutil.copy2(src, dest)
                rel = os.path.relpath(dest, APP_DIR)
                self.file.setText(rel)
                self.wave.load_audio_file(rel)
                self.current_audio = str(dest)
                self.update_audio_buttons()
                self.statusBar().showMessage(f"  ✓   Attached audio: {dest.name}")
            except Exception as e:
                QMessageBox.warning(self, "Attach failed", f"Could not attach audio file:\n{e}")

    def export_csv(self):
        """Export the currently visible/filtered catalog without opening a native file dialog.

        Some Windows builds can freeze when the native Save File dialog is opened from
        a packaged PySide app. To keep the button reliable, BeatVault now exports
        directly to the app's exports folder using a timestamped filename.
        """
        try:
            EXPORT_DIR.mkdir(exist_ok=True)
            f = EXPORT_DIR / f"beatvault_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            rows = [self.beats[i] for i in getattr(self, "filtered_indices", [])] if getattr(self, "filtered_indices", []) else self.beats
            fieldnames = list(asdict(Beat()).keys())
            with open(f, "w", newline="", encoding="utf-8-sig") as fp:
                w = csv.DictWriter(fp, fieldnames=fieldnames)
                w.writeheader()
                for b in rows:
                    w.writerow(asdict(b))
            QMessageBox.information(
                self,
                "Export complete",
                f"Exported {len(rows)} beat(s) to:\n{f}"
            )
            self.statusBar().showMessage(f"  ✓   CSV exported: {f}")
        except Exception as e:
            QMessageBox.warning(self, "Export failed", f"Could not export CSV:\n{e}")

STYLE = f'''
QMainWindow, QWidget {{ background: {BG}; color:{TEXT}; font-family:'Segoe UI'; font-size:13px; }}
#sidebar {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #07111e, stop:1 #0c1421); border-right:1px solid #10192a; }}
#panel, #tablepanel {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #101827, stop:1 #08111e); border:1px solid {BORDER}; border-radius:9px; }}
#section {{ color:{PURPLE}; font-weight:700; }} #small {{ color:white; font-size:12px; }} #muted {{ color:{MUTED}; font-size:12px; }} #purple {{ color:#a970ff; }} #filterBox {{ background:#08111e; border-bottom:1px solid #111b2d; }}
QLineEdit, QComboBox, QTextEdit {{ background:#121b2a; border:1px solid #2a354a; border-radius:7px; padding:5px 8px; color:{TEXT}; }}
QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{ border:1px solid {PURPLE}; }}
QPushButton {{ background:#111a2a; color:{TEXT}; border:1px solid #2b3650; border-radius:7px; padding:6px 9px; }}
QPushButton:hover {{ background:#172338; }}
#nav {{ text-align:left; border:0; padding-left:16px; background:transparent; }}
#navActive {{ text-align:left; padding-left:16px; background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6525bd,stop:1 #261548); border:1px solid #5d2ab7; border-radius:7px; }}
#primary, #primaryBig {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #9b35ff, stop:1 #6118c7); border:1px solid #8c39ff; color:white; }}
#primaryBig {{ font-weight:700; padding:8px; }} #roundBtn {{ border-radius:17px; padding:0; background:#111a2a; border:1px solid #2b3650; }} #roundBtn:disabled {{ color:#6d7488; border-color:#1d2637; }} #danger {{ border:1px solid #a52e36; color:#ff5b5b; }} #export {{ border:1px solid {PURPLE}; }}
#storage {{ background:#101a2b; border-radius:7px; padding:10px; }}
QProgressBar {{ height:8px; background:#1d2739; border:0; border-radius:4px; }} QProgressBar::chunk {{ background:{PURPLE}; border-radius:4px; }}
QTableWidget {{ background:#08111e; border:0; selection-background-color:#311760; color:{TEXT}; }}
QHeaderView::section {{ background:#0c1421; color:white; border:0; border-right:1px solid #121b2c; padding:8px; font-weight:700; }}
QTableWidget::item {{ padding:10px; border:0; }}
QTableWidget::item:selected {{ background:#311760; }}
QScrollArea {{ border:0; background:transparent; }}
QScrollBar:vertical {{ background:#08111e; width:8px; margin:0; }}
QScrollBar::handle:vertical {{ background:#263248; border-radius:4px; }}
QStatusBar {{ background:#07101d; color:{MUTED}; border-top:1px solid #131d2e; }}
'''

if __name__ == "__main__":
    app=QApplication(sys.argv); app.setWindowIcon(icon_pix("wave",PURPLE)); w=MainWindow(); w.show(); sys.exit(app.exec())

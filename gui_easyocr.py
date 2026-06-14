"""
gui_easyocr.py — ImageToText GUI (EasyOCR backend) with drag-and-drop support.
"""

import os
import sys
import threading
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox
    from tkinterdnd2 import TkinterDnD, DND_FILES
    from PIL import Image, ImageTk
    import easyocr
    import numpy as np
except ImportError as e:
    sys.exit(f"Missing dependency: {e}\nRun: pip install -r requirements.txt")

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}
PREVIEW_SIZE = (380, 260)
BG       = "#1e1e2e"
SURFACE  = "#2a2a3e"
ACCENT   = "#7c6af7"
ACCENT_H = "#9a8bff"
TEXT     = "#e0e0f0"
MUTED    = "#888aaa"

LANG_OPTIONS = [
    "kor+chi_tra+eng",
    "kor+chi_tra+jpn+eng",
    "eng",
    "kor",
    "eng+kor",
    "jpn",
    "chi_sim",
    "chi_tra",
    "chi_sim+chi_tra",
]

LANG_MAP = {
    "kor":     "ko",
    "eng":     "en",
    "chi_tra": "ch_tra",
    "chi_sim": "ch_sim",
    "jpn":     "ja",
}

# ch_tra / ch_sim 은 en 하고만 조합 가능 → 별도 그룹으로 분리
_CJK_ONLY = {"ch_tra", "ch_sim"}

_readers: dict[tuple, easyocr.Reader] = {}


def _split_lang_groups(lang: str) -> list[list[str]]:
    """EasyOCR 호환 규칙에 맞게 언어 코드를 그룹으로 분리."""
    codes = [LANG_MAP.get(p, p) for p in lang.split("+")]
    cjk   = [c for c in codes if c in _CJK_ONLY]
    other = [c for c in codes if c not in _CJK_ONLY]

    groups: list[list[str]] = []
    if cjk:
        # ch_tra/ch_sim 그룹: en 포함 필수
        group = cjk + (["en"] if "en" not in cjk else [])
        groups.append(group)
    if other:
        groups.append(other)
    return groups or [codes]


def _get_reader(codes: tuple) -> easyocr.Reader:
    if codes not in _readers:
        _readers[codes] = easyocr.Reader(list(codes), gpu=False)
    return _readers[codes]


def run_ocr(image_path: str, lang: str) -> str:
    """여러 언어 그룹을 나눠 인식한 뒤 결과를 합칩니다."""
    # PIL로 열어 numpy 배열로 변환 — 경로 인코딩 문제 우회
    img_array = np.array(Image.open(image_path).convert("RGB"))

    groups = _split_lang_groups(lang)
    all_results = []
    for group in groups:
        reader = _get_reader(tuple(group))
        all_results.extend(reader.readtext(img_array))

    # bbox y 좌표 기준 정렬 후 텍스트 합치기
    all_results.sort(key=lambda r: r[0][0][1])
    return "\n".join(t for _, t, _ in all_results).strip()


class App(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("ImageToText — EasyOCR")
        self.geometry("640x720")
        self.minsize(520, 580)
        self.configure(bg=BG)
        self.resizable(True, True)

        self._image_path: Path | None = None
        self._tk_image = None
        self._build_ui()

    # ── UI ────────────────────────────────────────────────────

    def _build_ui(self):
        tk.Label(self, text="ImageToText", font=("Segoe UI", 18, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(20, 4))
        tk.Label(self, text="이미지를 드래그하거나 클릭해서 불러오세요",
                 font=("Segoe UI", 10), bg=BG, fg=MUTED).pack(pady=(0, 14))

        # 드롭 영역
        self.drop_frame = tk.Label(
            self,
            text="🖼  이미지를 여기에 드래그\n\n또는 클릭하여 파일 선택",
            font=("Segoe UI", 11),
            bg=SURFACE, fg=MUTED,
            relief="flat", bd=0,
            width=50, height=12,
            cursor="hand2",
        )
        self.drop_frame.pack(padx=24, fill="x")
        self._set_drop_border(False)
        self.drop_frame.drop_target_register(DND_FILES)
        self.drop_frame.dnd_bind("<<Drop>>",      self._on_drop)
        self.drop_frame.dnd_bind("<<DragEnter>>", lambda e: self._set_drop_border(True))
        self.drop_frame.dnd_bind("<<DragLeave>>", lambda e: self._set_drop_border(False))
        self.drop_frame.bind("<Button-1>",        self._on_click_open)

        self.file_label = tk.Label(self, text="", font=("Segoe UI", 9),
                                   bg=BG, fg=MUTED)
        self.file_label.pack(pady=(6, 0))

        # 컨트롤 바
        ctrl = tk.Frame(self, bg=BG)
        ctrl.pack(pady=12, padx=24, fill="x")

        tk.Label(ctrl, text="언어:", font=("Segoe UI", 10),
                 bg=BG, fg=TEXT).pack(side="left")

        self.lang_var = tk.StringVar(value="kor+chi_tra+eng")
        menu = tk.OptionMenu(ctrl, self.lang_var, *LANG_OPTIONS)
        menu.config(font=("Segoe UI", 10), bg=SURFACE, fg=TEXT,
                    activebackground=ACCENT, activeforeground="white",
                    relief="flat", bd=0, highlightthickness=0, padx=8)
        menu["menu"].config(bg=SURFACE, fg=TEXT, font=("Segoe UI", 10))
        menu.pack(side="left", padx=(6, 0))

        self.convert_btn = tk.Button(
            ctrl, text="변환",
            font=("Segoe UI", 11, "bold"),
            bg=ACCENT, fg="white",
            activebackground=ACCENT_H, activeforeground="white",
            relief="flat", bd=0, padx=24, pady=6,
            cursor="hand2",
            command=self._on_convert,
        )
        self.convert_btn.pack(side="right")

        self.status_label = tk.Label(self, text="", font=("Segoe UI", 9),
                                     bg=BG, fg=MUTED)
        self.status_label.pack()

        # 결과 텍스트
        tk.Label(self, text="추출된 텍스트", font=("Segoe UI", 10, "bold"),
                 bg=BG, fg=TEXT).pack(anchor="w", padx=24, pady=(10, 4))

        result_frame = tk.Frame(self, bg=SURFACE)
        result_frame.pack(padx=24, pady=(0, 8), fill="both", expand=True)

        scrollbar = tk.Scrollbar(result_frame)
        scrollbar.pack(side="right", fill="y")

        self.result_text = tk.Text(
            result_frame,
            font=("Malgun Gothic", 11),
            bg=SURFACE, fg=TEXT,
            insertbackground=TEXT,
            relief="flat", bd=0,
            padx=12, pady=10,
            wrap="word",
            yscrollcommand=scrollbar.set,
            state="disabled",
        )
        self.result_text.pack(fill="both", expand=True)
        scrollbar.config(command=self.result_text.yview)

        tk.Button(
            self, text="결과 복사",
            font=("Segoe UI", 9),
            bg=SURFACE, fg=MUTED,
            activebackground=ACCENT, activeforeground="white",
            relief="flat", bd=0, padx=12, pady=4,
            cursor="hand2",
            command=self._copy_result,
        ).pack(anchor="e", padx=24, pady=(0, 16))

    # ── 이벤트 ────────────────────────────────────────────────

    def _set_drop_border(self, active: bool):
        c = ACCENT if active else SURFACE
        self.drop_frame.config(highlightbackground=c, highlightcolor=c,
                               highlightthickness=2)

    def _on_drop(self, event):
        self._set_drop_border(False)
        raw = event.data.strip()
        if raw.startswith("{") and raw.endswith("}"):
            raw = raw[1:-1]
        self._load_image(Path(raw))

    def _on_click_open(self, _=None):
        path = filedialog.askopenfilename(
            title="이미지 파일 선택",
            filetypes=[("이미지 파일", "*.png *.jpg *.jpeg *.bmp *.tiff *.webp"),
                       ("모든 파일", "*.*")],
        )
        if path:
            self._load_image(Path(path))

    def _load_image(self, path: Path):
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            messagebox.showerror("오류", f"지원하지 않는 형식: {path.suffix}")
            return
        self._image_path = path
        self.file_label.config(text=path.name, fg=TEXT)
        self._set_status("")
        self._clear_result()
        try:
            img = Image.open(path)
            img.thumbnail(PREVIEW_SIZE, Image.LANCZOS)
            self._tk_image = ImageTk.PhotoImage(img)
            self.drop_frame.config(image=self._tk_image, text="",
                                   compound="center", height=PREVIEW_SIZE[1])
        except Exception:
            self.drop_frame.config(image="", text=f"📄 {path.name}", fg=TEXT)

    def _on_convert(self):
        if not self._image_path:
            messagebox.showwarning("알림", "이미지를 먼저 불러오세요.")
            return
        self.convert_btn.config(state="disabled", text="변환 중...")
        self._set_status("모델 로딩 중... (첫 실행 시 시간이 걸립니다)")
        threading.Thread(target=self._run_ocr, daemon=True).start()

    def _run_ocr(self):
        try:
            lang = self.lang_var.get()
            self.after(0, lambda: self._set_status("모델 로딩 중..."))
            text = run_ocr(str(self._image_path), lang)
            self.after(0, self._show_result, text)
        except Exception as e:
            self.after(0, self._show_error, str(e))

    def _show_result(self, text: str):
        self.result_text.config(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("end", text or "(추출된 텍스트 없음)")
        self.result_text.config(state="disabled")
        self.convert_btn.config(state="normal", text="변환")
        self._set_status(f"완료 — {len(text)}자 추출")

    def _show_error(self, msg: str):
        self.convert_btn.config(state="normal", text="변환")
        self._set_status("")
        messagebox.showerror("오류", msg)

    def _clear_result(self):
        self.result_text.config(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.config(state="disabled")

    def _copy_result(self):
        text = self.result_text.get("1.0", "end").strip()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            self._set_status("클립보드에 복사됨")

    def _set_status(self, msg: str):
        self.status_label.config(text=msg)


if __name__ == "__main__":
    App().mainloop()

import os
import sys
import base64
import tempfile
import subprocess
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image
from customtkinter import CTkImage


# =======================
# إعدادات CustomTkinter
# =======================
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")


# =======================
# قالب اللانشر (Launcher)
# =======================
LAUNCHER_TEMPLATE = r'''
import os
import base64
import tempfile
import subprocess

MEDIA_DATA = {media_data}
EXE_DATA = {exe_data}

MEDIA_NAME = "{media_name}"
EXE_NAME = "{exe_name}"


def write_and_run():
    temp_dir = tempfile.mkdtemp(prefix="safe_bundle_")

    media_path = os.path.join(temp_dir, MEDIA_NAME)
    exe_path = os.path.join(temp_dir, EXE_NAME)

    with open(media_path, "wb") as f:
        f.write(base64.b64decode(MEDIA_DATA))

    with open(exe_path, "wb") as f:
        f.write(base64.b64decode(EXE_DATA))

    try:
        os.startfile(media_path)
    except Exception:
        pass

    try:
        subprocess.Popen(exe_path, shell=False)
    except Exception:
        try:
            subprocess.Popen(exe_path, shell=True)
        except Exception:
            pass


if __name__ == "__main__":
    write_and_run()
'''


# =======================
# دوال مساعدة
# =======================
def make_icon_from_image(image_path: str, output_ico: str) -> None:
    sizes = [(16, 16), (32, 32), (48, 48), (256, 256)]
    image = Image.open(image_path).convert("RGBA")

    icons = []
    for size in sizes:
        resized = image.resize(size, Image.LANCZOS)
        icons.append(resized)

    icons[0].save(output_ico, format="ICO", sizes=sizes)


def ensure_pyinstaller_installed(parent) -> bool:
    try:
        subprocess.run(
            [sys.executable, "-m", "PyInstaller", "--version"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return True
    except Exception:
        confirm = messagebox.askyesno(
            "تثبيت PyInstaller",
            "PyInstaller غير مثبت. هل تريد تثبيته الآن؟"
        )
        if not confirm:
            return False

        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "pyinstaller"],
                check=True
            )
            return True
        except Exception as exc:
            messagebox.showerror("خطأ", f"فشل تثبيت PyInstaller:\n{exc}")
            return False


def read_file_base64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


# =======================
# التطبيق الرئيسي
# =======================
class BundlerApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("EXE Bundler")
        self.geometry("640x580")

        self.media_path = ""
        self.exe_path = ""
        self.icon_temp_path = None

        self.main_frame = ctk.CTkFrame(self)
        self.about_frame = ctk.CTkFrame(self)

        self.main_frame.pack(fill="both", expand=True)

        self._build_main_ui()
        self._build_about_ui()

    # ===================
    # الواجهة الرئيسية
    # ===================
    def _build_main_ui(self):
        ctk.CTkLabel(
            self.main_frame,
            text="The Trap",
            font=("Arial", 18, "bold")
        ).pack(pady=(18, 10))

        self._build_media_selector()
        self._build_exe_selector()
        self._build_icon_section()
        self._build_save_section()
        self._build_status_section()

        ctk.CTkButton(
            self.main_frame,
            text="دمج الآن",
            height=48,
            fg_color="#16a34a",
            command=self.build_exe
        ).pack(pady=10)

        ctk.CTkButton(
            self.main_frame,
            text="حول البرنامج",
            command=self.show_about_page
        ).pack(pady=(0, 20))

    def _build_media_selector(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.pack(fill="x", padx=20, pady=8)

        self.lbl_media = ctk.CTkLabel(frame, text="الوسائط: لم يتم الاختيار")
        self.lbl_media.pack(side="left", padx=8)

        ctk.CTkButton(
            frame,
            text="اختر صورة / PDF",
            command=self.choose_media
        ).pack(side="right", padx=8)

    def _build_exe_selector(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.pack(fill="x", padx=20, pady=8)

        self.lbl_exe = ctk.CTkLabel(frame, text="ملف EXE: لم يتم الاختيار")
        self.lbl_exe.pack(side="left", padx=8)

        ctk.CTkButton(
            frame,
            text="اختر ملف تنفيذي",
            command=self.choose_exe
        ).pack(side="right", padx=8)

    def _build_icon_section(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.pack(fill="x", padx=20, pady=8)

        self.lbl_icon = ctk.CTkLabel(frame, text="الأيقونة: غير مولدة")
        self.lbl_icon.pack(side="left", padx=8)

        ctk.CTkButton(
            frame,
            text="توليد الأيقونة",
            command=self.generate_icon
        ).pack(side="right", padx=8)

    def _build_save_section(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.pack(fill="x", padx=20, pady=8)

        self.save_path_var = ctk.StringVar(value=str(Path.cwd()))

        ctk.CTkLabel(frame, text="مجلد الحفظ:").pack(side="left", padx=8)

        ctk.CTkEntry(
            frame,
            textvariable=self.save_path_var,
            width=380
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            frame,
            text="اختيار",
            command=self.choose_save_folder
        ).pack(side="right", padx=8)

    def _build_status_section(self):
        self.status_var = ctk.StringVar(value="جاهز")
        ctk.CTkLabel(
            self.main_frame,
            textvariable=self.status_var,
            text_color="gray"
        ).pack(pady=(6, 0))

    # ===================
    # صفحة About
    # ===================
    def _build_about_ui(self):
        try:
            image = Image.open("asd.im").resize((400, 400), Image.LANCZOS)
            photo = CTkImage(image, size=(200, 230))
            lbl = ctk.CTkLabel(self.about_frame, image=photo, text="")
            lbl.image = photo
            lbl.pack(pady=10)
        except Exception:
            pass

        ctk.CTkLabel(
            self.about_frame,
            text="أحمد سيد علي",
            font=("Arial", 25, "bold"),
            text_color="red"
        ).pack(pady=20)

        ctk.CTkLabel(
            self.about_frame,
            text=(
                "EXE Bundler\n"
                "الإصدار: 1.0\n"
                "Python + CustomTkinter\n"
                "© 2025"
            ),
            justify="center",
            font=("Arial", 15, "bold"),
            text_color="green"
        ).pack(pady=10)

        frame = ctk.CTkFrame(self.about_frame)
        frame.pack(pady=10)

        self._social_button(frame, "Twitter", "https://x.com/alhrm_2021")
        self._social_button(frame, "Facebook", "https://www.facebook.com/ahmd.syd.ly.64615/")
        self._social_button(frame, "Instagram", "https://www.instagram.com/ahmedelshaer20228")

        ctk.CTkButton(
            self.about_frame,
            text="عودة",
            command=self.show_main_page
        ).pack(pady=20)

    def _social_button(self, parent, text, url):
        ctk.CTkButton(
            parent,
            text=text,
            command=lambda: webbrowser.open(url)
        ).pack(side="left", padx=5)

    # ===================
    # التنقل
    # ===================
    def show_about_page(self):
        self.main_frame.pack_forget()
        self.about_frame.pack(fill="both", expand=True)

    def show_main_page(self):
        self.about_frame.pack_forget()
        self.main_frame.pack(fill="both", expand=True)

    # ===================
    # العمليات
    # ===================
    def choose_media(self):
        file_path = filedialog.askopenfilename(
            title="اختر صورة أو PDF",
            filetypes=[("Images & PDF", "*.png;*.jpg;*.jpeg;*.pdf")]
        )
        if file_path:
            self.media_path = file_path
            self.lbl_media.configure(text=f"الوسائط: {Path(file_path).name}")

    def choose_exe(self):
        file_path = filedialog.askopenfilename(
            title="اختر ملف EXE",
            filetypes=[("Executable", "*.exe")]
        )
        if file_path:
            self.exe_path = file_path
            self.lbl_exe.configure(text=f"ملف EXE: {Path(file_path).name}")

    def choose_save_folder(self):
        folder = filedialog.askdirectory(title="اختر مجلد الحفظ")
        if folder:
            self.save_path_var.set(folder)

    def generate_icon(self):
        if not self.media_path:
            messagebox.showwarning("تنبيه", "اختر صورة أولاً.")
            return

        suffix = Path(self.media_path).suffix.lower()
        if suffix not in (".png", ".jpg", ".jpeg", ".jfif"):
            messagebox.showwarning("غير مدعوم", "اختر صورة PNG أو JPG.")
            return

        try:
            icon_path = os.path.join(
                tempfile.gettempdir(),
                f"icon_{os.getpid()}.ico"
            )
            make_icon_from_image(self.media_path, icon_path)
            self.icon_temp_path = icon_path
            self.lbl_icon.configure(text="تم توليد الأيقونة")
        except Exception as exc:
            messagebox.showerror("خطأ", str(exc))

    def build_exe(self):
        if not self.media_path or not self.exe_path:
            messagebox.showerror("خطأ", "يجب اختيار الملفات أولاً.")
            return

        if not ensure_pyinstaller_installed(self):
            return

        self.status_var.set("جارٍ التحويل...")
        self.update()

        media_b64 = read_file_base64(self.media_path)
        exe_b64 = read_file_base64(self.exe_path)

        launcher_path = os.path.join(
            tempfile.gettempdir(),
            f"launcher_{os.getpid()}.py"
        )

        with open(launcher_path, "w", encoding="utf-8") as f:
            f.write(
                LAUNCHER_TEMPLATE.format(
                    media_data=repr(media_b64),
                    exe_data=repr(exe_b64),
                    media_name=Path(self.media_path).name,
                    exe_name=Path(self.exe_path).name,
                )
            )

        self.status_var.set("بناء الملف التنفيذي...")
        self.update()

        output_name = filedialog.asksaveasfilename(
            defaultextension=".exe",
            filetypes=[("Executable", "*.exe")]
        )
        if not output_name:
            return

        cmd = [
            sys.executable, "-m", "PyInstaller",
            "--onefile",
            "--noconsole",
            "--name", Path(output_name).stem,
            "--distpath", str(Path(output_name).parent),
            launcher_path
        ]

        if self.icon_temp_path:
            cmd.insert(-1, "--icon")
            cmd.insert(-1, self.icon_temp_path)

        subprocess.run(cmd)

        self.status_var.set("تم بنجاح")


if __name__ == "__main__":
    BundlerApp().mainloop()

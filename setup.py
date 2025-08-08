
import sys
from cx_Freeze import setup, Executable

# Dependencies are automatically detected, but it might need fine tuning.
build_exe_options = {
    "packages": ["os", "tkinter", "threading", "json", "subprocess", "sys", "dotenv", "requests", "datetime", "xml", "time", "win32api", "win32con", "win32gui"],
    "includes": ["naver", "kakao"],
    "include_files": [".env", "keywords.json"]
}

# base="Win32GUI" should be used only for Windows GUI app
base = None
if sys.platform == "win32":
    base = "Win32GUI"

setup(
    name="뉴스봇",
    version="0.1",
    description="네이버 뉴스를 카카오톡으로 보내줍니다.",
    options={"build_exe": build_exe_options},
    executables=[Executable("gui.py", base=base, target_name="뉴스봇.exe", icon="icon.ico")]
)

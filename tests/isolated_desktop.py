import ctypes
import runpy
import sys

DESKTOP_NAME = "LoveInProgressTests"
DESKTOP_ALL_ACCESS = 0x10000000


def leave_user_desktop():
    if sys.platform != "win32":
        return
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.CreateDesktopW.restype = ctypes.c_void_p
    user32.SetThreadDesktop.argtypes = [ctypes.c_void_p]
    desktop = user32.CreateDesktopW(DESKTOP_NAME, None, None, 0, DESKTOP_ALL_ACCESS, None)
    if not desktop or not user32.SetThreadDesktop(desktop):
        raise ctypes.WinError(ctypes.get_last_error())


if __name__ == "__main__":
    leave_user_desktop()
    runpy.run_path(sys.argv[1], run_name="__main__")

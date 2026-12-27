import ctypes
import json
import sys
import tkinter as tk
import tkinter.font as tkfont
from ctypes import wintypes
from pathlib import Path

from hidden_program import load_program
from isolated_desktop import leave_user_desktop

WM_GETTITLEBARINFOEX = 0x033F
ROOT_ANCESTOR = 2
MINIMIZE_BUTTON = 2
TITLE_TEXT_LEFT = 38


class TitleBarInfo(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("title_bar", wintypes.RECT),
        ("states", wintypes.DWORD * 6),
        ("buttons", wintypes.RECT * 6),
    ]


def title_space(popup):
    user32 = ctypes.WinDLL("user32")
    user32.GetAncestor.argtypes = [ctypes.c_void_p, wintypes.UINT]
    user32.GetAncestor.restype = ctypes.c_void_p
    user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    user32.SendMessageW.argtypes = [
        ctypes.c_void_p,
        wintypes.UINT,
        ctypes.c_size_t,
        ctypes.c_void_p,
    ]
    handle = user32.GetAncestor(popup.winfo_id(), ROOT_ANCESTOR)
    frame = wintypes.RECT()
    user32.GetWindowRect(handle, ctypes.byref(frame))
    info = TitleBarInfo(size=ctypes.sizeof(TitleBarInfo))
    user32.SendMessageW(handle, WM_GETTITLEBARINFOEX, 0, ctypes.byref(info))
    return info.buttons[MINIMIZE_BUTTON].left - frame.left - TITLE_TEXT_LEFT


def main():
    leave_user_desktop()
    program = load_program()
    settings = program.load_settings(Path(sys.argv[1]))
    root = tk.Tk()
    root.withdraw()
    show = program.LoveShow(root, settings)
    report = {"texts": []}
    for text in [*settings.messages, settings.heart_ending_message]:
        popup = show._open_popup((0, 0), text)
        root.update()
        label = popup.winfo_children()[0]
        report["texts"].append(
            {
                "text": text,
                "needed": [label.winfo_reqwidth(), label.winfo_reqheight()],
                "available": [label.winfo_width(), label.winfo_height()],
            }
        )
    report["title_needed"] = tkfont.nametofont("TkCaptionFont").measure(settings.title)
    report["title_available"] = title_space(popup)
    print(json.dumps(report))
    root.destroy()


if __name__ == "__main__":
    main()

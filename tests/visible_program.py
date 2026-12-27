import ctypes
import json
import sys
import threading
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path

from hidden_program import load_program
from isolated_desktop import leave_user_desktop

WM_CLOSE = 0x0010
WM_KEYDOWN = 0x0100
WM_LBUTTONDOWN = 0x0201
ROOT_ANCESTOR = 2
LEFT_BUTTON = 0x01
KEYS = {"escape": (0x1B, 0x00010001), "space": (0x20, 0x00390001)}
CLICK_POSITION = (20 << 16) | 20
POLL_SECONDS = 0.001


class VisiblePopup(tk.Toplevel):
    created = []
    closed = []
    label_handles = []

    def __init__(self, *args, **options):
        super().__init__(*args, **options)
        self.number = len(VisiblePopup.created)
        VisiblePopup.created.append(self)

    def destroy(self):
        VisiblePopup.closed.append(self.number)
        super().destroy()


def moment_reached(moment, heart_count, scatter_count):
    created = len(VisiblePopup.label_handles)
    closed = len(VisiblePopup.closed)
    return {
        "scatter": created >= heart_count + scatter_count // 3,
        "swap": closed >= 1,
        "closing": closed >= heart_count + 3,
    }[moment]


def target_popup(moment, heart_count):
    if moment == "swap":
        return heart_count - 1
    if moment == "scatter":
        return heart_count + 5
    return len(VisiblePopup.label_handles) - 1


def post_input(trigger, handle, program_thread):
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.PostMessageW.argtypes = [
        ctypes.c_void_p,
        wintypes.UINT,
        ctypes.c_size_t,
        ctypes.c_ssize_t,
    ]
    user32.GetAncestor.argtypes = [ctypes.c_void_p, wintypes.UINT]
    user32.GetAncestor.restype = ctypes.c_void_p
    if trigger == "click":
        user32.PeekMessageW(ctypes.byref(wintypes.MSG()), None, 0, 0, 0)
        own_thread = ctypes.windll.kernel32.GetCurrentThreadId()
        if not user32.AttachThreadInput(own_thread, program_thread, True):
            raise ctypes.WinError(ctypes.get_last_error())
        key_state = (ctypes.c_ubyte * 256)()
        key_state[LEFT_BUTTON] = 0x80
        user32.SetKeyboardState(key_state)
        message = (handle, WM_LBUTTONDOWN, 1, CLICK_POSITION)
    elif trigger == "close_button":
        message = (user32.GetAncestor(handle, ROOT_ANCESTOR), WM_CLOSE, 0, 0)
    else:
        message = (handle, WM_KEYDOWN, *KEYS[trigger])
    if not user32.PostMessageW(*message):
        raise ctypes.WinError(ctypes.get_last_error())


def main():
    leave_user_desktop()
    settings_path = Path(sys.argv[1])
    scenario = json.loads(sys.argv[2])
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    heart_count = settings["heart"]["window_count"]
    scatter_count = settings["scatter"]["window_count"]
    program = load_program()
    tk.Toplevel = VisiblePopup
    program_thread = ctypes.windll.kernel32.GetCurrentThreadId()
    report = {}
    open_popup = program.LoveShow._open_popup
    stop_show = program.LoveShow.stop

    def watched_open_popup(show, position, message):
        popup = open_popup(show, position, message)
        VisiblePopup.label_handles.append(popup.winfo_children()[0].winfo_id())
        return popup

    def watched_stop(show):
        if "stopped_at" not in report:
            report["stopped_at"] = time.perf_counter()
            report["created_when_stopped"] = len(VisiblePopup.created)
            report["closed_when_stopped"] = len(VisiblePopup.closed)
            report["visible_when_stopped"] = sum(
                popup.winfo_ismapped()
                for popup in VisiblePopup.created
                if popup.number not in VisiblePopup.closed
            )
        stop_show(show)

    def send_input_at_moment():
        leave_user_desktop()
        moment = scenario["moment"]
        while not moment_reached(moment, heart_count, scatter_count):
            time.sleep(POLL_SECONDS)
        handle = VisiblePopup.label_handles[target_popup(moment, heart_count)]
        report["created_when_sent"] = len(VisiblePopup.created)
        report["sent_at"] = time.perf_counter()
        post_input(scenario["trigger"], handle, program_thread)

    program.LoveShow._open_popup = watched_open_popup
    program.LoveShow.stop = watched_stop
    threading.Thread(target=send_input_at_moment, daemon=True).start()
    exit_code = program.main(settings_path)
    report["created"] = len(VisiblePopup.created)
    print(json.dumps(report))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

import importlib.util
import json
import sys
import tkinter as tk
from pathlib import Path

from isolated_desktop import leave_user_desktop

PROGRAM_PATH = Path(__file__).resolve().parent.parent / "Love-in-Progress.py"
POLL_MS = 5


def load_program():
    spec = importlib.util.spec_from_file_location("love_in_progress", PROGRAM_PATH)
    program = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = program
    spec.loader.exec_module(program)
    return program


class HiddenPopup(tk.Toplevel):
    created = []
    closed = []
    focus_requests = []
    fail_at = None

    def __init__(self, *args, **options):
        if len(HiddenPopup.created) == HiddenPopup.fail_at:
            raise RuntimeError("模擬建立視窗失敗")
        super().__init__(*args, **options)
        self.withdraw()
        self.number = len(HiddenPopup.created)
        self.requested_geometry = None
        self.requested_attributes = []
        HiddenPopup.created.append(self)

    def geometry(self, new_geometry=None):
        self.requested_geometry = new_geometry
        return super().geometry(new_geometry)

    def attributes(self, *args):
        self.requested_attributes.append(args)

    def focus_force(self):
        request = {"popup": self.number, "closed_when_requested": len(HiddenPopup.closed)}
        HiddenPopup.focus_requests.append(request)
        self.after_idle(lambda: request.update(closed_when_shown=len(HiddenPopup.closed)))

    def destroy(self):
        HiddenPopup.closed.append(self.number)
        super().destroy()


def stage_reached(stage, heart_count, total_count):
    created = len(HiddenPopup.created)
    closed = len(HiddenPopup.closed)
    return {
        "heart": 3 <= created < heart_count,
        "heart_hold": created == heart_count and closed == 0,
        "scatter": heart_count + 3 <= created < total_count,
        "scatter_hold": created == total_count and closed == heart_count,
        "closing": heart_count + 3 <= closed < total_count,
    }[stage]


def trigger_stop(program, trigger):
    popup = HiddenPopup.created[-1]
    label = popup.winfo_children()[0]
    popup.winfo_id()
    label.winfo_id()
    if trigger == "key":
        popup.event_generate(program.STOP_EVENT)
    elif trigger == "click":
        label.event_generate("<Button-1>")
    elif trigger == "close_button":
        popup.tk.call(popup.protocol("WM_DELETE_WINDOW"))
    else:
        raise ValueError(trigger)


def main():
    leave_user_desktop()
    settings_path = Path(sys.argv[1])
    scenario = json.loads(sys.argv[2])
    program = load_program()
    tk.Toplevel = HiddenPopup
    HiddenPopup.fail_at = scenario.get("fail_at")
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    heart_count = settings["heart"]["window_count"]
    total_count = heart_count + settings["scatter"]["window_count"]
    report = {"messages": [], "geometries": [], "topmost": [], "mapped": 0}
    open_popup = program.LoveShow._open_popup

    def watched_open_popup(show, position, message):
        popup = open_popup(show, position, message)
        report["messages"].append(popup.winfo_children()[0].cget("text"))
        report["geometries"].append(popup.requested_geometry)
        report["topmost"].append(("-topmost", True) in popup.requested_attributes)
        return popup

    program.LoveShow._open_popup = watched_open_popup

    def watch(root):
        report["mapped"] = max(
            report["mapped"],
            sum(window.winfo_ismapped() for window in [root, *root.winfo_children()]),
        )
        stage = scenario.get("stage")
        if stage and stage_reached(stage, heart_count, total_count):
            report["created_at_stop"] = len(HiddenPopup.created)
            report["stop_sequences"] = root.event_info(program.STOP_EVENT)
            report["popup_bindings"] = HiddenPopup.created[-1].bind()
            trigger_stop(program, scenario["trigger"])
            return
        root.after(POLL_MS, watch, root)

    run_show = program.LoveShow.run

    def watched_run(show):
        report["screen"] = [show.root.winfo_screenwidth(), show.root.winfo_screenheight()]
        show.root.focus_get = lambda: show.root if scenario.get("focused") else None
        show.root.after(POLL_MS, watch, show.root)
        return run_show(show)

    program.LoveShow.run = watched_run
    exit_code = program.main(settings_path)
    report["created"] = len(HiddenPopup.created)
    report["closed"] = HiddenPopup.closed
    report["focus_requests"] = HiddenPopup.focus_requests
    print(json.dumps(report))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

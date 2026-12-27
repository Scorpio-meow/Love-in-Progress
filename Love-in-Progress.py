import json
import math
import random
import sys
import time
import tkinter as tk
import traceback
from dataclasses import dataclass
from functools import partial
from pathlib import Path

SETTINGS_PATH = Path(__file__).resolve().parent / "config.json"

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_INVALID_SETTINGS = 2

STOP_EVENT = "<<StopShow>>"
STOP_TRIGGERS = ("<space>", "<Escape>", "<Button-1>")

MIN_HEART_WINDOWS = 10
MIN_SCATTER_WINDOWS = 1
MAX_TOTAL_WINDOWS = 600
MAX_TEXT_LENGTH = 100
MAX_ANIMATION_MS = 60_000
MAX_HOLD_MS = 300_000
FOCUS_SETTLE_MS = 50

FRAME_WIDTH = 16
FRAME_HEIGHT = 40

HEART_SCALE = 20
HEART_HALF_WIDTH = 16
HEART_TOP = 12
HEART_BOTTOM = -17


class SettingsError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    title: str
    popup_width: int
    popup_height: int
    messages: tuple
    background_colors: tuple
    text_color: str
    font_family: str
    font_size: int
    heart_count: int
    heart_ending_message: str
    heart_draw_ms: int
    heart_hold_ms: int
    scatter_count: int
    scatter_fill_ms: int
    scatter_hold_ms: int
    closing_ms: int


def read_field(data, field):
    value = data
    walked = []
    for key in field.split("."):
        if not isinstance(value, dict):
            raise SettingsError(f"欄位 {'.'.join(walked) or '最外層'} 必須是物件（以大括號包住）")
        walked.append(key)
        if key not in value:
            raise SettingsError(f"缺少欄位 {'.'.join(walked)}")
        value = value[key]
    return value


def check_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise SettingsError(f"欄位 {field} 必須是非空白的文字")
    if len(value) > MAX_TEXT_LENGTH:
        raise SettingsError(f"欄位 {field} 有 {len(value)} 個字，超過上限 {MAX_TEXT_LENGTH} 個字")
    return value


def read_text(data, field):
    return check_text(read_field(data, field), field)


def read_texts(data, field):
    values = read_field(data, field)
    if not isinstance(values, list) or not values:
        raise SettingsError(f"欄位 {field} 必須是至少有一項的清單")
    return tuple(
        check_text(value, f"{field} 的第 {position} 項")
        for position, value in enumerate(values, start=1)
    )


def read_integer(data, field, minimum, maximum):
    value = read_field(data, field)
    if type(value) is not int or not minimum <= value <= maximum:
        raise SettingsError(f"欄位 {field} 必須是 {minimum} 到 {maximum} 之間的整數，目前是 {value!r}")
    return value


def parse_settings(data):
    settings = Settings(
        title=read_text(data, "popup.title"),
        popup_width=read_integer(data, "popup.width", 120, 600),
        popup_height=read_integer(data, "popup.height", 40, 400),
        messages=read_texts(data, "popup.messages"),
        background_colors=read_texts(data, "popup.background_colors"),
        text_color=read_text(data, "popup.text_color"),
        font_family=read_text(data, "popup.font_family"),
        font_size=read_integer(data, "popup.font_size", 6, 72),
        heart_count=read_integer(
            data,
            "heart.window_count",
            MIN_HEART_WINDOWS,
            MAX_TOTAL_WINDOWS - MIN_SCATTER_WINDOWS,
        ),
        heart_ending_message=read_text(data, "heart.ending_message"),
        heart_draw_ms=read_integer(data, "heart.draw_ms", 1, MAX_ANIMATION_MS),
        heart_hold_ms=read_integer(data, "heart.hold_ms", 0, MAX_HOLD_MS),
        scatter_count=read_integer(
            data,
            "scatter.window_count",
            MIN_SCATTER_WINDOWS,
            MAX_TOTAL_WINDOWS - MIN_HEART_WINDOWS,
        ),
        scatter_fill_ms=read_integer(data, "scatter.fill_ms", 1, MAX_ANIMATION_MS),
        scatter_hold_ms=read_integer(data, "scatter.hold_ms", 0, MAX_HOLD_MS),
        closing_ms=read_integer(data, "closing.duration_ms", 1, MAX_ANIMATION_MS),
    )
    total = settings.heart_count + settings.scatter_count
    if total > MAX_TOTAL_WINDOWS:
        raise SettingsError(
            f"欄位 heart.window_count 與 scatter.window_count 合計 {total} 個視窗，"
            f"超過上限 {MAX_TOTAL_WINDOWS} 個"
        )
    return settings


def load_settings(path):
    try:
        content = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise SettingsError(f"找不到設定檔 {path}") from None
    except UnicodeDecodeError:
        raise SettingsError(f"設定檔 {path} 不是 UTF-8 編碼") from None
    except OSError as error:
        raise SettingsError(f"無法讀取設定檔 {path}：{error.strerror}") from None
    try:
        data = json.loads(content)
    except json.JSONDecodeError as error:
        raise SettingsError(
            f"設定檔 {path} 不是有效的 JSON，請檢查第 {error.lineno} 行第 {error.colno} 個字元附近"
        ) from None
    except (ValueError, RecursionError):
        raise SettingsError(f"設定檔 {path} 的數字太長或巢狀層數太多，無法解析") from None
    return parse_settings(data)


def check_display(root, settings):
    colors = [
        (f"popup.background_colors 的第 {position} 項", color)
        for position, color in enumerate(settings.background_colors, start=1)
    ]
    colors.append(("popup.text_color", settings.text_color))
    for field, color in colors:
        try:
            root.winfo_rgb(color)
        except tk.TclError:
            raise SettingsError(f"欄位 {field}「{color}」不是有效的顏色名稱或色碼") from None
    if settings.popup_width + FRAME_WIDTH > root.winfo_screenwidth():
        raise SettingsError("欄位 popup.width 加上視窗外框後比螢幕還寬")
    if settings.popup_height + FRAME_HEIGHT > root.winfo_screenheight():
        raise SettingsError("欄位 popup.height 加上視窗外框後比螢幕還高")


def movable_area(screen_width, screen_height, popup_width, popup_height):
    return (
        screen_width - popup_width - FRAME_WIDTH,
        screen_height - popup_height - FRAME_HEIGHT,
    )


def heart_curve(angle):
    x = 16 * math.sin(angle) ** 3
    y = (
        13 * math.cos(angle)
        - 5 * math.cos(2 * angle)
        - 2 * math.cos(3 * angle)
        - math.cos(4 * angle)
    )
    return x, y


def heart_positions(count, area_width, area_height):
    scale = min(
        HEART_SCALE,
        area_width / (2 * HEART_HALF_WIDTH),
        area_height / (HEART_TOP - HEART_BOTTOM),
    )
    curve_middle = (HEART_TOP + HEART_BOTTOM) / 2
    positions = []
    for index in range(count):
        x, y = heart_curve(2 * math.pi * index / count)
        left = area_width / 2 + x * scale
        top = area_height / 2 - (y - curve_middle) * scale
        positions.append((round(left), round(top)))
    return positions


def scatter_positions(count, area_width, area_height):
    return [
        (random.randint(0, area_width), random.randint(0, area_height))
        for _ in range(count)
    ]


class LoveShow:
    def __init__(self, root, settings):
        self.root = root
        self.settings = settings
        self.area = movable_area(
            root.winfo_screenwidth(),
            root.winfo_screenheight(),
            settings.popup_width,
            settings.popup_height,
        )
        self.popups = []
        self.pending_step = None
        self.finished = False
        self.exit_code = EXIT_OK

    def run(self):
        self.root.report_callback_exception = self._fail
        self.root.event_add(STOP_EVENT, *STOP_TRIGGERS)
        self._schedule(0, self._draw_heart)
        self.root.mainloop()
        return self.exit_code

    def stop(self):
        if self.finished:
            return
        self.finished = True
        self.root.after_cancel(self.pending_step)
        self.root.destroy()

    def _fail(self, error_type, error, error_traceback):
        traceback.print_exception(error_type, error, error_traceback)
        self.exit_code = EXIT_FAILURE
        self.stop()

    def _schedule(self, delay_ms, action):
        self.pending_step = self.root.after(delay_ms, self._run_when_idle, action)

    def _run_when_idle(self, action):
        self.pending_step = self.root.after_idle(action)

    def _spread_steps(self, step_count, duration_ms, run_step, on_finished):
        started_at = time.perf_counter()

        def run_from(index):
            if index == step_count:
                on_finished()
                return
            run_step(index)
            elapsed_ms = (time.perf_counter() - started_at) * 1000
            due_ms = (index + 1) * duration_ms / step_count
            self._schedule(max(0, math.ceil(due_ms - elapsed_ms)), partial(run_from, index + 1))

        run_from(0)

    def _draw_heart(self):
        positions = heart_positions(self.settings.heart_count, *self.area)
        last_index = len(positions) - 1

        def open_heart_popup(index):
            if index == last_index:
                message = self.settings.heart_ending_message
            else:
                message = random.choice(self.settings.messages)
            popup = self._open_popup(positions[index], message)
            if index == 0:
                popup.focus_force()

        self._spread_steps(
            len(positions),
            self.settings.heart_draw_ms,
            open_heart_popup,
            lambda: self._schedule(self.settings.heart_hold_ms, self._fill_screen),
        )

    def _fill_screen(self):
        heart_popups = self.popups
        self.popups = []
        positions = scatter_positions(self.settings.scatter_count, *self.area)

        def open_scatter_popup(index):
            return self._open_popup(positions[index], random.choice(self.settings.messages))

        def close_heart():
            self._spread_steps(
                len(heart_popups),
                0,
                lambda index: heart_popups[index].destroy(),
                open_remaining_popups,
            )

        def open_remaining_popups():
            self._spread_steps(
                len(positions) - 1,
                self.settings.scatter_fill_ms,
                lambda index: open_scatter_popup(index + 1),
                lambda: self._schedule(self.settings.scatter_hold_ms, self._close_one_by_one),
            )

        self._hand_over_focus(open_scatter_popup(0))
        self._schedule(FOCUS_SETTLE_MS, close_heart)

    def _close_one_by_one(self):
        self._hand_over_focus(self.popups[-1])
        self._spread_steps(
            len(self.popups),
            self.settings.closing_ms,
            lambda index: self.popups[index].destroy(),
            self.stop,
        )

    def _hand_over_focus(self, popup):
        if self.root.focus_get() is not None:
            popup.focus_force()

    def _open_popup(self, position, message):
        settings = self.settings
        left, top = position
        popup = tk.Toplevel(self.root)
        popup.title(settings.title)
        popup.geometry(f"{settings.popup_width}x{settings.popup_height}+{left}+{top}")
        popup.attributes("-topmost", True)
        popup.protocol("WM_DELETE_WINDOW", self.stop)
        popup.bind(STOP_EVENT, lambda event: self.stop())
        tk.Label(
            popup,
            text=message,
            bg=random.choice(settings.background_colors),
            fg=settings.text_color,
            font=(settings.font_family, settings.font_size),
            wraplength=settings.popup_width,
        ).pack(fill="both", expand=True)
        self.popups.append(popup)
        return popup


def main(settings_path=SETTINGS_PATH):
    try:
        settings = load_settings(settings_path)
        root = tk.Tk()
        root.withdraw()
        try:
            check_display(root, settings)
        except SettingsError:
            root.destroy()
            raise
    except SettingsError as error:
        print(f"設定有問題：{error}", file=sys.stderr)
        return EXIT_INVALID_SETTINGS
    return LoveShow(root, settings).run()


if __name__ == "__main__":
    sys.exit(main())

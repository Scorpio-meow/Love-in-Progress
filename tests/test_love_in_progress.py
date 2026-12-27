import copy
import json
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
import unittest
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

sys.dont_write_bytecode = True

from hidden_program import PROGRAM_PATH, SETTINGS_PATH, load_program

program = load_program()

TESTS_PATH = Path(__file__).resolve().parent
HIDDEN_PROGRAM_PATH = TESTS_PATH / "hidden_program.py"
VISIBLE_PROGRAM_PATH = TESTS_PATH / "visible_program.py"
POPUP_LAYOUT_PATH = TESTS_PATH / "popup_layout.py"
ISOLATED_DESKTOP_PATH = TESTS_PATH / "isolated_desktop.py"
SHIPPED_SETTINGS = json.loads(program.SETTINGS_PATH.read_text(encoding="utf-8"))
POPUP_SIZE = (SHIPPED_SETTINGS["popup"]["width"], SHIPPED_SETTINGS["popup"]["height"])
PROCESS_TIMEOUT_SECONDS = 30
PARALLEL_HIDDEN_PROCESSES = 4
SCREEN_SIZES = [
    (800, 600),
    (1024, 768),
    (1280, 720),
    (1366, 768),
    (1536, 960),
    (1920, 1080),
    (2560, 1440),
    (3840, 2160),
    (1080, 1920),
    (3440, 1440),
]


def changed_settings(changes):
    settings = copy.deepcopy(SHIPPED_SETTINGS)
    for field, value in changes.items():
        section, key = field.split(".")
        settings[section][key] = value
    return settings


def run_process(arguments, directory=None):
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", *map(str, arguments)],
        capture_output=True,
        encoding="utf-8",
        timeout=PROCESS_TIMEOUT_SECONDS,
        cwd=directory,
    )


class FakeRoot:
    def __init__(self, screen=(1920, 1080), unknown_colors=()):
        self.screen = screen
        self.unknown_colors = unknown_colors
        self.scheduled = []

    def winfo_screenwidth(self):
        return self.screen[0]

    def winfo_screenheight(self):
        return self.screen[1]

    def winfo_rgb(self, color):
        if color in self.unknown_colors:
            raise tk.TclError(f'unknown color name "{color}"')

    def after(self, delay_ms, action, *arguments):
        self.scheduled.append(("timer", partial(action, *arguments)))

    def after_idle(self, action):
        self.scheduled.append(("idle", action))


class TemporaryDirectoryTestCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def write_settings(self, content):
        path = self.directory / SETTINGS_PATH
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
        return path


class HeartPositionTests(unittest.TestCase):
    def outer_size(self, width, height):
        return width + program.FRAME_WIDTH, height + program.FRAME_HEIGHT

    def test_every_popup_stays_inside_every_screen(self):
        for screen in SCREEN_SIZES:
            for popup in [POPUP_SIZE, (120, 40), (600, 400)]:
                for count in [10, 100, 600]:
                    with self.subTest(screen=screen, popup=popup, count=count):
                        outer_width, outer_height = self.outer_size(*popup)
                        area = program.movable_area(*screen, *popup)
                        positions = program.heart_positions(count, *area)
                        self.assertEqual(len(positions), count)
                        for left, top in positions:
                            self.assertGreaterEqual(left, 0)
                            self.assertGreaterEqual(top, 0)
                            self.assertLessEqual(left + outer_width, screen[0])
                            self.assertLessEqual(top + outer_height, screen[1])

    def test_shape_keeps_its_proportions_on_every_screen(self):
        for screen in SCREEN_SIZES:
            with self.subTest(screen=screen):
                positions = program.heart_positions(200, *program.movable_area(*screen, *POPUP_SIZE))
                lefts = [left for left, _ in positions]
                tops = [top for _, top in positions]
                ratio = (max(lefts) - min(lefts)) / (max(tops) - min(tops))
                self.assertAlmostEqual(ratio, 32 / 28.9, delta=0.03)

    def test_large_screen_uses_original_scale(self):
        positions = program.heart_positions(100, *program.movable_area(1920, 1080, *POPUP_SIZE))
        lefts = [left for left, _ in positions]
        self.assertEqual(max(lefts) - min(lefts), 640)

    def test_heart_starts_at_the_notch_and_reaches_the_tip_halfway(self):
        positions = program.heart_positions(100, *program.movable_area(1920, 1080, *POPUP_SIZE))
        center = positions[0][0]
        self.assertEqual(positions[50][0], center)
        self.assertEqual(positions[50][1], max(top for _, top in positions))
        self.assertGreater(positions[0][1], min(top for _, top in positions))
        self.assertGreater(positions[25][0], center)
        self.assertLess(positions[75][0], center)

    def test_scatter_positions_stay_inside_the_screen(self):
        outer_width, outer_height = self.outer_size(*POPUP_SIZE)
        area = program.movable_area(1366, 768, *POPUP_SIZE)
        for left, top in program.scatter_positions(500, *area):
            self.assertTrue(0 <= left <= 1366 - outer_width)
            self.assertTrue(0 <= top <= 768 - outer_height)


class SettingsTests(TemporaryDirectoryTestCase):
    def assert_rejected(self, settings, *expected_texts):
        with self.assertRaises(program.SettingsError) as raised:
            program.parse_settings(settings)
        for text in expected_texts:
            self.assertIn(text, str(raised.exception))

    def test_shipped_settings_are_valid(self):
        settings = program.load_settings(program.SETTINGS_PATH)
        self.assertEqual(settings.heart_count, 100)
        self.assertEqual(settings.heart_ending_message, "充實自己")
        self.assertIn("好好吃飯", settings.messages)

    def test_every_field_is_required(self):
        for section, fields in SHIPPED_SETTINGS.items():
            with self.subTest(section=section):
                settings = copy.deepcopy(SHIPPED_SETTINGS)
                del settings[section]
                self.assert_rejected(settings, "缺少欄位", section)
            for key in fields:
                with self.subTest(field=f"{section}.{key}"):
                    settings = copy.deepcopy(SHIPPED_SETTINGS)
                    del settings[section][key]
                    self.assert_rejected(settings, "缺少欄位", f"{section}.{key}")

    def test_unreasonable_values_name_the_field(self):
        cases = [
            ("popup.title", ""),
            ("popup.title", 5),
            ("popup.width", 10),
            ("popup.width", 5000),
            ("popup.height", -60),
            ("popup.messages", []),
            ("popup.messages", "好好吃飯"),
            ("popup.messages", ["好好吃飯", "  "]),
            ("popup.messages", ["好好吃飯", 1]),
            ("popup.messages", ["好好吃飯", "長" * 101]),
            ("popup.title", "長" * 101),
            ("popup.background_colors", []),
            ("popup.background_colors", [None]),
            ("popup.text_color", None),
            ("popup.font_family", ""),
            ("popup.font_size", 0),
            ("popup.font_size", 14.5),
            ("heart.window_count", 9),
            ("heart.window_count", "100"),
            ("heart.window_count", True),
            ("heart.window_count", 600),
            ("heart.ending_message", " "),
            ("heart.draw_ms", 0),
            ("heart.hold_ms", -1),
            ("scatter.window_count", 0),
            ("scatter.window_count", 591),
            ("heart.ending_message", "長" * 101),
            ("scatter.window_count", float("nan")),
            ("scatter.fill_ms", 10**9),
            ("scatter.hold_ms", 10**9),
            ("closing.duration_ms", None),
        ]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                self.assert_rejected(changed_settings({field: value}), field)

    def test_limits_themselves_are_accepted(self):
        for heart_count, scatter_count in [(599, 1), (10, 590)]:
            with self.subTest(heart=heart_count, scatter=scatter_count):
                settings = program.parse_settings(
                    changed_settings(
                        {
                            "heart.window_count": heart_count,
                            "scatter.window_count": scatter_count,
                            "popup.messages": ["長" * 100],
                        }
                    )
                )
                self.assertEqual(settings.heart_count, heart_count)
                self.assertEqual(settings.scatter_count, scatter_count)

    def test_total_window_count_is_limited(self):
        limit = program.MAX_TOTAL_WINDOWS
        accepted = {"heart.window_count": 100, "scatter.window_count": limit - 100}
        rejected = {"heart.window_count": 101, "scatter.window_count": limit - 100}
        program.parse_settings(changed_settings(accepted))
        self.assert_rejected(
            changed_settings(rejected),
            "heart.window_count",
            "scatter.window_count",
            str(limit),
        )

    def test_wrong_structure_is_rejected(self):
        self.assert_rejected([], "最外層")
        self.assert_rejected({**SHIPPED_SETTINGS, "heart": 5}, "heart", "物件")

    def test_unreadable_files_are_explained(self):
        cases = [
            (self.directory / "missing.json", "找不到設定檔"),
            (self.write_settings(b'{\n  "popup": \n}'), "第 3 行"),
        ]
        for path, expected in cases:
            with self.subTest(expected=expected):
                with self.assertRaisesRegex(program.SettingsError, expected):
                    program.load_settings(path)
        for content in [b"[" * 200_000, b"9" * 5000]:
            with self.subTest(length=len(content)):
                with self.assertRaises(program.SettingsError):
                    program.load_settings(self.write_settings(content))
        with self.assertRaisesRegex(program.SettingsError, "UTF-8"):
            program.load_settings(self.write_settings("提示".encode("big5")))
        with self.assertRaisesRegex(program.SettingsError, "無法讀取設定檔"):
            program.load_settings(self.directory)

    def test_byte_order_mark_is_accepted(self):
        content = json.dumps(SHIPPED_SETTINGS).encode("utf-8-sig")
        settings = program.load_settings(self.write_settings(content))
        self.assertEqual(settings.title, SHIPPED_SETTINGS["popup"]["title"])


class DisplayCheckTests(unittest.TestCase):
    def assert_rejected(self, root, changes, expected):
        settings = program.parse_settings(changed_settings(changes))
        with self.assertRaisesRegex(program.SettingsError, expected):
            program.check_display(root, settings)

    def test_unknown_colors_name_the_field(self):
        root = FakeRoot(unknown_colors=["壞色"])
        self.assert_rejected(root, {"popup.text_color": "壞色"}, "popup.text_color")
        self.assert_rejected(
            root,
            {"popup.background_colors": ["pink", "壞色"]},
            "popup.background_colors 的第 2 項",
        )

    def test_popup_larger_than_the_screen_names_the_field(self):
        root = FakeRoot(screen=(500, 300))
        self.assert_rejected(root, {"popup.width": 485}, "popup.width")
        self.assert_rejected(root, {"popup.height": 261}, "popup.height")

    def test_popup_that_exactly_fits_is_accepted(self):
        settings = program.parse_settings(
            changed_settings({"popup.width": 484, "popup.height": 260})
        )
        program.check_display(FakeRoot(screen=(500, 300)), settings)


class StepSchedulingTests(unittest.TestCase):
    def test_every_late_step_waits_until_pending_input_is_handled(self):
        root = FakeRoot()
        show = program.LoveShow(root, program.parse_settings(SHIPPED_SETTINGS))
        steps = []
        finished = []
        show._spread_steps(100, 0.001, steps.append, lambda: finished.append(True))
        self.assertEqual(len(steps), 1)
        while root.scheduled:
            kind, action = root.scheduled.pop()
            before = len(steps)
            action()
            self.assertLessEqual(len(steps) - before, 1 if kind == "idle" else 0)
        self.assertEqual(steps, list(range(100)))
        self.assertEqual(finished, [True])


class RealProgramFailureTests(TemporaryDirectoryTestCase):
    def run_program_copy(self):
        copied_program = self.directory / PROGRAM_PATH.name
        shutil.copy(PROGRAM_PATH, copied_program)
        return run_process([ISOLATED_DESKTOP_PATH, copied_program])

    def assert_explained(self, result, expected):
        self.assertEqual(result.returncode, program.EXIT_INVALID_SETTINGS, result.stderr)
        self.assertIn(expected, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_missing_settings_file_ends_the_process(self):
        self.assert_explained(self.run_program_copy(), "找不到設定檔")

    def test_missing_field_ends_the_process(self):
        settings = copy.deepcopy(SHIPPED_SETTINGS)
        del settings["scatter"]["hold_ms"]
        self.write_settings(settings)
        self.assert_explained(self.run_program_copy(), "scatter.hold_ms")

    def test_unknown_color_ends_the_process(self):
        colors = ["pink", "不存在的顏色"]
        self.write_settings(changed_settings({"popup.background_colors": colors}))
        self.assert_explained(self.run_program_copy(), "popup.background_colors 的第 2 項")


class ShowProcessTests(unittest.TestCase):
    quick_settings = {
        "heart.window_count": 60,
        "heart.draw_ms": 100,
        "heart.hold_ms": 0,
        "scatter.window_count": 60,
        "scatter.fill_ms": 100,
        "scatter.hold_ms": 0,
        "closing.duration_ms": 100,
    }
    scenarios = {
        "heart": ({"heart.draw_ms": 30_000}, {"stage": "heart", "trigger": "key"}),
        "heart_hold": ({"heart.hold_ms": 30_000}, {"stage": "heart_hold", "trigger": "key"}),
        "scatter": ({"scatter.fill_ms": 30_000}, {"stage": "scatter", "trigger": "key"}),
        "scatter_hold": ({"scatter.hold_ms": 30_000}, {"stage": "scatter_hold", "trigger": "key"}),
        "closing": ({"closing.duration_ms": 30_000}, {"stage": "closing", "trigger": "key"}),
        "click": ({"scatter.hold_ms": 30_000}, {"stage": "scatter_hold", "trigger": "click"}),
        "close_button": (
            {"scatter.fill_ms": 30_000},
            {"stage": "scatter", "trigger": "close_button"},
        ),
        "natural_end": ({}, {}),
        "with_focus": ({}, {"focused": True}),
        "single_scattered": ({"scatter.window_count": 1}, {}),
        "failure": ({}, {"fail_at": 70}),
    }

    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        executor = ThreadPoolExecutor(PARALLEL_HIDDEN_PROCESSES)
        cls.addClassCleanup(executor.shutdown)
        cls.runs = {}
        for name, (changes, scenario) in cls.scenarios.items():
            run_directory = Path(directory.name) / name
            run_directory.mkdir()
            settings = changed_settings({**cls.quick_settings, **changes})
            content = json.dumps(settings, ensure_ascii=False)
            (run_directory / SETTINGS_PATH).write_text(content, encoding="utf-8")
            arguments = [HIDDEN_PROGRAM_PATH, json.dumps(scenario)]
            cls.runs[name] = executor.submit(run_process, arguments, run_directory)

    def finished_run(self, name):
        result = self.runs[name].result()
        self.assertTrue(result.stdout, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["mapped"], 0)
        return result, report

    def assert_ended_normally(self, name):
        result, report = self.finished_run(name)
        self.assertEqual(result.returncode, program.EXIT_OK, result.stderr)
        self.assertEqual(result.stderr, "")
        return report

    def assert_stopped(self, name):
        report = self.assert_ended_normally(name)
        self.assertIn("created_at_stop", report)
        self.assertEqual(report["created"], report["created_at_stop"])
        self.assertEqual(sorted(report["closed"]), list(range(report["created"])))
        self.assertEqual(report["popup_bindings"], [program.STOP_EVENT])
        self.assertEqual(
            set(report["stop_sequences"]),
            {"<Key-space>", "<Key-Escape>", "<Button-1>"},
        )

    def test_stop_key_while_drawing_the_heart(self):
        self.assert_stopped("heart")

    def test_stop_key_while_holding_the_heart(self):
        self.assert_stopped("heart_hold")

    def test_stop_key_while_scattering(self):
        self.assert_stopped("scatter")

    def test_stop_key_while_holding_the_full_screen(self):
        self.assert_stopped("scatter_hold")

    def test_stop_key_while_closing(self):
        self.assert_stopped("closing")

    def test_clicking_a_popup_ends_the_process(self):
        self.assert_stopped("click")

    def test_close_button_ends_the_process(self):
        self.assert_stopped("close_button")

    def test_process_ends_after_the_show_finishes(self):
        report = self.assert_ended_normally("natural_end")
        self.assertEqual(report["created"], 120)
        self.assertEqual(report["closed"], list(range(120)))
        self.assertEqual(report["messages"][59], "充實自己")
        self.assertNotIn("充實自己", report["messages"][:59] + report["messages"][60:])
        self.assertLessEqual(set(report["messages"][:59]), set(SHIPPED_SETTINGS["popup"]["messages"]))
        width, height = POPUP_SIZE
        area = program.movable_area(*report["screen"], width, height)
        self.assertEqual(
            report["geometries"][:60],
            [f"{width}x{height}+{left}+{top}" for left, top in program.heart_positions(60, *area)],
        )
        self.assertEqual(report["topmost"], [True] * 120)

    def test_keyboard_focus_moves_before_its_popup_closes(self):
        requests = self.assert_ended_normally("with_focus")["focus_requests"]
        self.assertEqual([request["popup"] for request in requests], [0, 60, 119])
        self.assertEqual(requests[1]["closed_when_shown"], 0)
        self.assertEqual(requests[2]["closed_when_requested"], 60)

    def test_focus_is_not_taken_back_from_other_programs(self):
        requests = self.assert_ended_normally("natural_end")["focus_requests"]
        self.assertEqual([request["popup"] for request in requests], [0])

    def test_single_scattered_popup_is_enough(self):
        report = self.assert_ended_normally("single_scattered")
        self.assertEqual(report["closed"], list(range(61)))

    def test_unexpected_error_ends_the_process(self):
        result, report = self.finished_run("failure")
        self.assertEqual(result.returncode, program.EXIT_FAILURE)
        self.assertIn("模擬建立視窗失敗", result.stderr)
        self.assertEqual(report["created"], 70)
        self.assertEqual(sorted(report["closed"]), list(range(70)))


@unittest.skipUnless(
    sys.platform == "win32",
    "標準函式庫只能在 Windows 投遞真實視窗訊息，也只有 Windows 能建立獨立桌面",
)
class VisibleShowTests(TemporaryDirectoryTestCase):
    crowded_scatter = {
        "heart.window_count": 10,
        "heart.draw_ms": 100,
        "heart.hold_ms": 0,
        "scatter.window_count": 60,
        "scatter.fill_ms": 500,
        "scatter.hold_ms": 0,
        "closing.duration_ms": 300,
    }
    crowded_heart = {
        **crowded_scatter,
        "heart.window_count": 40,
        "scatter.window_count": 20,
    }

    def assert_input_stops(self, settings, moment, trigger):
        self.write_settings(changed_settings(settings))
        scenario = json.dumps({"moment": moment, "trigger": trigger})
        result = run_process([VISIBLE_PROGRAM_PATH, scenario], self.directory)
        self.assertEqual(result.returncode, program.EXIT_OK, result.stderr)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        total = settings["heart.window_count"] + settings["scatter.window_count"]
        self.assertLess(
            report["closed_when_stopped"],
            total,
            "輸入沒有及時處理，動畫已播到自然結束",
        )
        self.assertLessEqual(report["created_when_stopped"] - report["created_when_sent"], 3)
        self.assertGreater(report["visible_when_stopped"], 0)
        self.assertEqual(report["created"], report["created_when_stopped"])
        self.assertLess(report["stopped_at"] - report["sent_at"], 1)

    def test_click_while_scattering(self):
        self.assert_input_stops(self.crowded_scatter, "scatter", "click")

    def test_space_while_scattering(self):
        self.assert_input_stops(self.crowded_scatter, "scatter", "space")

    def test_close_button_while_scattering(self):
        self.assert_input_stops(self.crowded_scatter, "scatter", "close_button")

    def test_click_while_the_heart_is_replaced(self):
        self.assert_input_stops(self.crowded_heart, "swap", "click")

    def test_escape_while_the_heart_is_replaced(self):
        self.assert_input_stops(self.crowded_heart, "swap", "escape")

    def test_click_while_closing(self):
        self.assert_input_stops(self.crowded_heart, "closing", "click")


@unittest.skipUnless(
    sys.platform == "win32",
    "標題列空間要用 Windows 的視窗訊息量測，也只有 Windows 能建立獨立桌面",
)
class PopupLayoutTests(unittest.TestCase):
    def test_shipped_title_and_texts_are_fully_visible(self):
        result = run_process([POPUP_LAYOUT_PATH, program.SETTINGS_PATH])
        self.assertEqual(result.returncode, program.EXIT_OK, result.stderr)
        report = json.loads(result.stdout)
        self.assertGreater(report["title_needed"], 0)
        self.assertLessEqual(report["title_needed"], report["title_available"])
        self.assertEqual(len(report["texts"]), len(SHIPPED_SETTINGS["popup"]["messages"]) + 1)
        for text in report["texts"]:
            with self.subTest(text=text["text"]):
                self.assertEqual(text["available"], list(POPUP_SIZE))
                self.assertLessEqual(text["needed"][0], text["available"][0])
                self.assertLessEqual(text["needed"][1], text["available"][1])


if __name__ == "__main__":
    unittest.main()

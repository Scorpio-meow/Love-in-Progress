# 愛情進行時 (Love in Progress)

![Language](https://img.shields.io/badge/Language-Python%203-blue)
![GUI](https://img.shields.io/badge/GUI-Tkinter-yellowgreen)
![Platform](https://img.shields.io/badge/Platform-Windows%20%2F%20macOS%20%2F%20Linux-orange)
![License](https://img.shields.io/badge/License-MIT-green)

愛情進行時 (Love in Progress) 是一個基於 Python Tkinter 開發的趣味彈窗動畫程式。它會在螢幕上以數學心形曲線軌跡動態繪製多個置頂的溫馨提示視窗，隨後在螢幕隨機位置鋪滿祝福彈窗，並在指定時間後以動畫形式快速依序關閉所有視窗，最後自動結束程式。這是一個適合用於告白、節日驚喜或個人溫馨提醒的趣味小工具。


<p align="center">
  <img src="docs/screenshots/demo.gif" alt="愛情進行時 執行示範動畫" width="640">
</p>

## 目錄

- [執行畫面](#執行畫面)
- [快速開始](#快速開始)
- [功能特點](#功能特點)
- [執行流程](#執行流程)
- [自訂設定](#自訂設定)
- [程式碼架構](#程式碼架構)
- [測試](#測試)
- [常見問題](#常見問題)
- [參與貢獻](#參與貢獻)
- [授權條款](#授權條款)

---

## 執行畫面

> 以下截圖與影片是在 1280×800 解析度的 Linux 桌面上，以改用設定檔之前的版本拍攝。動畫流程相同，但目前的彈窗較寬、標題改為「點文字就停」，散落視窗的數量與各階段時間也以 [config.json](./config.json) 為準。在 Windows 或 macOS 上，視窗外框與字型會依系統而有所不同。

| ① 心形軌跡繪製 | ② 隨機祝福彈窗生成中 |
| :---: | :---: |
| ![心形軌跡](docs/screenshots/heart.png) | ![隨機彈窗生成中](docs/screenshots/filling.png) |
| 100 個彈窗依序沿心形曲線出現，最後一個顯示「充實自己」 | 心形消失後，祝福彈窗開始在螢幕隨機位置出現 |
| **③ 鋪滿整個螢幕** | **④ 依序快速銷毀** |
| ![鋪滿螢幕](docs/screenshots/full.png) | ![依序銷毀](docs/screenshots/closing.png) |
| 彈窗鋪滿螢幕並停留約 10 秒 | 快速依序關閉所有彈窗 |

### 示範影片

完整執行過程（約 22 秒，1280×800，MP4）：[觀看示範影片 demo.mp4](docs/screenshots/demo.mp4)

[![點擊觀看示範影片](docs/screenshots/heart.png)](docs/screenshots/demo.mp4)

---

## 快速開始

### 系統要求

- 已安裝 Python 3.8 以上的環境，不需要安裝任何第三方套件。
- 已安裝 Tkinter 元件。
  - **Windows**：多數 Python 安裝程式已預設內建。
  - **macOS**：若透過 Homebrew 安裝 Python，通常已內建。若未內建，可執行 `brew install python-tk`。
  - **Linux**（例如 Ubuntu/Debian）：若未安裝，請在終端機中執行：
    ```bash
    sudo apt-get install python3-tk
    ```

### 執行步驟

請在終端機中執行以下命令來啟動程式：

```bash
python Love-in-Progress.py
```

[config.json](./config.json) 必須與程式放在同一個資料夾。

### 操作與安全機制

> [!IMPORTANT]
> 執行期間的任何階段，以下任一種方式都會停止建立新彈窗、關閉所有彈窗並結束程式：
>
> - **點擊任一彈窗**的內容區域，或按下它的關閉按鈕
> - 焦點在任一彈窗上時，按下 **空白鍵 (Space)** 或 **Esc**
>
> 觸發後會立刻停止建立新彈窗並開始關閉。畫面上有數百個彈窗時，全部關閉可能需要數秒；接近 600 個的上限時可能超過 10 秒。

不想退出時，請避免點到彈窗的內容；點擊或拖曳標題列不會觸發退出。

---

## 功能特點

- **心形軌跡繪製**：利用心形數學公式計算螢幕座標點，依序動態生成彈窗，在螢幕中央拼出一個愛心形狀。螢幕較小時會等比例縮小，不會被裁切。
- **隨機祝福彈窗**：心形彈窗消失後，會在螢幕隨機位置快速生成鋪滿螢幕的隨機祝福語彈窗。
- **自動關閉動畫**：所有隨機彈窗停留一段時間後，會以極快的速度依序關閉，全部關閉後程式自動結束。
- **隨機祝福語與顏色**：每次生成的彈窗會隨機從設定檔的詞庫與色系中挑選。
- **安全退出機制**：任何階段都能以點擊彈窗、空白鍵或 Esc 關閉所有視窗並結束程式。
- **設定檔自訂**：文字、顏色、字型、視窗數量與各階段時間都能在 `config.json` 調整，不必修改程式碼。

---

## 執行流程

```mermaid
flowchart LR
    A[啟動程式] --> S{檢查 config.json}
    S -- 有問題 --> E1[說明有問題的欄位<br/>結束碼 2]
    S -- 正確 --> B[計算心形座標]
    B --> C[依序生成彈窗<br/>拼出愛心]
    C --> D[心形停留]
    D --> E[依序關閉心形彈窗<br/>再於隨機位置鋪滿祝福彈窗]
    E --> F[全螢幕停留]
    F --> G[依序關閉]
    G --> H[自動結束<br/>結束碼 0]
    C & D & E & F & G -. 點擊彈窗、空白鍵或 Esc .-> X[關閉全部並結束<br/>結束碼 0]
```

| 階段 | 預設時間 | 對應欄位 |
| :--- | :--- | :--- |
| 心形軌跡繪製 | 3 秒 | `heart.draw_ms` |
| 心形停留 | 2.5 秒 | `heart.hold_ms` |
| 關閉心形 | 盡快完成，視電腦速度而定 | 無 |
| 隨機彈窗鋪滿 | 3.5 秒 | `scatter.fill_ms` |
| 全螢幕停留 | 10 秒 | `scatter.hold_ms` |
| 依序關閉 | 1 秒 | `closing.duration_ms` |

繪製、鋪滿與關閉的時間是目標值。每建立或關閉一個彈窗前，程式都會先處理完等待中的點擊與按鍵，因此電腦較慢時播放時間會變長，但不會延誤退出。以預設設定播完整個流程約需 30 秒，電腦忙碌時可能接近一分鐘。

---

## 自訂設定

所有可調整的內容都在 [config.json](./config.json)，請用 UTF-8 編碼儲存。每個欄位都必填，時間單位為毫秒（1000 毫秒等於 1 秒）。

| 欄位 | 說明 | 預設值 | 允許範圍 |
| :--- | :--- | :--- | :--- |
| `popup.title` | 彈窗標題，預設用來提示對方怎麼停止 | `點文字就停` | 1～100 字 |
| `popup.width` | 彈窗寬度（像素），太窄時標題會被截斷 | `240` | 120～600 |
| `popup.height` | 彈窗高度（像素） | `60` | 40～400 |
| `popup.messages` | 隨機挑選的祝福語 | 8 句祝福語 | 至少一句，每句 1～100 字 |
| `popup.background_colors` | 隨機挑選的背景顏色 | 6 種粉嫩色 | 至少一種，Tk 顏色名稱或 `#RRGGBB` 色碼 |
| `popup.text_color` | 文字顏色 | `black` | Tk 顏色名稱或 `#RRGGBB` 色碼 |
| `popup.font_family` | 字型名稱 | `Microsoft JhengHei` | 1～100 字 |
| `popup.font_size` | 字型大小（點） | `14` | 6～72 |
| `heart.window_count` | 心形的彈窗數 | `100` | 10～599 |
| `heart.ending_message` | 心形最後一個彈窗的文字 | `充實自己` | 1～100 字 |
| `heart.draw_ms` | 畫出心形的時間 | `3000` | 1～60000 |
| `heart.hold_ms` | 心形停留的時間 | `2500` | 0～300000 |
| `scatter.window_count` | 散落的彈窗數 | `350` | 1～590 |
| `scatter.fill_ms` | 鋪滿螢幕的時間 | `3500` | 1～60000 |
| `scatter.hold_ms` | 鋪滿後停留的時間 | `10000` | 0～300000 |
| `closing.duration_ms` | 依序關閉的時間 | `1000` | 1～60000 |

`heart.window_count` 與 `scatter.window_count` 合計不能超過 **600**，避免拖慢電腦。

設定檔不存在、格式錯誤、缺少欄位或數值超出範圍時，程式不會顯示任何彈窗，而是在終端機說明有問題的欄位並結束，例如：

```text
設定有問題：欄位 scatter.window_count 必須是 1 到 590 之間的整數，目前是 5000
```

| 結束碼 | 意義 |
| :---: | :--- |
| `0` | 自然播完，或使用者主動退出 |
| `1` | 執行時發生未預期的錯誤 |
| `2` | 設定檔有問題 |

---

## 程式碼架構

主程式是單一檔案 [Love-in-Progress.py](./Love-in-Progress.py)，設定放在 [config.json](./config.json)。主要組成如下：

- **`load_settings(path)`**：讀取並驗證設定檔，有問題時指出是哪個欄位。
- **`heart_positions(count, area_width, area_height)`**：純函式，依心形曲線公式計算每個彈窗的座標，並依可用範圍縮放。
- **`LoveShow`**：控制整個流程。每個階段都用 Tkinter 的 `after()` 排程，等待期間仍能處理點擊與按鍵；`stop()` 會取消排程、關閉所有視窗並讓程式結束。
- **`main()`**：載入設定、啟動 `LoveShow` 並回傳結束碼。

---

## 測試

測試只使用標準函式庫的 `unittest`，約一分鐘內跑完。在 Windows 上，所有會開啟視窗的測試都在獨立的桌面執行，不會出現在你的桌面或搶走焦點：

```bash
python -B -m unittest discover -s tests
```

在沒有桌面環境的 Linux 上，請用 `xvfb-run` 執行：

```bash
xvfb-run -a python3 -B -m unittest discover -s tests
```

推送到 `main` 或建立 Pull Request 時，GitHub Actions 會在 Linux 上自動執行測試。其中兩類測試只在 Windows 執行：「可見視窗加上真實滑鼠與鍵盤訊息」是因為標準函式庫無法在 Linux 上送出這類輸入，「標題與文字是否完整顯示」則是因為要用 Windows 的視窗訊息量測標題列。

---

## 常見問題

**Q：執行時出現 `ModuleNotFoundError: No module named 'tkinter'`？**
A：你的 Python 沒有安裝 Tkinter，請依照上方「系統要求」安裝對應套件。

**Q：彈窗上的中文顯示為方框或字型不同？**
A：程式預設使用 Windows 內建的繁體中文字型「Microsoft JhengHei」（微軟正黑體）。macOS 與 Linux 通常沒有這個字型，Tkinter 會自動改用其他字型，文字可能顯示為方框或其他地區的字形。請將 `config.json` 的 `popup.font_family` 改為系統已有的繁體中文字型：macOS 可用 `PingFang TC`；Ubuntu/Debian 可先執行 `sudo apt-get install fonts-noto-cjk`，再改為 `Noto Sans CJK TC`。

**Q：按下空白鍵或 Esc 沒有反應？**
A：按鍵只有在焦點位於彈窗上時才有效，程式不會監聽其他視窗的鍵盤輸入。請直接點擊任一彈窗，程式就會結束；只用鍵盤時，可用 `Alt + Tab`（macOS 為 `Command + Tab`）切換到彈窗後再按鍵。若中文輸入法攔截了空白鍵，請改按 Esc。

**Q：程式一閃就結束，沒有出現彈窗？**
A：通常是設定檔有問題。請在終端機中執行 `python Love-in-Progress.py`，查看說明是哪個欄位需要修正。

**Q：文字或標題太長，在彈窗裡顯示不完整？**
A：文字會在彈窗寬度內自動換行。若仍放不下，請加大 `popup.width` 與 `popup.height`，或縮小 `popup.font_size`。標題不會換行，被截斷時請加大 `popup.width` 或改用較短的標題。

**Q：彈窗數量太多，電腦變慢？**
A：請調低 `config.json` 的 `scatter.window_count`。

**Q：螢幕解析度很高，彈窗沒有鋪滿？**
A：請調高 `scatter.window_count`（與心形合計最多 600 個），或加大 `popup.width` 與 `popup.height`。

---

## 參與貢獻

歡迎提交 Issue 或 Pull Request！開始之前請先閱讀：

- [貢獻指南](./CONTRIBUTING.md)：開發環境、Commit 規範與 Pull Request 流程
- [行為準則](./CODE_OF_CONDUCT.md)：參與社群的互動規範
- [安全性政策](./SECURITY.md)：如何私下回報安全性漏洞
- [無障礙聲明](./ACCESSIBILITY.md)：支援環境、已知限制與回報管道

---

## 授權條款

本專案採用 [MIT License](./LICENSE) 授權釋出。

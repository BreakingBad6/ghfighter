# GHFighter

一款基于 Python + PyQt（兼容 PyQt6 / PyQt5）打造的五字母英文猜词桌面游戏。内置 1,920 个精选答案词、音标与中文释义，支持自由畅玩与每日挑战，兼顾流畅动画与离线词典学习体验。

---

## 核心特性

- **双游戏模式**
  - **自由模式**：不限局数随机抽题，自动规避近期已猜词汇。
  - **每日一词**：按日期确定性生成每日谜题，自动持久化当日猜测进度。
- **内置词库与词义提示**
  - 收录 `1,920` 个精选五字母答案词与 `7,255+` 个有效猜测词（见 `data/`）。
  - 每局结束后展示目标单词的音标与中文释义，方便边玩边记忆。
- **进阶玩法与辅助**
  - **困难模式（Hard Mode）**：严格要求后续猜测复用已揭示的绿色/黄色字母及其最小出现次数。
  - **智能提示（仅自由模式）**：每局 2 次机会——第 1 次排除答案中不存在的高频字母，第 2 次提示答案中包含的一个字母（不透露位置）。
  - **查看答案（仅自由模式）**：带二次确认弹窗，避免误触；查看后本局计为未完成。
- **精致桌面交互**
  - 独立绘制的方格输入弹跳、3D 翻转揭晓、无效词行抖动与猜中波浪动画。
  - 支持 **深色 / 浅色主题** 及 **色盲高对比度模式**。
  - 提供 4 档窗口分辨率预设（紧凑 `540×740` / 标准 `680×860` / 大号 `860×980` / 超大 `1280×960`）以及 `F11` 全屏自适应缩放。
- **本地战绩统计与分享**
  - 记录局数、胜率、当前连胜、最高连胜和 1–6 步猜中分布。
  - 一键复制 Emoji 战绩网格用于分享。

---

## 快速开始

### 方式一：直接运行 Windows 可执行版（推荐）

前往本仓库的 **Releases** 页面下载最新版的 `GHFighter.exe`，双击即可运行，无需安装 Python。

### 方式二：从源码运行

需要 Python `3.10+`：

```bash
# 1. 克隆仓库
git clone https://github.com/BreakingBad6/ghfighter.git
cd ghfighter

# 2. 安装依赖（PyQt6 或 PyQt5 均可）
pip install -r requirements.txt

# 3. 启动游戏
python main.py
```

Windows 下也可在装好依赖后直接双击 `run_ghfighter.bat` 无控制台窗口启动。

---

## 快捷键

| 按键 | 功能 |
| --- | --- |
| `A` – `Z` | 输入字母 |
| `Enter` | 提交猜测（自由模式局末按 Enter 快速开新局） |
| `Backspace` / `Delete` | 删除最后一个字母 |
| `Ctrl + N` | 开始新一局（自由模式） |
| `F11` / `Esc` | 进入 / 退出全屏 |

---

## 项目结构

```text
ghfighter/
├── main.py                # 桌面主窗口、矢量图标绘制与入口
├── game.py                # 核心猜词引擎、每日出题、提示与本地存档
├── widgets.py             # 自定义动画方格、虚拟键盘与各类弹窗
├── theme.py               # 深色 / 浅色 / 高对比度主题配色
├── qt_compat.py           # PyQt6 / PyQt5 统一兼容层
├── ghfighter.ico          # 多分辨率应用图标
├── run_ghfighter.bat      # Windows 快速启动脚本
├── data/
│   ├── answers.txt        # 1,920 个五字母答案词库
│   ├── valid_guesses.txt  # 合法猜测词库
│   └── definitions.json   # 答案词音标与中文释义
└── tests/
    └── test_ghfighter.py  # 核心逻辑单元测试与离屏 GUI 测试
```

---

## 运行测试

```bash
# 单元测试 + 离屏 Qt GUI 测试
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

---

## 自行打包 Windows 单文件 EXE

```bash
pip install PyQt6 pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed \
  --name GHFighter \
  --icon ghfighter.ico \
  --add-data "data;data" \
  --exclude-module PyQt5 \
  main.py
```

生成的可执行文件位于 `dist/GHFighter.exe`。打包版会将个人战绩保存在 `%APPDATA%\GHFighter\stats.json`。

---

## 开源协议

本项目基于 [GNU General Public License v3.0 (GPL-3.0)](LICENSE) 开源（由于依赖 PyQt6 / PyQt5 开源版）。

# PFD Desk Clock

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)](https://www.microsoft.com/windows)

<img width="182" height="153" alt="image" src="https://github.com/user-attachments/assets/3023673d-7c0a-4a94-ac42-dc9d09b905d9" />
<img width="178" height="152" alt="image" src="https://github.com/user-attachments/assets/0244b57a-5186-4fcc-85e9-e6d493cd4a60" />


一个复刻 **《凉宫春日的忧郁》16话结尾时钟** 效果的 Windows 桌面透明时钟挂件。  
表盘整体每秒逆时针转动 6°，红色秒针固定在正上方不动，看起来就像秒针在表盘刻度上逐秒扫过。

## 直接下载

如果你不想安装 Python，可以直接到本仓库的 **Releases** 页面下载 `PFD-Desk-Clock.exe`，双击即可运行，无需安装任何运行环境。

## 功能

- 纯透明、无边框、始终置顶的桌面挂件
- 表盘（刻度、数字、时针、分针）每秒逆时针转动 6°
- 红色秒针固定在正上方，红色中心点
- 右键菜单可在 **白色表盘 / 黑色表盘** 之间切换，秒针始终为红色
- 左键按住窗口任意位置即可拖动；透明区域同样拦截鼠标，不会点到后面的桌面图标
- 自动记住窗口位置和配色方案
- 单实例运行，重复启动不会产生多个挂件
- 高 DPI 屏幕适配，抗锯齿渲染

## 运行环境

- Windows 10 / 11
- Python 3.8 及以上
- [Pillow](https://python-pillow.org/)（`pip install -r requirements.txt`）

## 启动方式

直接双击 `启动时钟.bat`。

脚本默认使用：

```text
%LOCALAPPDATA%\Programs\Python\Python38\pythonw.exe
```

如果你的 Python 安装路径不同，修改 `启动时钟.bat` 里的 `PYW` 变量即可，或者直接运行：

```bat
pythonw clock_widget.pyw
```

## 操作说明

| 操作 | 效果 |
| --- | --- |
| 左键按住任意位置拖动 | 移动挂件 |
| 右键 | 打开菜单：切换白色/黑色表盘、退出时钟 |
| 右键 -> 退出时钟 | 关闭挂件 |

配置保存在 `%APPDATA%\PfdDeskClock\`：

- `pos.txt`：上次窗口位置
- `theme.txt`：上次配色主题（`white` / `black`）

## 自定义

打开 `clock_widget.pyw`，顶部有可调参数：

```python
SCALE = 1.25          # 整体缩放，例如改成 1.5 会更大
BASE_W, BASE_H = 240, 230
CX, CY, R = 120, 118, 102
```

## 文件说明

```text
.
├── clock_widget.pyw          # 主程序（Win32 分层窗口 + Pillow 渲染）
├── 启动时钟.bat               # 双击启动脚本（需要 Python）
├── requirements.txt          # Python 依赖
├── .github/workflows/        # 自动构建并发布独立 exe
└── README.md
```

## 实现说明

- 使用 Win32 `UpdateLayeredWindow` 实现逐像素透明分层窗口；
- 使用 Pillow 超采样渲染表盘，再缩放到目标尺寸并预乘 alpha；
- 表盘角度按秒计算：`dialRot = -秒数 × 6°`，时针、分针角度也同步叠加 `dialRot`，因此相对表盘刻度仍然指向正确时刻；
- 窗口通过 `WM_NCHITTEST` 返回 `HTCLIENT`，并将背景 alpha 设为 1（肉眼仍透明），让整个窗口矩形都能接收鼠标事件；
- 左键拖动通过 `WM_NCLBUTTONDOWN + HTCAPTION` 交给系统原生窗口拖动。

## License

[MIT](LICENSE)

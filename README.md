# PFD Desk Clock

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Android-lightgrey)](https://www.microsoft.com/windows)

<img width="182" height="153" alt="image" src="https://github.com/user-attachments/assets/3023673d-7c0a-4a94-ac42-dc9d09b905d9" />
<img width="178" height="152" alt="image" src="https://github.com/user-attachments/assets/0244b57a-5186-4fcc-85e9-e6d493cd4a60" />


一个复刻 **《凉宫春日的忧郁》16话结尾时钟** 效果的桌面透明时钟挂件（Windows 桌面版 + Android 悬浮窗版）。  
表盘整体每秒逆时针转动 6°，红色秒针固定在正上方不动，看起来就像秒针在表盘刻度上逐秒扫过。

## 直接下载

到本仓库的 **Releases** 页面下载：

- **Windows（v1.1.0）**：`PFD-Desk-Clock.exe`，新增右键“自适应主题”，双击即可运行，无需安装任何运行环境。
- **Android（v1.0.0，未改动）**：`PFD-Clock.apk`，请在 **v1.0.0** Release 下载，安装后按提示开启“显示在其他应用上层”权限即可使用。

> 版本说明：`v1.0.0` 保留原版 Windows exe 与 Android apk，不再覆盖；`v1.1.0` 仅更新 Windows 版，新增自适应主题。

## 功能

- 纯透明、无边框、始终置顶的桌面/悬浮挂件
- 表盘（刻度、数字、时针、分针）每秒逆时针转动 6%
- 红色秒针固定在正上方，红色中心点
- Windows 右键菜单支持 **自适应主题**、**白色 / 黑色表盘** 切换，红色秒针始终不变
- **自适应主题**：自动读取表盘背后的真实桌面背景，暗背景显示白色表盘，亮背景显示黑色表盘；一半亮一半暗时，横跨明暗交界的数字、刻度、指针会按所在位置逐像素取反（暗处白、亮处黑）
- 按住任意位置即可拖动；透明区域同样拦截触摸/鼠标，不会点到后面的图标
- 自动记住窗口位置和配色方案
- Windows 版单实例运行，高 DPI 适配、抗锯齿渲染

## 运行环境

- Windows 10 / 11，Python 3.8 及以上，[Pillow](https://python-pillow.org/)（`pip install -r requirements.txt`）
- Android 8.0 及以上（直接安装 `PFD-Clock.apk`）

## 启动方式（Windows）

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

| 平台 | 操作 | 效果 |
| --- | --- | --- |
| Windows | 左键按住任意位置拖动 | 移动挂件 |
| Windows | 右键 | 打开菜单：自适应主题（可勾选）、切换白色/黑色表盘、退出时钟 |
| Android | 单指按住表盘任意位置拖动 | 移动悬浮时钟 |
| Android | 长按表盘约半秒 | 打开菜单：切换黑色/白色表盘、退出挂件 |

Windows 配置保存在 `%APPDATA%\PfdDeskClock\`：

- `pos.txt`：上次窗口位置
- `theme.txt`：上次主题（`white` / `black` / `auto`，第二行记录最近一次的固定黑白主题）

Android 版首次打开会跳转到系统的“显示在其他应用上层”权限页，授权后自动出现透明悬浮时钟。如悬浮窗被手机系统拦截，请同时在系统设置中允许本应用的后台运行/自启动。

## 自定义（Windows）

打开 `clock_widget.pyw`，顶部有可调参数：

```python
SCALE = 1.25          # 整体缩放，例如改成 1.5 会更大
BASE_W, BASE_H = 240, 230
CX, CY, R = 120, 118, 102
```

## 文件说明

```text
.
├── clock_widget.pyw          # Windows 主程序（Win32 分层窗口 + Pillow 渲染，v1.1.0）
├── 启动时钟.bat               # Windows 双击启动脚本（需要 Python）
├── requirements.txt          # Python 依赖
├── android/                  # Android 悬浮时钟源码（v1.0.0）
├── .github/workflows/        # 自动构建并发布 Windows 独立 exe（v1.1.0 起）
└── README.md
```

## 实现说明

- Windows 使用 Win32 `UpdateLayeredWindow` 实现逐像素透明分层窗口；Android 使用 `TYPE_APPLICATION_OVERLAY` 悬浮窗 + 自定义 View 绘制；
- 表盘角度按秒计算：`dialRot = -秒数 × 6°`，时针、分针角度也同步叠加 `dialRot`，因此相对表盘刻度仍然指向正确时刻；
- 自适应主题在每秒重绘前同步抓取表盘背后的桌面像素，轻微模糊取亮度后逐像素决定前景色：背景暗的地方用白色，背景亮的地方用黑色；抓取时临时隐藏挂件几毫秒后立即恢复，不进入消息循环；
- Windows 窗口通过 `WM_NCHITTEST` 返回 `HTCLIENT`，并将背景 alpha 设为 1（肉眼仍透明），让整个窗口矩形都能接收鼠标事件；Android 整个矩形悬浮窗同样拦截触摸；
- Windows 左键拖动通过 `WM_NCLBUTTONDOWN + HTCAPTION` 交给系统原生窗口拖动；Android 通过更新 `WindowManager.LayoutParams` 的 x/y 实现拖动。

## License

[MIT](LICENSE)

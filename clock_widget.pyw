# -*- coding: utf-8 -*-
"""
PFD 时钟 —— Windows 桌面透明挂件
- 无边框、背景透明，整个矩形窗口都接收鼠标，不会点到后面的桌面图标
- 左键按住窗口任意位置即可拖动；右键任意位置弹出菜单（含自适应主题）
- 表盘每秒逆时针转 6°，红色秒针固定垂直向上
- 底部日期时间已去掉，只保留圆形表盘
- 自适应主题：根据表盘背后的实际背景逐像素取反，暗底白字、亮底黑字
"""

__version__ = "1.1.0"

import ctypes
import datetime
import math
import os
import traceback
from ctypes import wintypes

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

# ---------------- 可调参数 ----------------
SCALE = 1.25          # 整体缩放，想大一点就改 1.5
BASE_W, BASE_H = 240, 230
CX, CY, R = 120, 118, 102
NUM_RADIUS = 76.0

OUT_W = int(round(BASE_W * SCALE))
OUT_H = int(round(BASE_H * SCALE))
SS = 4                # 超采样倍数，越大边缘越顺滑

# ---------------- Win32 常量 ----------------
WS_POPUP = 0x80000000
WS_EX_LAYERED = 0x00080000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008
SW_HIDE = 0
SW_SHOWNOACTIVATE = 4

WM_DESTROY = 0x0002
WM_TIMER = 0x0113
WM_NCHITTEST = 0x0084
WM_LBUTTONDOWN = 0x0201
WM_RBUTTONUP = 0x0205
WM_NCLBUTTONDOWN = 0x00A1
WM_ENTERSIZEMOVE = 0x0231
WM_EXITSIZEMOVE = 0x0232
WM_CLOSE = 0x0010

HTCLIENT = 1
HTCAPTION = 2

ULW_ALPHA = 0x00000002
AC_SRC_OVER = 0
AC_SRC_ALPHA = 1
DIB_RGB_COLORS = 0

SM_CXSCREEN = 0
SM_CYSCREEN = 1

IDC_ARROW = 32512
TPM_RETURNCMD = 0x0100
MF_STRING = 0x00000000
MF_CHECKED = 0x00000008
MF_SEPARATOR = 0x00000800
SRCCOPY = 0x00CC0020

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT,
                             wintypes.WPARAM, wintypes.LPARAM)

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", BITMAPINFOHEADER),
        ("bmiColors", wintypes.DWORD * 3),
    ]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_ubyte),
        ("BlendFlags", ctypes.c_ubyte),
        ("SourceConstantAlpha", ctypes.c_ubyte),
        ("AlphaFormat", ctypes.c_ubyte),
    ]


# 明确声明参数类型，避免 64 位下句柄被截断
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT,
                                  wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                                wintypes.WPARAM, wintypes.LPARAM]
user32.SendMessageW.restype = LRESULT
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
]
user32.CreateWindowExW.restype = wintypes.HWND
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.UpdateLayeredWindow.argtypes = [
    wintypes.HWND, wintypes.HDC, ctypes.POINTER(wintypes.POINT),
    ctypes.POINTER(wintypes.SIZE), wintypes.HDC, ctypes.POINTER(wintypes.POINT),
    wintypes.DWORD, ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD,
]
user32.UpdateLayeredWindow.restype = wintypes.BOOL
user32.ReleaseCapture.argtypes = []
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT,
                               ctypes.c_size_t, wintypes.LPCWSTR]
user32.TrackPopupMenu.argtypes = [
    wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, wintypes.HWND, wintypes.LPVOID,
]
user32.TrackPopupMenu.restype = wintypes.BOOL
user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.PostQuitMessage.argtypes = [ctypes.c_int]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t,
                            wintypes.UINT, wintypes.LPVOID]
user32.SetProcessDPIAware.argtypes = []
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL

gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateDIBSection.argtypes = [
    wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
    ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD,
]
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.BitBlt.argtypes = [
    wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD,
]
gdi32.BitBlt.restype = wintypes.BOOL

user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]


def load_font(size_logical):
    """按逻辑像素大小加载字体，优先 Segoe UI。"""
    pixel_size = max(8, int(round(size_logical * SS)))
    candidates = [
        r"C:\Windows\Fonts\segoeuisl.ttf",
        r"C:\Windows\Fonts\segoeuil.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, pixel_size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT_NUM = load_font(17)


def render_clock(now, black_theme=False):
    """渲染一张透明底 RGBA 图，再预乘 alpha 缩小到成品尺寸。"""
    w = BASE_W * SS
    h = BASE_H * SS

    def s(v):
        return v * SS

    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    if black_theme:
        white = (0, 0, 0, 255)
        light_gray = (28, 28, 28, 255)
    else:
        white = (255, 255, 255, 255)
        light_gray = (225, 225, 225, 255)
    red = (255, 32, 32, 255)

    cx, cy, r = s(CX), s(CY), s(R)
    dial_rot = -now.second * 6.0

    # 单层细白外圈，干净清爽
    outer_w = max(1, int(round(s(1.5))))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                 outline=white, width=outer_w)

    # 60 个细刻度：小刻度短而细，整点刻度稍长稍粗
    for i in range(60):
        a = math.radians(i * 6.0 + dial_rot)
        outer = R - 6
        if i % 5 == 0:
            inner = R - 17
            tick_color = white
            tick_w = max(1, int(round(s(1.6))))
        else:
            inner = R - 12
            tick_color = light_gray
            tick_w = max(1, int(round(s(1.0))))
        x1 = s(CX + math.sin(a) * inner)
        y1 = s(CY - math.cos(a) * inner)
        x2 = s(CX + math.sin(a) * outer)
        y2 = s(CY - math.cos(a) * outer)
        draw.line([(x1, y1), (x2, y2)], fill=tick_color, width=tick_w)

    # 1~12 数字，细体字，跟表盘一起转
    for n in range(1, 13):
        a = math.radians(n * 30.0 + dial_rot)
        tx = s(CX + math.sin(a) * NUM_RADIUS)
        ty = s(CY - math.cos(a) * NUM_RADIUS)
        draw.text((tx, ty), str(n), font=FONT_NUM, fill=white, anchor="mm")

    def thick_line(angle_deg, length, thickness, color):
        a = math.radians(angle_deg)
        dx, dy = math.sin(a), -math.cos(a)
        x0, y0 = s(CX), s(CY)
        x1 = s(CX + dx * length)
        y1 = s(CY + dy * length)
        draw.line([(x0, y0), (x1, y1)], fill=color,
                  width=max(1, int(round(s(thickness)))))

    minute_angle = (now.minute + now.second / 60.0) * 6.0 + dial_rot
    hour_angle = ((now.hour % 12) + now.minute / 60.0 +
                  now.second / 3600.0) * 30.0 + dial_rot
    thick_line(hour_angle, 47.0, 4.0, white)
    thick_line(minute_angle, 71.0, 2.5, white)
    # 红色秒针：固定在正上方
    thick_line(0.0, R - 16.0, 1.8, red)
    dot_r = s(4.6)
    draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=red)

    # Pillow 缩放 RGBA 时会自行处理透明边缘；缩放完成后
    # 再预乘一次 alpha 给 Windows 分层窗口使用，避免边缘发灰、发糊。
    out = layer.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)
    rr, gg, bb, aa = out.split()
    rr = ImageChops.multiply(rr, aa)
    gg = ImageChops.multiply(gg, aa)
    bb = ImageChops.multiply(bb, aa)

    # 背景像素保留 alpha=1（肉眼仍透明），否则分层窗口会把它当鼠标穿透区。
    aa = ImageChops.lighter(aa, Image.new("L", out.size, 1))

    # Windows DIB 需要 BGRA 顺序
    bgra = Image.merge("RGBA", (bb, gg, rr, aa))
    return bgra.tobytes()


def render_clock_adaptive(now, bg_image):
    """自适应主题：按表盘背后每个像素的明暗选择黑/白前景。

    背景暗的地方画白色，背景亮的地方画黑色；同一根刻度/数字横跨
    明暗交界时，覆盖在暗处的部分自动变白、亮处的部分自动变黑。
    红色秒针和中心点保持红色不变。
    """
    w = BASE_W * SS
    h = BASE_H * SS

    def s(v):
        return v * SS

    # 分三层灰度蒙版绘制：主要元素、小刻度、红色秒针
    primary = Image.new("L", (w, h), 0)
    minor = Image.new("L", (w, h), 0)
    red = Image.new("L", (w, h), 0)
    dp = ImageDraw.Draw(primary)
    dm = ImageDraw.Draw(minor)
    dr = ImageDraw.Draw(red)

    cx, cy, r = s(CX), s(CY), s(R)
    dial_rot = -now.second * 6.0

    # 外圈
    outer_w = max(1, int(round(s(1.5))))
    dp.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=outer_w)

    # 60 个刻度
    for i in range(60):
        a = math.radians(i * 6.0 + dial_rot)
        outer = R - 6
        if i % 5 == 0:
            inner = R - 17
            target = dp
            tick_w = max(1, int(round(s(1.6))))
        else:
            inner = R - 12
            target = dm
            tick_w = max(1, int(round(s(1.0))))
        x1 = s(CX + math.sin(a) * inner)
        y1 = s(CY - math.cos(a) * inner)
        x2 = s(CX + math.sin(a) * outer)
        y2 = s(CY - math.cos(a) * outer)
        target.line([(x1, y1), (x2, y2)], fill=255, width=tick_w)

    # 1~12 数字
    for n in range(1, 13):
        a = math.radians(n * 30.0 + dial_rot)
        tx = s(CX + math.sin(a) * NUM_RADIUS)
        ty = s(CY - math.cos(a) * NUM_RADIUS)
        dp.text((tx, ty), str(n), font=FONT_NUM, fill=255, anchor="mm")

    def thick_line(draw_obj, angle_deg, length, thickness):
        a = math.radians(angle_deg)
        dx, dy = math.sin(a), -math.cos(a)
        x0, y0 = s(CX), s(CY)
        x1 = s(CX + dx * length)
        y1 = s(CY + dy * length)
        draw_obj.line([(x0, y0), (x1, y1)], fill=255,
                      width=max(1, int(round(s(thickness)))))

    minute_angle = (now.minute + now.second / 60.0) * 6.0 + dial_rot
    hour_angle = ((now.hour % 12) + now.minute / 60.0 +
                  now.second / 3600.0) * 30.0 + dial_rot
    thick_line(dp, hour_angle, 47.0, 4.0)
    thick_line(dp, minute_angle, 71.0, 2.5)
    thick_line(dr, 0.0, R - 16.0, 1.8)
    dot_r = s(4.6)
    dr.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=255)

    size = (OUT_W, OUT_H)
    primary = primary.resize(size, Image.Resampling.LANCZOS)
    minor = minor.resize(size, Image.Resampling.LANCZOS)
    minor = minor.point([(v * 230) // 255 for v in range(256)])
    red = red.resize(size, Image.Resampling.LANCZOS)

    fg_alpha = ImageChops.lighter(primary, minor)

    # 背景亮度：轻微模糊后再判断，避免壁纸/文字的单像素噪点让线条跳色
    if bg_image.size != size:
        bg_image = bg_image.resize(size, Image.Resampling.BILINEAR)
    lum = bg_image.convert("L").filter(ImageFilter.GaussianBlur(radius=1.5))
    # 背景暗 -> 该像素前景选白色；背景亮 -> 前景选黑色
    dark_mask = lum.point([255 if v < 128 else 0 for v in range(256)])

    # 主体层：RGB 用 dark_mask 决定白或黑，alpha 用线条覆盖率
    main_layer = Image.merge("RGBA", (dark_mask, dark_mask, dark_mask, fg_alpha))
    # 红色秒针层
    r_const = Image.new("L", size, 255)
    gb_const = Image.new("L", size, 32)
    red_layer = Image.merge("RGBA", (r_const, gb_const, gb_const, red))

    out = Image.alpha_composite(main_layer, red_layer)
    rr, gg, bb, aa = out.split()
    rr = ImageChops.multiply(rr, aa)
    gg = ImageChops.multiply(gg, aa)
    bb = ImageChops.multiply(bb, aa)
    aa = ImageChops.lighter(aa, Image.new("L", size, 1))
    bgra = Image.merge("RGBA", (bb, gg, rr, aa))
    return bgra.tobytes()


# ---------------- 全局状态 ----------------
g_hwnd = None
g_wndproc = None
g_last_second = -1
g_mem_dc = None
g_dib = None
g_old_bitmap = None
g_bits = ctypes.c_void_p()
g_cap_dc = None
g_cap_dib = None
g_cap_old_bitmap = None
g_cap_bits = ctypes.c_void_p()
g_theme_mode = "white"      # white / black / auto
g_black_theme = False       # 最近一次手动固定主题：False=白，True=黑
g_last_bg = None            # 最近一次捕获到的背景（自适应主题用）
g_in_move = False
g_menu_open = False


def config_dir():
    base = os.environ.get("APPDATA") or os.path.dirname(os.path.abspath(__file__))
    folder = os.path.join(base, "PfdDeskClock")
    try:
        os.makedirs(folder, exist_ok=True)
    except Exception:
        folder = os.path.dirname(os.path.abspath(__file__))
    return folder


def config_pos_path():
    return os.path.join(config_dir(), "pos.txt")


def config_theme_path():
    return os.path.join(config_dir(), "theme.txt")


def load_theme_state():
    mode = "white"
    prev_black = False
    try:
        with open(config_theme_path(), "r", encoding="utf-8") as f:
            parts = f.read().strip().lower().split()
        if parts:
            first = parts[0]
            if first in ("white", "black", "auto"):
                mode = first
        if mode == "black":
            prev_black = True
        elif mode == "white":
            prev_black = False
        elif len(parts) > 1 and parts[1] == "black":
            prev_black = True
    except Exception:
        pass
    return mode, prev_black


def save_theme_state():
    try:
        with open(config_theme_path(), "w", encoding="utf-8") as f:
            f.write("%s\n" % g_theme_mode)
            f.write("black\n" if g_black_theme else "white\n")
    except Exception:
        pass


def load_position():
    screen_w = user32.GetSystemMetrics(SM_CXSCREEN)
    screen_h = user32.GetSystemMetrics(SM_CYSCREEN)
    default_x = max(0, screen_w - OUT_W - 80)
    default_y = 80
    try:
        with open(config_pos_path(), "r", encoding="utf-8") as f:
            parts = f.read().split()
            x, y = int(parts[0]), int(parts[1])
    except Exception:
        x, y = default_x, default_y
    x = min(max(x, 0), max(0, screen_w - OUT_W))
    y = min(max(y, 0), max(0, screen_h - OUT_H))
    return x, y


def save_position():
    if not g_hwnd:
        return
    rect = wintypes.RECT()
    if user32.GetWindowRect(g_hwnd, ctypes.byref(rect)):
        try:
            with open(config_pos_path(), "w", encoding="utf-8") as f:
                f.write("%d %d\n" % (rect.left, rect.top))
        except Exception:
            pass


def ensure_dib():
    global g_mem_dc, g_dib, g_old_bitmap
    if g_mem_dc:
        return
    screen_dc = user32.GetDC(None)
    g_mem_dc = gdi32.CreateCompatibleDC(screen_dc)
    user32.ReleaseDC(None, screen_dc)

    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = OUT_W
    bmi.bmiHeader.biHeight = -OUT_H      # 负数 = 自上而下
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0      # BI_RGB
    g_dib = gdi32.CreateDIBSection(g_mem_dc, ctypes.byref(bmi),
                                   DIB_RGB_COLORS,
                                   ctypes.byref(g_bits), None, 0)
    g_old_bitmap = gdi32.SelectObject(g_mem_dc, g_dib)


def ensure_capture_dib():
    """创建一块用于抓取屏幕背景的 DIB。"""
    global g_cap_dc, g_cap_dib, g_cap_old_bitmap
    if g_cap_dc:
        return
    screen_dc = user32.GetDC(None)
    g_cap_dc = gdi32.CreateCompatibleDC(screen_dc)
    user32.ReleaseDC(None, screen_dc)

    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = OUT_W
    bmi.bmiHeader.biHeight = -OUT_H
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0
    g_cap_dib = gdi32.CreateDIBSection(g_cap_dc, ctypes.byref(bmi),
                                       DIB_RGB_COLORS,
                                       ctypes.byref(g_cap_bits), None, 0)
    g_cap_old_bitmap = gdi32.SelectObject(g_cap_dc, g_cap_dib)


def capture_background(x, y):
    """抓取挂件背后那块桌面的真实画面（RGB 图像）。

    抓取瞬间把分层窗口隐藏、同步 BitBlt 后立刻显示回去；
    中间不进入消息循环，正常情况下只有几毫秒，不会看到闪屏。
    """
    if not g_hwnd:
        return None
    try:
        ensure_capture_dib()
        was_visible = bool(user32.IsWindowVisible(g_hwnd))
        if was_visible:
            user32.ShowWindow(g_hwnd, SW_HIDE)
        screen_dc = user32.GetDC(None)
        ok = gdi32.BitBlt(g_cap_dc, 0, 0, OUT_W, OUT_H,
                          screen_dc, x, y, SRCCOPY)
        user32.ReleaseDC(None, screen_dc)
        if was_visible:
            user32.ShowWindow(g_hwnd, SW_SHOWNOACTIVATE)
        if not ok:
            return None
        raw = ctypes.string_at(g_cap_bits, OUT_W * OUT_H * 4)
        img = Image.frombuffer("RGBA", (OUT_W, OUT_H), raw,
                               "raw", "BGRA", 0, 1).copy()
        return img.convert("RGB")
    except Exception:
        try:
            if g_hwnd and not user32.IsWindowVisible(g_hwnd):
                user32.ShowWindow(g_hwnd, SW_SHOWNOACTIVATE)
        except Exception:
            pass
        return None


def paint(now=None):
    global g_last_second, g_last_bg
    if now is None:
        now = datetime.datetime.now()

    rect = wintypes.RECT()
    user32.GetWindowRect(g_hwnd, ctypes.byref(rect))

    if g_theme_mode == "auto":
        bg = None
        if not g_in_move and not g_menu_open:
            bg = capture_background(rect.left, rect.top)
            if bg is not None:
                g_last_bg = bg
        if bg is None:
            bg = g_last_bg
        if bg is not None:
            bgra = render_clock_adaptive(now, bg)
        else:
            bgra = render_clock(now, g_black_theme)
    else:
        bgra = render_clock(now, g_black_theme)

    ensure_dib()
    ctypes.memmove(g_bits, bgra, len(bgra))
    g_last_second = now.second

    pt_dst = wintypes.POINT(rect.left, rect.top)
    pt_src = wintypes.POINT(0, 0)
    size = wintypes.SIZE(OUT_W, OUT_H)
    blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
    screen_dc = user32.GetDC(None)
    user32.UpdateLayeredWindow(g_hwnd, screen_dc, ctypes.byref(pt_dst),
                               ctypes.byref(size), g_mem_dc,
                               ctypes.byref(pt_src), 0,
                               ctypes.byref(blend), ULW_ALPHA)
    user32.ReleaseDC(None, screen_dc)


def wnd_proc(hwnd, msg, wparam, lparam):
    global g_black_theme, g_theme_mode, g_in_move, g_menu_open
    if msg == WM_NCHITTEST:
        # 整个窗口矩形都算客户区：透明背景也一样遮挡桌面图标、可拖动
        return HTCLIENT

    if msg == WM_LBUTTONDOWN:
        # 单击左键任意位置即可拖动，走系统标准窗口拖动
        user32.ReleaseCapture()
        user32.SendMessageW(hwnd, WM_NCLBUTTONDOWN, HTCAPTION, 0)
        return 0

    if msg == WM_RBUTTONUP:
        pt = wintypes.POINT(
            ctypes.c_short(lparam & 0xFFFF).value,
            ctypes.c_short((lparam >> 16) & 0xFFFF).value)
        user32.ClientToScreen(hwnd, ctypes.byref(pt))
        menu = user32.CreatePopupMenu()
        auto_flags = MF_STRING | (MF_CHECKED if g_theme_mode == "auto" else 0)
        user32.AppendMenuW(menu, auto_flags, 1, "自适应主题")
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        toggle_label = "切换为白色表盘" if g_black_theme else "切换为黑色表盘"
        user32.AppendMenuW(menu, MF_STRING, 2, toggle_label)
        user32.AppendMenuW(menu, MF_STRING, 3, "退出时钟")
        user32.SetForegroundWindow(hwnd)
        g_menu_open = True
        try:
            cmd = user32.TrackPopupMenu(menu, TPM_RETURNCMD, pt.x, pt.y,
                                        0, hwnd, None)
        finally:
            g_menu_open = False
        user32.DestroyMenu(menu)
        if cmd == 1:
            if g_theme_mode == "auto":
                g_theme_mode = "black" if g_black_theme else "white"
            else:
                g_theme_mode = "auto"
            save_theme_state()
            paint(datetime.datetime.now())
        elif cmd == 2:
            g_black_theme = not g_black_theme
            g_theme_mode = "black" if g_black_theme else "white"
            save_theme_state()
            paint(datetime.datetime.now())
        elif cmd == 3:
            user32.PostQuitMessage(0)
        return 0

    if msg == WM_TIMER:
        now = datetime.datetime.now()
        if now.second != g_last_second:
            paint(now)
        return 0

    if msg == WM_ENTERSIZEMOVE:
        g_in_move = True
        return 0

    if msg == WM_EXITSIZEMOVE:
        g_in_move = False
        save_position()
        if g_theme_mode == "auto":
            paint(datetime.datetime.now())
        return 0

    if msg == WM_CLOSE:
        save_position()
        user32.DestroyWindow(hwnd)
        return 0

    if msg == WM_DESTROY:
        save_position()
        user32.PostQuitMessage(0)
        return 0

    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


def main():
    global g_hwnd, g_wndproc, g_black_theme, g_theme_mode

    try:
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass

    hinst = kernel32.GetModuleHandleW(None)
    class_name = "PfdDeskClockWidget"
    window_title = "PFD 时钟"

    # 已经有挂件在运行就不再开第二个
    if user32.FindWindowW(class_name, window_title):
        return

    g_theme_mode, g_black_theme = load_theme_state()
    g_wndproc = WNDPROC(wnd_proc)

    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.style = 0
    wc.lpfnWndProc = g_wndproc
    wc.hInstance = hinst
    wc.hCursor = user32.LoadCursorW(None, IDC_ARROW)
    wc.lpszClassName = class_name
    if not user32.RegisterClassExW(ctypes.byref(wc)):
        pass

    x, y = load_position()
    ex_style = WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TOPMOST
    g_hwnd = user32.CreateWindowExW(
        ex_style, class_name, window_title, WS_POPUP,
        x, y, OUT_W, OUT_H, None, None, hinst, None)
    if not g_hwnd:
        raise RuntimeError("CreateWindowExW failed")

    paint(datetime.datetime.now())
    user32.ShowWindow(g_hwnd, SW_SHOWNOACTIVATE)
    user32.SetTimer(g_hwnd, 1, 150, None)

    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "clock_error.log")
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass

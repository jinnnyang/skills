"""浙政钉 GUI 状态机：搜索/打开会话、定位附件、下载、处理另存为。
用法:
  python zzd_gui.py state
  python zzd_gui.py open-chat "数科集团工会会员群"
  python zzd_gui.py download --chat "数科集团工会会员群" --match "报名表" --dest "C:\\path\\file.xlsx"
状态: APP_MISSING / LOCKED / READY / SAVE_DIALOG / DONE
"""
from __future__ import annotations
import argparse, ctypes, json, os, sys, tempfile, threading, time
from ctypes import wintypes
from pathlib import Path
from PIL import Image
import numpy as np
from rapidocr_onnxruntime import RapidOCR

u = ctypes.windll.user32
g = ctypes.windll.gdi32
dwm = ctypes.windll.dwmapi
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))

APP_TITLE = "浙政钉"
LAUNCHER = r"C:\Program Files (x86)\DingTalkGov\DingTalkGovLauncher.exe"
TMP = Path(os.environ.get("ZZD_GUI_STATE_DIR") or (Path(tempfile.gettempdir()) / "zzd-gui"))
TMP.mkdir(parents=True, exist_ok=True)
_ocr = None
def ocr():
    global _ocr
    if _ocr is None: _ocr = RapidOCR()
    return _ocr

# ---- win32 basics ----
k32=ctypes.windll.kernel32
k32.GlobalAlloc.argtypes=[wintypes.UINT, ctypes.c_size_t]; k32.GlobalAlloc.restype=ctypes.c_void_p
k32.GlobalLock.argtypes=[ctypes.c_void_p]; k32.GlobalLock.restype=ctypes.c_void_p
k32.GlobalUnlock.argtypes=[ctypes.c_void_p]
u.OpenClipboard.argtypes=[wintypes.HWND]; u.SetClipboardData.argtypes=[wintypes.UINT, ctypes.c_void_p]; u.SetClipboardData.restype=ctypes.c_void_p

def clip_set(s: str):
    data=(s+"\0").encode("utf-16le")
    h=k32.GlobalAlloc(0x0042, len(data)); p=k32.GlobalLock(h); ctypes.memmove(p, data, len(data)); k32.GlobalUnlock(h)
    u.OpenClipboard(0); u.EmptyClipboard(); r=u.SetClipboardData(13, h); u.CloseClipboard(); return bool(r)

def key_combo(mods, vk):
    with InputGuard():
        for m in mods: u.keybd_event(m,0,0,0); time.sleep(0.01)
        u.keybd_event(vk,0,0,0); time.sleep(0.015); u.keybd_event(vk,0,2,0)
        for m in reversed(mods): u.keybd_event(m,0,2,0)

def click(x,y):
    with InputGuard():
        u.SetCursorPos(int(x),int(y)); time.sleep(0.02)
        u.mouse_event(2,0,0,0,0); time.sleep(0.015); u.mouse_event(4,0,0,0,0)

def wheel(x,y,delta):
    with InputGuard():
        u.SetCursorPos(int(x),int(y)); time.sleep(0.02)
        u.mouse_event(0x0800,0,0,delta,0)

def get_rect(h):
    rc=wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(rc)); return rc

def find_main():
    h=u.FindWindowW("StandardFrame_DingTalkGov", None)
    if h: return h
    for hh,cls,title,p in enum_top():
        if cls=="StandardFrame_DingTalkGov": return hh
    return 0

def is_cloaked(h):
    v=ctypes.c_int(); hr=dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(v), 4); return hr==0 and v.value!=0

def shell_launch():
    ctypes.windll.shell32.ShellExecuteW(None, "open", "explorer.exe", '"%s"' % LAUNCHER, None, 1)

def ensure_front(timeout=4.0):
    h=find_main()
    if not h:
        shell_launch()
        t=time.time()
        while time.time()-t<timeout:
            time.sleep(0.2); h=find_main()
            if h: break
    if not h: return 0
    if is_cloaked(h) or u.GetForegroundWindow()!=h:
        shell_launch()
        t=time.time()
        while time.time()-t<timeout:
            time.sleep(0.15)
            if not is_cloaked(h) and u.GetForegroundWindow()==h: break
    return h

def capture(h, path):
    rc=get_rect(h); ww,hh=rc.right-rc.left, rc.bottom-rc.top
    hdc=mdc=bmp=old=0
    try:
        hdc=u.GetWindowDC(h); mdc=g.CreateCompatibleDC(hdc)
        bmp=g.CreateCompatibleBitmap(hdc, ww, hh)
        old=g.SelectObject(mdc, bmp)
        u.PrintWindow(h, mdc, 2)
        class BIH(ctypes.Structure):
            _fields_=[("biSize",wintypes.DWORD),("biWidth",wintypes.LONG),("biHeight",wintypes.LONG),("biPlanes",wintypes.WORD),("biBitCount",wintypes.WORD),("biCompression",wintypes.DWORD),("biSizeImage",wintypes.DWORD),("biXPelsPerMeter",wintypes.LONG),("biYPelsPerMeter",wintypes.LONG),("biClrUsed",wintypes.DWORD),("biClrImportant",wintypes.DWORD)]
        bi=BIH(); bi.biSize=ctypes.sizeof(BIH); bi.biWidth=ww; bi.biHeight=-hh; bi.biPlanes=1; bi.biBitCount=32
        buf=ctypes.create_string_buffer(ww*hh*4)
        g.GetDIBits(mdc, bmp, 0, hh, buf, ctypes.byref(bi), 0)
        im=Image.frombuffer("RGBA",(ww,hh),buf,"raw","BGRA",0,1).convert("RGB")
        im.save(path)
        return im
    finally:
        if mdc and old: g.SelectObject(mdc, old)
        if bmp: g.DeleteObject(bmp)
        if mdc: g.DeleteDC(mdc)
        if hdc: u.ReleaseDC(h, hdc)

def ocr_lines(im, crop=None):
    ox=oy=0
    if crop:
        ox,oy=crop[0],crop[1]
        im=im.crop(crop)
    arr=np.array(im)[:, :, ::-1]  # RapidOCR expects BGR
    res,_=ocr()(arr)
    out=[]
    for box,text,conf in (res or []):
        xs=[p[0] for p in box]; ys=[p[1] for p in box]
        out.append({"text":str(text),"conf":float(conf),"x0":min(xs)+ox,"x1":max(xs)+ox,"y0":min(ys)+oy,"y1":max(ys)+oy,
                    "cx":(min(xs)+max(xs))/2+ox,"cy":(min(ys)+max(ys))/2+oy})
    return out

def classify_text(txt):
    t = txt.replace(" ", "")
    if "系统已锁定" in t or "请输入密码解锁" in t: return "LOCKED"
    if "另存为" in t or "Save As" in txt: return "SAVE_DIALOG"
    return "READY"

def has_local_signal(lines, near=None, radius=260):
    "下载完成后同一文件卡片会出现 打开 + 打开文件夹 两个按钮。"
    sel = lines if near is None else [x for x in lines if abs(x["cx"]-near[0]) <= radius and abs(x["cy"]-near[1]) <= radius]
    ts = [str(x["text"]).replace(" ", "") for x in sel]
    has_folder = any("打开文件夹" in t for t in ts)
    has_open = any(("打开" in t and "文件夹" not in t) for t in ts)
    return has_folder and has_open

def snapshot_state(tag="state"):
    h=find_main()
    if not h: return {"state":"APP_MISSING"}
    p=TMP/f"{tag}.png"; im=capture(h,p); ls=ocr_lines(im)
    txt=" ".join(x["text"] for x in ls)
    st=classify_text(txt)
    return {"state":st,"hwnd":h,"cloaked":is_cloaked(h),"fg":u.GetForegroundWindow()==h,"rect":(lambda r:(r.left,r.top,r.right-r.left,r.bottom-r.top))(get_rect(h)),"lines":ls,"png":str(p)}

def find_title(lines, name):
    # 排除顶部搜索框里的同名文本（cy≈30）；会话标题在 55..150 之间
    for x in lines:
        if name in x["text"].replace(" ","") and 55 < x["cy"] < 150: return x
    return None

def _norm(s):
    return "".join(ch for ch in str(s) if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")

def left_chat_candidates(lines, name, rc, hint=None):
    "优先从左侧会话列表里找：返回 (title_line, 周边文本) 候选。"
    left_max=NAV_TOTAL_W+MSG_LIST_W
    name_n=_norm(name)
    out=[]
    for x in lines:
        if x["cx"]>left_max or x["cy"]<MSG_FIRST_CARD_Y: continue
        t=_norm(x["text"])
        if not t: continue
        common=len(os.path.commonprefix([name_n, t]))
        if common < max(2, min(6, len(name_n))): continue
        near=[y for y in lines if y["cx"]<=left_max and abs(y["cy"]-x["cy"])<=36]
        ctx=" ".join(y["text"] for y in near)
        if hint and hint not in ctx: continue
        if not out or abs(out[-1][0]["cy"]-x["cy"])>18:
            out.append((x,ctx))
    out.sort(key=lambda z:z[0]["cy"])
    return out

# ---- 绝对布局常量（100% 缩放实测，窗口 1463x924；不随窗口缩放改比例）----
TOP_BAR_H = 60
TOP_AVATAR_LEFT = 30
TOP_AVATAR_TOP = 12
TOP_AVATAR_SIZE = 36

NAV_W = 96
NAV_DIVIDER_W = 2
NAV_TOTAL_W = NAV_W + NAV_DIVIDER_W  # 98 = 右侧内容起点
# 相对左侧导航栏内容顶部 (y = TOP_BAR_H) 到各项中心的绝对距离
NAV_ITEM_CENTERS_FROM_TOP = {"浙政钉": 38, "消息": 108, "待办": 189, "工作台": 270, "通讯录": 351}
# 底部工具图标中心到窗口下边缘 (即导航栏下边缘) 的绝对距离，自上而下
NAV_BOTTOM_ITEM_DIST = (247, 196, 146, 95, 49)

MSG_LIST_W = 353             # 消息视图次级左栏宽度（x 98..451）
MSG_TABS_H = 60              # 全部/特别关注标签栏高度（y 60..120）
MSG_FIRST_CARD_Y = TOP_BAR_H + MSG_TABS_H  # 120 = 第一张会话卡片顶部
CARD_H = 96
CARD_W = 333                 # 会话卡片宽度；左边距 9px
CARD_PAD_LEFT = 9
CONTACTS_LIST_W = 375        # 通讯录视图次级左栏宽度（x 98..473）
CHAT_X0 = NAV_TOTAL_W + MSG_LIST_W  # 451 = 消息视图右侧聊天区起点

SEND_BTN_W = 96              # 按钮实测 bbox 96x45
SEND_BTN_H = 45
SEND_BTN_RIGHT = 23          # 按钮右边缘距窗口右边缘
SEND_BTN_BOTTOM = 24         # 按钮下边缘距窗口下边缘
PAGE_WHEEL_NOTCHES = 9

def nav_item_center_y(name, rc):
    return rc.top + TOP_BAR_H + NAV_ITEM_CENTERS_FROM_TOP[name]

def left_list_rect(rc):
    "消息视图左侧会话列表内容区（局部图像坐标；不包含标签栏，也不包含左侧导航栏）。"
    hh=rc.bottom-rc.top
    return (NAV_TOTAL_W, MSG_FIRST_CARD_Y, NAV_TOTAL_W+MSG_LIST_W, hh)

class _MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_=[("x",wintypes.LONG),("y",wintypes.LONG),("mouseData",wintypes.DWORD),("flags",wintypes.DWORD),("time",wintypes.DWORD),("dwExtraInfo",ctypes.c_void_p)]

class _KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_=[("vkCode",wintypes.DWORD),("scanCode",wintypes.DWORD),("flags",wintypes.DWORD),("time",wintypes.DWORD),("dwExtraInfo",ctypes.c_void_p)]

class _InputGuardThread:
    def __init__(self):
        self.thread=None; self.tid=0; self.hook_mouse=None; self.hook_kb=None
        self.proc_mouse=None; self.proc_kb=None; self.ready=threading.Event()

    def start(self):
        self.thread=threading.Thread(target=self._run, name="zzd-input-guard", daemon=True)
        self.thread.start()
        self.ready.wait(2.0)
        return bool(self.hook_mouse and self.hook_kb)

    def _run(self):
        kernel32=ctypes.windll.kernel32; user32=ctypes.windll.user32
        kernel32.GetCurrentThreadId.restype=wintypes.DWORD
        kernel32.GetModuleHandleW.restype=ctypes.c_void_p
        user32.SetWindowsHookExW.restype=ctypes.c_void_p
        user32.SetWindowsHookExW.argtypes=[ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD]
        user32.CallNextHookEx.restype=ctypes.c_ssize_t
        user32.CallNextHookEx.argtypes=[ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        user32.UnhookWindowsHookEx.argtypes=[ctypes.c_void_p]
        self.tid=kernel32.GetCurrentThreadId()
        HOOKPROC=ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        self.proc_mouse=HOOKPROC(self._mouse_proc)
        self.proc_kb=HOOKPROC(self._kb_proc)
        class MSG(ctypes.Structure):
            _fields_=[("hwnd",wintypes.HWND),("message",wintypes.UINT),("wParam",wintypes.WPARAM),("lParam",wintypes.LPARAM),("time",wintypes.DWORD),("pt",wintypes.POINT)]
        msg=MSG()
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        hmod=kernel32.GetModuleHandleW(None)
        try:
            self.hook_mouse=user32.SetWindowsHookExW(14, ctypes.cast(self.proc_mouse, ctypes.c_void_p), hmod, 0)
            self.hook_kb=user32.SetWindowsHookExW(13, ctypes.cast(self.proc_kb, ctypes.c_void_p), hmod, 0)
        finally:
            self.ready.set()
        if not (self.hook_mouse and self.hook_kb):
            if self.hook_mouse: user32.UnhookWindowsHookEx(self.hook_mouse); self.hook_mouse=None
            if self.hook_kb: user32.UnhookWindowsHookEx(self.hook_kb); self.hook_kb=None
            return
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(msg)); user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            if self.hook_mouse: user32.UnhookWindowsHookEx(self.hook_mouse); self.hook_mouse=None
            if self.hook_kb: user32.UnhookWindowsHookEx(self.hook_kb); self.hook_kb=None

    def _mouse_proc(self, nCode, wParam, lParam):
        if nCode>=0:
            ms=ctypes.cast(lParam, ctypes.POINTER(_MSLLHOOKSTRUCT)).contents
            if not (ms.flags & 0x01):  # 物理鼠标
                return 1
        return ctypes.windll.user32.CallNextHookEx(None, nCode, wParam, lParam)

    def _kb_proc(self, nCode, wParam, lParam):
        if nCode>=0:
            kb=ctypes.cast(lParam, ctypes.POINTER(_KBDLLHOOKSTRUCT)).contents
            if not (kb.flags & 0x10):  # 物理键盘
                return 1
        return ctypes.windll.user32.CallNextHookEx(None, nCode, wParam, lParam)

    def stop(self):
        user32=ctypes.windll.user32
        if self.tid:
            user32.PostThreadMessageW(self.tid, 0x0012, 0, 0)  # WM_QUIT
        if self.thread:
            self.thread.join(timeout=1.0)

_GUARD_LOCK=threading.Lock(); _GUARD_DEPTH=0; _GUARD_IMPL=None

class InputGuard:
    "操作期间屏蔽物理鼠标输入；允许脚本的注入鼠标事件。可重入，退出最外层时释放。"
    def __enter__(self):
        global _GUARD_DEPTH, _GUARD_IMPL
        with _GUARD_LOCK:
            if _GUARD_DEPTH==0:
                g=_InputGuardThread()
                if not g.start():
                    g.stop()
                    raise RuntimeError("INPUT_GUARD_FAILED")
                _GUARD_IMPL=g
            _GUARD_DEPTH+=1
        return self

    def __exit__(self, exc_type, exc, tb):
        global _GUARD_DEPTH, _GUARD_IMPL
        with _GUARD_LOCK:
            _GUARD_DEPTH=max(0,_GUARD_DEPTH-1)
            if _GUARD_DEPTH==0:
                g=_GUARD_IMPL; _GUARD_IMPL=None
                if g is not None:
                    try: g.stop()
                    except Exception: pass
        return False

def _wheel_list(rc, notches):
    # 短临界区：每次最多 30 格滚轮，约 0.13s，然后释放输入锁。
    hh=rc.bottom-rc.top
    x=rc.left + NAV_TOTAL_W + MSG_LIST_W//2
    y=rc.top + TOP_BAR_H + (hh-TOP_BAR_H)//2
    total=abs(int(notches)); d=120 if notches>0 else -120; done=0
    while done<total:
        n=min(30,total-done)
        with InputGuard():
            u.SetCursorPos(x,y); time.sleep(0.01)
            for _ in range(n):
                u.mouse_event(0x0800,0,0,d,0); time.sleep(0.004)
        done+=n; time.sleep(0.01)
    time.sleep(0.35 if total>1 else 0.05)

def page_wheel_notches(rc):
    x0,y0,x1,y1=left_list_rect(rc)
    visible=max(1,(y1-y0)//CARD_H)
    return max(1,(visible*CARD_H+81)//82)  # 实测一格滚轮约 82px

def _title_lines(lines):
    rights=[x for x in lines if x["x0"]>300 and 100<x["cy"]<1000]
    return [x for x in lines if x["x0"]<300 and any(abs(x["cy"]-r["cy"])<=12 for r in rights)]

def _find_name_in_left(lines, name):
    tgt=_norm(name)
    if not tgt: return None
    hits=[]
    for x in _title_lines(lines):
        t=_norm(x["text"])
        if not t: continue
        if tgt in t and len(t)<=len(tgt)+4:
            hits.append((0 if t.startswith(tgt) else 1, x))
    hits.sort(key=lambda z:(z[0], z[1]["cy"]))
    return hits[0][1] if hits else None

def _list_overlap(a, b):
    A=set(_norm(x["text"]) for x in a if _norm(x["text"]))
    B=set(_norm(x["text"]) for x in b if _norm(x["text"]))
    if not A or not B: return 0.0
    return len(A & B) / len(A | B)

def scan_left_list(name, max_pages=30, reset_top=True, log=print):
    "滑动左侧列表逐页 OCR 找联系人。首页命中=最近联系；后续页命中=非最近联系。"
    h=ensure_front()
    if not h: return {"status":"APP_MISSING"}
    rc=get_rect(h)
    if reset_top:
        _wheel_list(rc, 300)
    last_lines=None
    for page in range(max_pages):
        im=capture(h, str(TMP/f"scan_{page}.png"))
        ls=ocr_lines(im, crop=left_list_rect(rc))
        hit=_find_name_in_left(ls, name)
        if hit:
            status="FOUND_TOP" if page==0 else "FOUND_LATER"
            log("scan hit", name, status, "page", page)
            return {"status":status,"page":page,"line":hit,"rect":(rc.left,rc.top,rc.right,rc.bottom)}
        if page>0 and _list_overlap(last_lines, ls) >= 0.75:
            log("scan end at page", page, "overlap", round(_list_overlap(last_lines, ls),2))
            return {"status":"NOT_FOUND","page":page,"pages_scanned":page+1}
        last_lines=ls
        _wheel_list(rc, -page_wheel_notches(rc))
        time.sleep(0.35)
    return {"status":"MAX_PAGES","pages_scanned":max_pages}

def search_contacts(name):
    "在浙政钉顶部搜索框搜索，返回结果 OCR 给 agent 选；不自动选择。"
    h=ensure_front()
    if not h: return {"status":"APP_MISSING"}
    rc=get_rect(h); ww=rc.right-rc.left; hh=rc.bottom-rc.top
    im=capture(h, str(TMP/"before_search.png"))
    ls_top=ocr_lines(im, crop=(0,0,ww,TOP_BAR_H))
    sbox=next((x for x in ls_top if "搜索" in x["text"]), None)
    if not sbox: sbox={"cx":ww//2,"cy":TOP_BAR_H//2}
    with InputGuard():
        click(int(rc.left+sbox["cx"]), int(rc.top+sbox["cy"])); time.sleep(0.12)
        key_combo([0x11],0x41); time.sleep(0.02)
        u.keybd_event(0x08,0,0,0); u.keybd_event(0x08,0,2,0); time.sleep(0.02)
        clip_set(name); key_combo([0x11],0x56)
    time.sleep(2.0)
    im2=capture(h, str(TMP/"search_results.png")); ls2=ocr_lines(im2)
    return {"status":"SEARCH_RESULTS","png":str(TMP/"search_results.png"),"lines":ls2}

def open_chat(name, log=print, hint=None):
    # 1) 优先从左侧可点击的会话列表进入；只有列表里找不到时才搜索。
    h=ensure_front()
    if not h: return False, "APP_MISSING"
    rc=get_rect(h); im=capture(h, str(TMP/"s_open_list.png")); ls=ocr_lines(im)
    txt=" ".join(x["text"] for x in ls)
    if "系统已锁定" in txt: return False,"LOCKED"
    if find_title(ls, name): log("already in chat"); return True,"OK"
    cands=left_chat_candidates(ls, name, rc, hint)
    if len(cands)>1 and not hint:
        log("ambiguous left-list candidates", [(round(c[0]["cx"]),round(c[0]["cy"])) for c in cands])
        return False,"AMBIGUOUS_CHAT"
    if cands:
        cand,ctx=cands[0]
        if u.GetForegroundWindow()!=h: ensure_front()
        click(rc.left + cand["cx"], rc.top + cand["cy"]); time.sleep(1.2)
        im2=capture(h, str(TMP/"s_open_left.png")); ls2=ocr_lines(im2)
        if find_title(ls2, name):
            log("opened chat from left list", name, "ctx=", ctx[:60]); return True,"OK"
        log("left-list click did not match header; falling back to search")
    # 2) 搜索兜底：搜索结果可能有多个/同名，必须用右侧标题再核验。
    for attempt in range(3):
        h=ensure_front()
        if not h: return False, "APP_MISSING"
        rc=get_rect(h); im=capture(h, str(TMP/f"s_open_{attempt}.png")); ls=ocr_lines(im)
        txt=" ".join(x["text"] for x in ls)
        if "系统已锁定" in txt: return False,"LOCKED"
        if find_title(ls, name): log("already in chat"); return True,"OK"
        box=None
        ww=rc.right-rc.left; hh=rc.bottom-rc.top
        for x in ls:
            if "搜索" in x["text"] and x["cy"]<TOP_BAR_H: box=x; break
        if not box:
            box={"cx":ww//2,"cy":TOP_BAR_H//2}
        ensure_front()
        rc=get_rect(h)
        click(rc.left + box["cx"], rc.top + box["cy"]); time.sleep(0.3)
        key_combo([0x11],0x41); time.sleep(0.05)
        u.keybd_event(0x08,0,0,0); u.keybd_event(0x08,0,2,0); time.sleep(0.05)
        clip_set(name); key_combo([0x11],0x56); time.sleep(2.0)
        if u.GetForegroundWindow()!=h:
            ensure_front()
        u.keybd_event(0x0D,0,0,0); time.sleep(0.05); u.keybd_event(0x0D,0,2,0)
        time.sleep(2.0)
        im=capture(h, str(TMP/"s_open2.png")); ls=ocr_lines(im)
        if find_title(ls, name): log("opened chat", name); return True,"OK"
        log("open attempt failed", attempt)
    return False,"CHAT_NOT_OPENED"

def enum_top():
    arr=[]; E=ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h,lp):
        cls=ctypes.create_unicode_buffer(128); u.GetClassNameW(h,cls,128)
        title=ctypes.create_unicode_buffer(256); u.GetWindowTextW(h,title,256)
        pid=ctypes.c_ulong(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        arr.append((h,cls.value,title.value,pid.value)); return True
    u.EnumWindows(E(cb),0); return arr

def enum_children(h):
    arr=[]; E=ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(ch,lp):
        cls=ctypes.create_unicode_buffer(128); u.GetClassNameW(ch,cls,128)
        buf=ctypes.create_unicode_buffer(1024); u.SendMessageW(ch, 0x000D, 1024, buf)
        rc=get_rect(ch)
        arr.append((ch,cls.value,buf.value,rc.left,rc.top,rc.right-rc.left,rc.bottom-rc.top,bool(u.IsWindowVisible(ch)))); return True
    u.EnumChildWindows(h,E(cb),0); return arr

def find_save_dialog(pid, timeout=5.0):
    t=time.time()
    while time.time()-t<timeout:
        for h,cls,title,p in enum_top():
            if p==pid and cls=="#32770" and ("另存为" in title or "Save As" in title):
                return h
        time.sleep(0.1)
    return 0

def dismiss_error_dialogs(pid):
    for h,cls,title,p in enum_top():
        if p==pid and cls=="#32770" and ("另存为" in title) and get_rect(h).right-get_rect(h).left < 1200:
            # small warning dialog; send OK/确定
            for ch,c,val,*rest in enum_children(h):
                if c=='Button' and ('确定' in val or 'OK' in val):
                    u.PostMessageW(ch,0x00F5,0,0); time.sleep(0.2); return True
    return False

def save_dialog_fill(dlg, dest):
    dest=os.path.abspath(dest)
    edits=[]; btn=None; deadline=time.time()+6
    while time.time()<deadline:
        kids=enum_children(dlg)
        edits=[row for row in kids if row[1]=='Edit' and row[7] and row[5]>300]
        btn=next((ch for ch,c,val,*rest in kids if c=='Button' and ('保存' in val or 'Save' in val)), None)
        if edits and btn: break
        time.sleep(0.15)
    if not edits: return False,"NO_FILENAME_EDIT"
    ed=edits[0][0]
    u.SendMessageW(ed, 0x000C, 0, ctypes.c_wchar_p(dest)); time.sleep(0.2)
    if btn is None: return False,"NO_SAVE_BUTTON"
    u.PostMessageW(btn, 0x00F5, 0, 0)
    # wait dialog close
    t=time.time()
    while time.time()-t<5 and u.IsWindow(dlg): time.sleep(0.1)
    if u.IsWindow(dlg):
        # maybe error dialog; try dismiss
        return False,"DIALOG_STILL_OPEN"
    if not os.path.exists(dest): return False,"FILE_NOT_FOUND"
    return True,"OK"

def download_attachment(chat, match, dest, log=print, max_scrolls=10, hint=None):
    dest=os.path.abspath(dest)
    if os.path.exists(dest) and os.path.getsize(dest)>0:
        return {"ok":True,"stage":"DONE","path":dest,"size":os.path.getsize(dest),"already":True}
    ok,st=open_chat(chat, log, hint=hint)
    if not ok: return {"ok":False,"stage":"open_chat","detail":st}
    h=find_main(); rc=get_rect(h); pid=ctypes.c_ulong(); u.GetWindowThreadProcessId(h,ctypes.byref(pid)); pid=pid.value
    last_lines=[]
    for i in range(max_scrolls):
        ensure_front()
        im=capture(h, str(TMP/f"dl_{i}.png")); ls=ocr_lines(im); last_lines=ls
        txt=" ".join(x["text"] for x in ls)
        if "系统已锁定" in txt: return {"ok":False,"stage":"LOCKED"}
        dls=[x for x in ls if "下载" in x["text"] and x["cy"]>100]
        target=None
        for d in dls:
            up=[x["text"] for x in ls if x["x1"]>d["x0"]-160 and x["x0"]<d["x1"]+160 and d["y0"]-350<x["cy"]<d["y0"]-10]
            joined=" ".join(up)
            if match.lower() in joined.lower(): target=d; log("matched download",match,"at",d["cx"],d["cy"]); break
        if target:
            anchor=(target["cx"],target["cy"])
            ensure_front()
            rc=get_rect(h)
            click(rc.left+target["cx"], rc.top+target["cy"])
            dlg=find_save_dialog(pid, 5)
            if not dlg: return {"ok":False,"stage":"no_save_dialog"}
            log("dialog", dlg)
            s_ok,s_st=save_dialog_fill(dlg, dest)
            if not s_ok:
                return {"ok":False,"stage":"save_dialog","detail":s_st,"dialog":dlg}
            size=os.path.getsize(dest)
            local_sig=False
            deadline=time.time()+4
            while time.time()<deadline:
                time.sleep(0.4)
                im2=capture(h, str(TMP/"after_download.png")); ls2=ocr_lines(im2)
                if has_local_signal(ls2, near=anchor):
                    local_sig=True; break
            return {"ok":True,"stage":"DONE","path":dest,"size":size,"local_signal":local_sig}
        # scroll up (older) inside chat area
        ww=rc.right-rc.left; hh=rc.bottom-rc.top
        cx=rc.left+CHAT_X0+(ww-CHAT_X0)//2; cy=rc.top+TOP_BAR_H+(hh-TOP_BAR_H)//2
        wheel(cx, cy, 120); time.sleep(0.6)
    return {"ok":False,"stage":"not_found","local_signal":has_local_signal(last_lines)}

def _click_line(line, rc, wait=1.0):
    ensure_front()
    click(int(rc.left+line["cx"]), int(rc.top+line["cy"]))
    time.sleep(wait)

def _locate_contact_impl(name, max_pages=30, log=print):
    """单入口：先扫描左侧列表；首页命中直接进入会话，后页命中打开资料页待核对，找不到则搜索并返回结果。"""
    r=scan_left_list(name, max_pages=max_pages, reset_top=True, log=log)
    if r.get("status")=="FOUND_TOP":
        h=ensure_front(); rc=get_rect(h)
        _click_line(r["line"], rc, wait=1.0)
        return {"status":"CHAT_OPEN","hit":"FOUND_TOP","page":r.get("page",0),"line":r["line"]}
    if r.get("status")=="FOUND_LATER":
        h=ensure_front(); rc=get_rect(h)
        _click_line(r["line"], rc, wait=1.0)
        im=capture(h, str(TMP/"profile_before.png")); ls=ocr_lines(im)
        title=find_title(ls, name)
        if not title:
            cand=[x for x in ls if 70<x["cy"]<145 and x["x0"]>450]
            title=min(cand, key=lambda x:x["x0"]) if cand else None
        if not title:
            return {"status":"PROFILE_OPEN_FAILED","hit":"FOUND_LATER","page":r.get("page",0)}
        # 头像在标题左侧约 45px，垂直略低于标题中心
        ax=int(rc.left+title["x0"]-45); ay=int(rc.top+title["cy"]+10)
        ensure_front(); click(ax, ay); time.sleep(1.0)
        im2=capture(h, str(TMP/"profile_page.png")); ls2=ocr_lines(im2)
        return {"status":"PROFILE_VERIFY","hit":"FOUND_LATER","page":r.get("page",0),"profile_png":str(TMP/"profile_page.png"),"lines":ls2}
    if r.get("status")=="NOT_FOUND":
        sr=search_contacts(name)
        sr["hit"]="NOT_IN_LIST"
        return sr
    return {"status":r.get("status","UNKNOWN"),"page":r.get("page")}

def _send_in_current_chat_impl(text, log=print):
    """在当前会话发送文本：右侧区域 OCR 定位输入框/发送按钮 -> 粘贴 -> 点发送 -> 只再做一次裁剪验证。"""
    if not text or not text.strip():
        return {"ok":False,"stage":"EMPTY_TEXT"}
    h=ensure_front(); rc=get_rect(h); ww=rc.right-rc.left; hh=rc.bottom-rc.top
    rcrop=(CHAT_X0,0,ww,hh)
    im=capture(h, str(TMP/"send_before.png")); ls=ocr_lines(im, crop=rcrop)
    ph=next((x for x in ls if ("Enter" in x["text"] and "发送" in x["text"]) or "Ctrl+Enter" in x["text"]), None)
    if ph:
        ix=int(rc.left+ph["cx"]-250); iy=int(rc.top+ph["cy"]-90)
    else:
        ix=int(rc.left+ww*0.55); iy=int(rc.top+hh*0.82)
    sb=next((x for x in ls if x["text"].replace(" ","")=="发送" and x["cy"]>hh*0.70), None)
    send_cx = sb["cx"] if sb else ww - SEND_BTN_RIGHT - SEND_BTN_W//2
    send_cy = sb["cy"] if sb else hh - SEND_BTN_BOTTOM - SEND_BTN_H//2
    sx=int(rc.left+send_cx); sy=int(rc.top+send_cy)
    with InputGuard():
        click(ix, iy); time.sleep(0.12)
        clip_set(text); key_combo([0x11],0x56); time.sleep(0.15)
        click(sx, sy)
    time.sleep(1.0)
    im2=capture(h, str(TMP/"after_send.png")); ls2=ocr_lines(im2, crop=rcrop)
    nt=_norm(text); probe=nt[:max(4,min(8,len(nt)))]
    seen_bubble=any(probe in _norm(x["text"]) and x["cx"]>ww*0.5 for x in ls2)
    input_has=any(probe in _norm(x["text"]) and x["cy"]>hh*0.60 and x["cx"]<ww*0.5 for x in ls2)
    ok=bool(seen_bubble and not input_has)
    return {"ok":ok,"stage":"SENT" if ok else "UNCONFIRMED","seen_bubble":seen_bubble,"input_has_text":input_has,"png":str(TMP/"after_send.png")}

def _send_message_impl(name, text, log=print):
    """一步发送：首页命中直接发送；后页命中返回 PROFILE_VERIFY；列表没有则返回 SEARCH_RESULTS。"""
    lr=locate_contact(name, log=log)
    if lr.get("status")!="CHAT_OPEN":
        return lr
    res=send_in_current_chat(text, log=log)
    res["contact"]=name; res["hit"]=lr.get("hit")
    return res



def locate_contact(name, max_pages=30, log=print):
    return _locate_contact_impl(name, max_pages=max_pages, log=log)

def send_in_current_chat(text, log=print):
    return _send_in_current_chat_impl(text, log=log)

def send_message(name, text, log=print):
    return _send_message_impl(name, text, log=log)

def cleanup_state_dir(keep_recent=60):
    "回收截图目录：只保留最近 keep_recent 张截图，防止无限增长。"
    try:
        files=sorted(TMP.glob("*.png"), key=lambda p:p.stat().st_mtime, reverse=True)
        for f in files[keep_recent:]:
            try: f.unlink()
            except OSError: pass
    except OSError:
        pass


def main():
    cleanup_state_dir()
    ap=argparse.ArgumentParser()
    sub=ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("state")
    pc=sub.add_parser("open-chat"); pc.add_argument("name"); pc.add_argument("--hint",default=None)
    pd=sub.add_parser("download"); pd.add_argument("--chat",required=True); pd.add_argument("--match",required=True); pd.add_argument("--dest",required=True); pd.add_argument("--hint",default=None)
    pl=sub.add_parser("locate-contact"); pl.add_argument("name")
    ps=sub.add_parser("send-message"); ps.add_argument("name"); ps.add_argument("--text",required=True)
    a=ap.parse_args()
    if a.cmd=="state":
        d=snapshot_state(); d.pop("lines",None); print(json.dumps(d,ensure_ascii=False))
    elif a.cmd=="open-chat":
        print(open_chat(a.name, hint=a.hint)); 
    elif a.cmd=="download":
        print(json.dumps(download_attachment(a.chat,a.match,a.dest,hint=a.hint),ensure_ascii=False))
    elif a.cmd=="locate-contact":
        print(json.dumps(locate_contact(a.name),ensure_ascii=False))
    elif a.cmd=="send-message":
        print(json.dumps(send_message(a.name,a.text),ensure_ascii=False))
if __name__=="__main__": main()

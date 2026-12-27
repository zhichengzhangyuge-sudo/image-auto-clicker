# -*- coding: utf-8 -*-
"""
图形自动点击器（Windows 10 / Edge）
依赖：pip install pyautogui opencv-python pillow
"""
import os
import sys
import time
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import pyautogui
import cv2
import numpy as np
from PIL import Image

APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
TEMPLATE_DIR = (Path(getattr(sys, "_MEIPASS", APP_DIR)) / "templates")

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.12


class AutoClickerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图形自动点击器")
        self.root.geometry("720x620")
        self.root.minsize(650, 560)

        self.templates = []
        self.start_x = tk.StringVar(value="")
        self.start_y = tk.StringVar(value="")
        self.cycles = tk.StringVar(value="10")
        self.page_wait = tk.StringVar(value="2.0")
        self.click_wait = tk.StringVar(value="0.5")
        self.find_timeout = tk.StringVar(value="30")
        self.disappear_timeout = tk.StringVar(value="8")
        self.threshold = tk.StringVar(value="0.88")
        self.status = tk.StringVar(value="就绪。请先设置起始点击位置。")
        self.running = False
        self.stop_event = threading.Event()
        self.worker = None

        self._build_ui()
        self._load_default_templates()

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="图形自动点击器", font=("Microsoft YaHei UI", 16, "bold")).pack(anchor="w")
        ttk.Label(main, text="先点击指定位置进入界面 B，再按列表顺序识别并点击图形，完成后返回上一页并循环。",
                  wraplength=680).pack(anchor="w", pady=(4, 12))

        start_box = ttk.LabelFrame(main, text="1. 起始点击位置", padding=10)
        start_box.pack(fill="x", pady=4)
        row = ttk.Frame(start_box)
        row.pack(fill="x")
        ttk.Label(row, text="X：").pack(side="left")
        ttk.Entry(row, textvariable=self.start_x, width=8).pack(side="left", padx=(0, 12))
        ttk.Label(row, text="Y：").pack(side="left")
        ttk.Entry(row, textvariable=self.start_y, width=8).pack(side="left", padx=(0, 12))
        ttk.Button(row, text="设置位置（倒计时5秒）", command=self.capture_start_point).pack(side="left")
        ttk.Label(start_box, text="点击按钮后，将鼠标移到网页上要点击的区域，5秒后自动记录当前位置。",
                  foreground="#555").pack(anchor="w", pady=(6, 0))

        template_box = ttk.LabelFrame(main, text="2. 图形模板及点击顺序（数量不限）", padding=10)
        template_box.pack(fill="both", expand=True, pady=4)
        self.listbox = tk.Listbox(template_box, height=8, activestyle="dotbox")
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(template_box, orient="vertical", command=self.listbox.yview)
        scrollbar.pack(side="left", fill="y")
        self.listbox.configure(yscrollcommand=scrollbar.set)

        controls = ttk.Frame(template_box)
        controls.pack(side="left", fill="y", padx=(10, 0))
        ttk.Button(controls, text="添加图片", command=self.add_templates).pack(fill="x", pady=2)
        ttk.Button(controls, text="删除选中", command=self.remove_template).pack(fill="x", pady=2)
        ttk.Button(controls, text="上移", command=lambda: self.move_template(-1)).pack(fill="x", pady=2)
        ttk.Button(controls, text="下移", command=lambda: self.move_template(1)).pack(fill="x", pady=2)

        settings = ttk.LabelFrame(main, text="3. 执行参数", padding=10)
        settings.pack(fill="x", pady=4)
        grid = ttk.Frame(settings)
        grid.pack(fill="x")
        self._entry(grid, "循环次数（0=无限）", self.cycles, 0, 0)
        self._entry(grid, "进入界面后等待秒数", self.page_wait, 0, 2)
        self._entry(grid, "每次点击后等待秒数", self.click_wait, 1, 0)
        self._entry(grid, "寻找图形超时秒数", self.find_timeout, 1, 2)
        self._entry(grid, "等待图形消失秒数", self.disappear_timeout, 2, 0)
        self._entry(grid, "图像相似度阈值（0-1）", self.threshold, 2, 2)

        actions = ttk.Frame(main)
        actions.pack(fill="x", pady=(10, 6))
        self.start_btn = ttk.Button(actions, text="开始", command=self.start)
        self.start_btn.pack(side="left", padx=(0, 8))
        self.stop_btn = ttk.Button(actions, text="停止", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left")
        ttk.Label(actions, text="紧急停止：将鼠标快速移到屏幕左上角，或点击停止按钮。",
                  foreground="#8a3b3b").pack(side="left", padx=12)

        status_box = ttk.LabelFrame(main, text="运行状态", padding=8)
        status_box.pack(fill="x")
        ttk.Label(status_box, textvariable=self.status, wraplength=680).pack(anchor="w")

    def _entry(self, parent, label, var, row, col):
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=col, sticky="w", padx=(0, 22), pady=4)
        ttk.Label(frame, text=label).pack(anchor="w")
        ttk.Entry(frame, textvariable=var, width=12).pack(anchor="w")

    def _load_default_templates(self):
        if TEMPLATE_DIR.exists():
            files = sorted([p for p in TEMPLATE_DIR.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp")])
            for p in files:
                self.templates.append({"name": p.stem, "path": str(p)})
        self.refresh_list()

    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        for i, item in enumerate(self.templates, 1):
            self.listbox.insert(tk.END, f"{i}. {item['name']}")

    def capture_start_point(self):
        self.status.set("请将鼠标移动到网页上需要点击的位置……5秒后记录。")
        self.root.update_idletasks()
        def capture():
            for remaining in range(5, 0, -1):
                self.root.after(0, lambda n=remaining: self.status.set(f"请将鼠标放到起始点击位置：{n} 秒"))
                time.sleep(1)
            x, y = pyautogui.position()
            self.root.after(0, lambda: (self.start_x.set(str(x)), self.start_y.set(str(y)),
                                        self.status.set(f"已记录起始位置：X={x}, Y={y}")))
        threading.Thread(target=capture, daemon=True).start()

    def add_templates(self):
        paths = filedialog.askopenfilenames(
            title="选择图形截图模板",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.webp *.bmp"), ("所有文件", "*.*")]
        )
        for path in paths:
            p = Path(path)
            self.templates.append({"name": p.stem, "path": str(p)})
        self.refresh_list()

    def remove_template(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        del self.templates[sel[0]]
        self.refresh_list()

    def move_template(self, delta):
        sel = self.listbox.curselection()
        if not sel:
            return
        i = sel[0]
        j = i + delta
        if 0 <= j < len(self.templates):
            self.templates[i], self.templates[j] = self.templates[j], self.templates[i]
            self.refresh_list()
            self.listbox.selection_set(j)

    def _number(self, var, label, minimum=None, maximum=None):
        try:
            value = float(var.get())
        except Exception:
            raise ValueError(f"{label}格式不正确。")
        if minimum is not None and value < minimum:
            raise ValueError(f"{label}不能小于{minimum}。")
        if maximum is not None and value > maximum:
            raise ValueError(f"{label}不能大于{maximum}。")
        return value

    def start(self):
        if self.running:
            return
        if not self.templates:
            messagebox.showwarning("缺少图形模板", "请至少添加一张图形模板。")
            return
        try:
            x, y = int(self.start_x.get()), int(self.start_y.get())
            cycles = int(self.cycles.get())
            if cycles < 0:
                raise ValueError()
            self._number(self.page_wait, "进入界面等待时间", 0)
            self._number(self.click_wait, "点击间隔", 0)
            self._number(self.find_timeout, "寻找图形超时", 1)
            self._number(self.disappear_timeout, "等待图形消失时间", 1)
            self._number(self.threshold, "相似度阈值", 0.5, 1)
        except Exception as e:
            messagebox.showerror("参数错误", str(e) or "请检查起始位置和循环次数。")
            return

        # Validate image files before starting.
        for item in self.templates:
            if not Path(item["path"]).exists() or cv2.imread(item["path"]) is None:
                messagebox.showerror("模板读取失败", f"无法读取图片：{item['name']}")
                return

        self.stop_event.clear()
        self.running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.worker = threading.Thread(target=self._run_loop, daemon=True)
        self.worker.start()

    def stop(self):
        self.stop_event.set()
        self.status.set("正在停止……")
        self.stop_btn.configure(state="disabled")

    def _set_status(self, message):
        self.root.after(0, lambda: self.status.set(message))

    def _find_template(self, path, threshold):
        screen = pyautogui.screenshot()
        screen_rgb = np.array(screen)
        screen_gray = cv2.cvtColor(screen_rgb, cv2.COLOR_RGB2GRAY)
        template = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
        if template is None:
            return None, 0.0
        th, tw = template.shape[:2]
        sh, sw = screen_gray.shape[:2]
        if th > sh or tw > sw:
            return None, 0.0
        result = cv2.matchTemplate(screen_gray, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        if max_val >= threshold:
            return (max_loc[0] + tw // 2, max_loc[1] + th // 2), float(max_val)
        return None, float(max_val)

    def _wait_for_match(self, item, timeout, threshold):
        deadline = time.time() + timeout
        while time.time() < deadline and not self.stop_event.is_set():
            point, score = self._find_template(item["path"], threshold)
            if point:
                return point, score
            time.sleep(0.35)
        return None, 0.0

    def _wait_until_gone(self, item, timeout, threshold):
        deadline = time.time() + timeout
        while time.time() < deadline and not self.stop_event.is_set():
            point, score = self._find_template(item["path"], threshold)
            if point is None:
                return True
            time.sleep(0.3)
        return False

    def _run_loop(self):
        try:
            x, y = int(self.start_x.get()), int(self.start_y.get())
            cycles = int(self.cycles.get())
            page_wait = float(self.page_wait.get())
            click_wait = float(self.click_wait.get())
            find_timeout = float(self.find_timeout.get())
            disappear_timeout = float(self.disappear_timeout.get())
            threshold = float(self.threshold.get())

            cycle = 0
            while not self.stop_event.is_set() and (cycles == 0 or cycle < cycles):
                cycle += 1
                self._set_status(f"第 {cycle} 轮：点击起始区域，进入界面 B。")
                pyautogui.click(x, y)
                time.sleep(page_wait)

                for idx, item in enumerate(self.templates, 1):
                    if self.stop_event.is_set():
                        break
                    self._set_status(f"第 {cycle} 轮：正在寻找第 {idx}/{len(self.templates)} 个图形：{item['name']}")
                    point, score = self._wait_for_match(item, find_timeout, threshold)
                    if self.stop_event.is_set():
                        break
                    if point is None:
                        raise RuntimeError(f"超时：找不到图形“{item['name']}”。已暂停，未继续点击。")
                    self._set_status(f"找到“{item['name']}”（相似度 {score:.2f}），正在点击。")
                    pyautogui.click(point[0], point[1])
                    time.sleep(click_wait)

                    self._set_status(f"已点击“{item['name']}”，等待该图形消失。")
                    if not self._wait_until_gone(item, disappear_timeout, threshold):
                        if self.stop_event.is_set():
                            break
                        raise RuntimeError(f"点击“{item['name']}”后，图形没有在规定时间内消失。已暂停。")

                if self.stop_event.is_set():
                    break
                self._set_status(f"第 {cycle} 轮完成：返回浏览器上一页。")
                pyautogui.hotkey("alt", "left")
                time.sleep(page_wait)

            if self.stop_event.is_set():
                self._set_status("已停止。")
            else:
                self._set_status(f"执行完成，共完成 {cycle} 轮。")
        except Exception as exc:
            self._set_status(f"已暂停：{exc}")
            self.root.after(0, lambda err=str(exc): messagebox.showwarning("自动操作暂停", err))
        finally:
            self.running = False
            self.root.after(0, lambda: self.start_btn.configure(state="normal"))
            self.root.after(0, lambda: self.stop_btn.configure(state="disabled"))


def main():
    root = tk.Tk()
    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass
    AutoClickerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

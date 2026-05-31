# -*- coding:utf-8 -*-
"""设备操作封装——adb tap、截图、输入、日志"""

import os
import time
import subprocess
from datetime import datetime

import uiautomator2 as u2

from config import DEVICE_ID, SCREENSHOT_DIR


class Device:
    """封装设备操作，统一处理 adb tap / 截图 / 日志"""

    def __init__(self, serial=DEVICE_ID):
        self.serial = serial
        self.d = u2.connect(serial)

        # 创建截图目录
        self._shot_dir = os.path.join(
            os.path.dirname(__file__), SCREENSHOT_DIR
        )
        os.makedirs(self._shot_dir, exist_ok=True)

        self._shot_counter = 0
        print(f"[设备] {serial} 已连接")

    # ---- 日志 ----

    def log(self, msg):
        print(f"[{datetime.now():%H:%M:%S}] {msg}")

    def step(self, index, total, desc):
        """步骤日志： [1/9] 创建钱包"""
        print(f"\n  [{index}/{total}] {desc}")

    # ---- 点击 ----

    def _click_adb(self, x, y, desc=""):
        """adb tap 原语"""
        tag = f" ({desc})" if desc else ""
        self.log(f"点击 ({x},{y}){tag}")
        subprocess.run(
            ["adb", "-s", self.serial, "shell", "input", "tap",
             str(x), str(y)],
            capture_output=True,
        )
        time.sleep(0.8)

    def click(self, locator, desc=""):
        """
        通用点击——接受定位器 dict 或 (x,y) 坐标。
        定位器格式: {"by": "descContains", "value": "导入钱包", "fallback": (x,y)}
        纯坐标格式: {"by": "coord", "value": (x,y), "fallback": (x,y)}
        也兼容旧格式: (x, y) tuple
        """
        if isinstance(locator, tuple):
            return self._click_adb(*locator, desc)

        # 支持直接传 UiObject（find_text 返回值）
        if not isinstance(locator, dict):
            try:
                b = locator.info.get("bounds") or locator.info.get("visibleBounds")
                if b:
                    cx = (b["left"] + b["right"]) // 2
                    cy = (b["top"] + b["bottom"]) // 2
                    self.log(f"UiObject -> ({cx},{cy}) ({desc})")
                    return self._click_adb(cx, cy, desc)
            except Exception:
                pass

        by = locator.get("by", "coord")
        fb = locator.get("fallback")
        tag = f" ({desc})" if desc else ""

        if by == "descContains":
            value = locator["value"]
            try:
                elem = self.d(descriptionContains=value)
                if elem.exists(timeout=2):
                    cx, cy = elem.center()[0], elem.center()[1]
                    self.log(f"定位器 descContains={value} -> ({cx},{cy}){tag}")
                    return self._click_adb(cx, cy, desc)
                self.log(f"定位器 descContains={value} 未找到，用 fallback{tag}")
            except Exception as e:
                self.log(f"定位器异常 ({e})，用 fallback{tag}")

        # fallback
        if fb:
            return self._click_adb(*fb, desc)
        self.log(f"警告: 无可用的点击位置{tag}")

    def click_u2(self, x, y, desc=""):
        """uiautomator2 click（普通场景可用）"""
        tag = f" ({desc})" if desc else ""
        self.log(f"点击U2 ({x},{y}){tag}")
        self.d.click(x, y)
        time.sleep(0.8)

    def click_u2_by_desc(self, keyword, desc=""):
        """通过 content-desc 找到元素并使用 u2 原生 click"""
        tag = f" ({desc})" if desc else ""
        try:
            elem = self.d(descriptionContains=keyword)
            if elem.exists(timeout=3):
                elem.click()
                self.log(f"U2原生点击 descContains={keyword}{tag}")
                time.sleep(1)
                return True
            self.log(f"未找到 descContains={keyword}{tag}")
        except Exception as e:
            self.log(f"U2点击异常 ({e}){tag}")
        return False

    # ---- 输入 ----

    def setup_ime(self):
        """启用 uiautomator2 输入法"""
        try:
            self.d.set_input_ime()
            time.sleep(1)
        except Exception:
            pass

    def input_text(self, locator, text, desc=""):
        tag = f" ({desc})" if desc else ""
        self.log(f"输入 '{text}'{tag}")
        # 解析点击位置
        if isinstance(locator, tuple):
            x, y = locator
        else:
            # 优先 locator，再 fallback
            by = locator.get("by", "coord")
            fb = locator.get("fallback")
            if by == "coord":
                x, y = locator["value"]
            elif fb:
                x, y = fb
            else:
                self.log(f"input_text: 无可用坐标{tag}")
                return
        self.d.click(x, y)
        time.sleep(0.5)
        try:
            self.d.clear_text()
        except Exception:
            pass
        time.sleep(0.3)
        self.d.send_keys(text)
        time.sleep(0.5)

    def input_text_adb(self, locator, text):
        """用 adb shell input text 输入（解决 NAF EditText 问题）"""
        # 解析坐标
        if isinstance(locator, tuple):
            x, y = locator
            fb = locator
        else:
            fb = locator.get("fallback")
            if locator.get("by") == "coord":
                x, y = locator["value"]
            elif fb:
                x, y = fb
            else:
                return
        # adb tap 聚焦
        subprocess.run(
            ["adb", "-s", self.serial, "shell", "input", "tap", str(x), str(y)],
            capture_output=True,
        )
        time.sleep(0.8)
        # adb input text
        safe = text.replace(" ", "%s").replace("'", "")
        subprocess.run(
            ["adb", "-s", self.serial, "shell", "input", "text", safe],
            capture_output=True,
        )
        self.log(f"ADB输入 -> {text}")
        time.sleep(0.5)

    def click_exists(self, keyword, timeout=8):
        """等待 content-desc 包含 keyword 的按钮变为 enabled 并用 ADB tap 点击"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            elem = self.d(descriptionContains=keyword)
            if elem.exists():
                info = elem.info
                if info.get("enabled") and info.get("clickable"):
                    # 用 ADB tap 而非 U2 click（避免 accessibility 事件被拦截）
                    b = info.get("visibleBounds") or info.get("bounds")
                    cx = (b["left"] + b["right"]) // 2
                    cy = (b["top"] + b["bottom"]) // 2
                    subprocess.run(
                        ["adb", "-s", self.serial, "shell", "input", "tap",
                         str(cx), str(cy)],
                        capture_output=True,
                    )
                    self.log(f"点击 '{keyword}' (ADB {cx},{cy})")
                    time.sleep(0.5)
                    return True
            time.sleep(0.3)
        self.log(f"[WARN] 按钮 '{keyword}' 未在 {timeout}s 内可用")
        return False

    # ---- 截图 ----

    def screenshot(self, name=""):
        """截图保存到 screenshots/ 目录"""
        self._shot_counter += 1
        ts = datetime.now().strftime("%H%M%S")
        label = f"{self._shot_counter:02d}_{name}" if name else f"{self._shot_counter:02d}"
        filename = f"{ts}_{label}.png"
        filepath = os.path.join(self._shot_dir, filename)
        self.d.screenshot(filepath)
        self.log(f"截图 -> {filename}")
        return filepath

    # ---- 应用生命周期 ----

    def clear_and_launch(self):
        """清除数据并重启 App"""
        self.log("重置应用...")
        subprocess.run(
            ["adb", "-s", self.serial, "shell", "pm", "clear",
             "com.yz8379.wallet"],
            capture_output=True,
        )
        time.sleep(1)
        subprocess.run(
            ["adb", "-s", self.serial, "shell", "monkey", "-p",
             "com.yz8379.wallet", "-c",
             "android.intent.category.LAUNCHER", "1"],
            capture_output=True,
        )
        time.sleep(5)
        self.log("应用已启动")

    # ---- 页面等待 & XML ----

    def dump_xml(self):
        return self.d.dump_hierarchy()

    def dump_xml_debug(self, label=""):
        """dump XML 到文件用于调试"""
        xml = self.dump_xml()
        path = os.path.join(self._shot_dir, f"xml_{label}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(xml)
        self.log(f"XML dump -> xml_{label}.txt")
        return xml

    def wait_for_text(self, keyword, timeout=5):
        """等待包含 keyword 的 content-desc 出现，超时返回 False"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            xml = self.dump_xml()
            if keyword.encode("utf-8") in xml.encode("utf-8"):
                return True
            time.sleep(0.3)
        return False

    def wait_for_any_text(self, keywords, timeout=5):
        """等待多个 keyword 中的任意一个出现，返回匹配的 keyword 或 None"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            xml = self.dump_xml()
            raw = xml.encode("utf-8")
            for kw in keywords:
                if kw.encode("utf-8") in raw:
                    return kw
            time.sleep(0.3)
        return None

    def find_text(self, keyword):
        """查找 content-desc 包含 keyword 的元素，返回 uiautomator2 元素或 None"""
        try:
            elem = self.d(descriptionContains=keyword)
            if elem.exists(timeout=1):
                return elem
        except Exception:
            pass
        return None

    def wait_clickable(self, keyword, timeout=5):
        """等待 content-desc 包含 keyword 的元素变为 clickable/enabled"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            elem = self.find_text(keyword)
            if elem is not None:
                try:
                    info = elem.info
                    if info.get("enabled") and info.get("clickable"):
                        self.log(f"元素 '{keyword}' 已可用")
                        return True
                except Exception:
                    pass
            time.sleep(0.3)
        self.log(f"[WARN] 等待 '{keyword}' 可点击超时")
        return False

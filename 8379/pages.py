# -*- coding:utf-8 -*-
"""页面对象——每个页面交互封装为一个方法，带页面等待验证"""

import re
import time
import subprocess

import config as cfg
from device import Device


class Pages:
    """所有页面操作，通过 Device 驱动"""

    def __init__(self, device: Device):
        self.d = device

    # ---- 内部辅助 ----

    def _wait(self, keyword, timeout=5, label=""):
        """等待页面关键字出现，超时则 dump XML 调试"""
        if self.d.wait_for_text(keyword, timeout):
            return True
        self.d.log(f"!!! 等待 '{keyword}' 超时 ({label})")
        self.d.dump_xml_debug(label)
        self.d.screenshot(f"TIMEOUT_{label}")
        return False

    def _click_and_wait(self, locator, after_kw, desc="", timeout=5):
        """点击后等待指定关键字出现"""
        self.d.click(locator, desc)
        self._wait(after_kw, timeout, f"{desc}_->_{after_kw}")

    # ==================== 欢迎页 ====================

    def welcome_create(self):
        self._wait("创建钱包", 5, "welcome_page")
        self.d.screenshot("welcome")
        self.d.click(cfg.WELCOME["create_wallet"], "创建钱包")
        self._wait("确认", 3, "terms_dialog")
        self.d.click(cfg.WELCOME["confirm_dialog"], "同意条款")
        # 等待条款页消失 / 下一页出现
        self._wait("BNB", 5, "after_terms")

    def welcome_import(self):
        self._wait("导入钱包", 5, "welcome_page")
        self.d.screenshot("welcome")
        self.d.click(cfg.WELCOME["import_wallet"], "导入钱包")
        self._wait("确认", 3, "terms_dialog")
        self.d.click(cfg.WELCOME["confirm_dialog"], "同意条款")
        self._wait("BNB", 5, "after_terms")

    # ==================== 链选择 ====================

    def select_bnb(self):
        self._wait("BNB", 5, "chain_select")
        self.d.click(cfg.CHAIN_SELECT["bnb"], "BNB Chain")
        time.sleep(2)
        self.d.screenshot("after_chain_select")

    # ==================== 安全提示 ====================

    def security_acknowledge(self):
        self._wait("我知道了", 5, "security_tip")
        self.d.click(cfg.SECURITY["i_know"], "我知道了")
        self._wait("备份", 5, "after_security")

    # ==================== 备份提醒 ====================

    def backup_proceed(self):
        """勾选 3 个声明 + 点下一步"""
        self._wait("备份", 5, "backup_page")
        for loc in cfg.BACKUP["checkboxes"]:
            x, y = loc["fallback"]
            subprocess.run(
                ["adb", "-s", self.d.serial, "shell", "input", "tap",
                 str(x), str(y)],
                capture_output=True,
            )
            self.d.log("勾选声明")
            time.sleep(0.3)
        self.d.screenshot("backup_checked")
        self.d.click(cfg.BACKUP["next"], "下一步")
        self._wait("助记词", 5, "after_backup_next")

    # ==================== 助记词显示 ====================

    def reveal_and_read(self):
        """点「点击查看助记词」，读取 12 个单词（含重试）"""
        self._wait("点击查看助记词", 5, "mnemonic_page")
        self.d.log("点击查看助记词...")
        self.d.click(cfg.MNEMONIC_PAGE["reveal"], "点击查看助记词")
        time.sleep(2)

        words = [None] * 13

        # 最多重试 3 次，因为渲染可能有延迟
        for attempt in range(3):
            xml = self.dump_xml()
            raw = xml.encode("utf-8")

            for m in re.finditer(rb'content-desc="(\d+)\.&#10;([a-z]+)"', raw):
                idx = int(m.group(1))
                word = m.group(2).decode()
                if 1 <= idx <= 12:
                    words[idx] = word

            found = [w for w in words[1:] if w]
            if len(found) == 12:
                self.d.log(f"助记词: {' '.join(found)}")
                self.d.screenshot("mnemonic_revealed")
                return words
            self.d.log(f"重试 {attempt+1}/3: 只读到 {len(found)}/12")
            self.d.dump_xml_debug(f"mnemonic_attempt{attempt+1}")
            time.sleep(1)

        self.d.log(f"警告: 最终只读到 {len(found)}/12")
        self.d.screenshot("mnemonic_revealed")
        return words

    def click_verify_button(self):
        self.d.click(cfg.MNEMONIC_PAGE["verify_btn"], "备份完成并验证")
        self.d.wait_for_any_text(["确定助记词", "确认助记词", "验证助记词"], 8)

    # ==================== 助记词验证 ====================

    def verify_mnemonic(self, words):
        """
        解析验证页 position → [w1,w2,w3] 映射，
        按位置从小到大点击正确单词。
        最后点「确认」。
        """
        self._wait("确定助记词", 5, "verify_page")
        self.d.log("验证助记词...")
        time.sleep(1)

        xml = self.dump_xml()
        raw = xml.encode("utf-8")

        # 解析 tokens
        tokens = []
        for m in re.finditer(rb'content-desc="([^"]*?)"', raw):
            val = m.group(1).strip()
            if not val:
                continue
            try:
                dcd = val.decode("utf-8")
            except Exception:
                continue
            if re.match(r"^\d{1,2}$", dcd) and 1 <= int(dcd) <= 12:
                tokens.append(("pos", int(dcd)))
            elif re.match(r"^[a-z]+$", dcd):
                tokens.append(("word", dcd))

        # 分组
        rows = {}
        i = 0
        while i < len(tokens):
            if tokens[i][0] == "pos":
                pos = tokens[i][1]
                i += 1
                wl = []
                while i < len(tokens) and tokens[i][0] == "word":
                    wl.append(tokens[i][1])
                    i += 1
                if wl:
                    rows[pos] = wl
            else:
                i += 1

        if not rows:
            self.d.log("验证页解析失败，跳过")
            self.d.dump_xml_debug("verify_parse_fail")
            self.d.screenshot("verify_parse_fail")
            return False

        positions = sorted(rows.keys())
        self.d.log(f"待验证位置: {positions}")

        for pos in positions:
            expected = words[pos] if pos < len(words) else None
            candidates = rows[pos]
            if not expected:
                self.d.log(f"位置 {pos}: 没有助记词数据，跳过")
                continue
            self.d.log(f"位置 {pos}: 期望 {expected}, 候选 {candidates}")

            hit = False
            for elem in self.d.d(clickable=True):
                cd = elem.info.get("contentDescription", "").strip()
                if cd == expected:
                    b = elem.info["bounds"]
                    cx = (b["left"] + b["right"]) // 2
                    cy = (b["top"] + b["bottom"]) // 2
                    subprocess.run(
                        ["adb", "-s", self.d.serial, "shell", "input", "tap",
                         str(cx), str(cy)],
                        capture_output=True,
                    )
                    time.sleep(0.4)
                    hit = True
                    break

            if not hit:
                try:
                    idx = candidates.index(expected)
                    ri = list(rows.keys()).index(pos)
                    x = 60 + idx * 320 + 160
                    y = 735 + ri * 255
                    subprocess.run(
                        ["adb", "-s", self.d.serial, "shell", "input", "tap",
                         str(x), str(y)],
                        capture_output=True,
                    )
                    time.sleep(0.4)
                except ValueError:
                    self.d.log(f"错误：'{expected}' 不在候选词中")
                    self.d.screenshot("verify_fail")
                    return False

        time.sleep(0.5)
        self._wait("确认", 3, "verify_confirm_btn")
        self.d.click(cfg.VERIFY["confirm"], "确认验证")
        self.d.screenshot("verify_done")
        return True

    # ==================== 密码设置 ====================

    def set_password(self, after_kw="备份完成"):
        """设置密码，然后等待 after_kw 出现"""
        self.d.wait_for_any_text(["管理密码", "设置PIN"], 5)
        self.d.log("设置密码...")
        self.d.setup_ime()
        self.d.input_text(cfg.PASSWORD_PAGE["input_pwd"],
                          cfg.PASSWORD, "密码")
        self.d.input_text(cfg.PASSWORD_PAGE["input_confirm"],
                          cfg.PASSWORD, "确认密码")
        self.d.click(cfg.PASSWORD_PAGE["confirm_btn"], "确认密码")
        self._wait(after_kw, 10, "after_password")

    # ==================== 完成页 ====================

    def click_complete(self):
        self._wait("备份完成", 8, "complete_dialog")
        self.d.click(cfg.COMPLETE["btn"], "完成")
        self._wait("发送", 10, "home_page")
        self.d.screenshot("home_page")

    # ==================== 导入-助记词输入 ====================

    def import_mnemonic(self, mnemonic, name):
        self._wait("导入钱包", 5, "import_page")
        self.d.click(cfg.IMPORT["mnemonic_option"], "助记词方式")
        self.d.screenshot("import_method")
        self.d.setup_ime()
        self.d.input_text(cfg.IMPORT["textarea"], mnemonic, "助记词")
        self.d.input_text(cfg.IMPORT["wallet_name"], name, "钱包名称")
        self.d.click(cfg.IMPORT["submit"], "导入钱包")
        self.d.wait_for_any_text(["管理密码", "设置PIN"], 25)

    # ==================== 稍后备份 ====================

    def backup_later(self):
        """在助记词页点「稍后备份」→ 确认弹框"""
        self._wait("稍后备份", 5, "backup_later_btn")
        self.d.click(cfg.MNEMONIC_PAGE["backup_later"], "稍后备份")
        time.sleep(1.5)
        self.d.click(cfg.BACKUP_CONFIRM["confirm"], "确认备份")
        self.d.wait_for_any_text(["管理密码", "设置PIN"], 8)

    # ==================== 钱包详情 ====================

    def home_to_wallet_detail(self):
        """首页点钱包名右侧箭头进入钱包详情"""
        self.d.click(cfg.WALLET_DETAIL["arrow"], "钱包详情")
        self._wait("导出私钥", 5, "wallet_detail")
        self.d.screenshot("wallet_detail")

    def sync_wallet(self, network_name):
        """钱包详情 → 钱包同步 → 搜索自定义网络 → 选择 → 开始同步"""
        self._wait("钱包同步", 5, "wallet_detail")
        self.d.click(cfg.WALLET_DETAIL["sync"], "钱包同步")
        time.sleep(2)
        self.d.screenshot("sync_page")

        # 自定义网络不在预设列表中，用搜索框查找
        # 搜索框在 [35,804][1045,889] 附近，点中间聚焦
        subprocess.run(
            ["adb", "-s", self.d.serial, "shell", "input", "tap",
             "540", "846"],
            capture_output=True,
        )
        time.sleep(0.5)
        safe = network_name.replace(" ", "%s")
        subprocess.run(
            ["adb", "-s", self.d.serial, "shell", "input", "text", safe],
            capture_output=True,
        )
        self.d.log(f"搜索网络: {network_name}")
        time.sleep(2)
        self.d.screenshot("sync_search_result")
        self.d.dump_xml_debug("sync_search_result")

        net = self.d.find_text(network_name)
        if not net:
            subprocess.run(
                ["adb", "-s", self.d.serial, "shell", "input", "keyevent", "KEYCODE_ENTER"],
                capture_output=True,
            )
            time.sleep(1.5)
            net = self.d.find_text(network_name)

        if net:
            b = net.info["bounds"]
            cx = (b["left"] + b["right"]) // 2
            cy = (b["top"] + b["bottom"]) // 2
            subprocess.run(
                ["adb", "-s", self.d.serial, "shell", "input", "tap",
                 str(cx), str(cy)],
                capture_output=True,
            )
            self.d.log(f"已选择网络 '{network_name}'")
            time.sleep(1)
        else:
            self.d.log(f"[WARN] 搜索后未找到网络 '{network_name}'")
            self.d.dump_xml_debug("sync_search_fail")

        # 点开始同步
        self.d.click_exists("开始同步", timeout=8)
        time.sleep(2)
        self.d.screenshot("sync_done")
        self.d.dump_xml_debug("after_sync_click")

        # 节点管理页 → 系统返回键直到回到首页
        for i in range(6):
            subprocess.run(
                ["adb", "-s", self.d.serial, "shell", "input", "keyevent", "KEYCODE_BACK"],
                capture_output=True,
            )
            time.sleep(1)
            if self.d.wait_for_text("发送", 2):
                self.d.log("已回到首页")
                break

    # ==================== 导出私钥 ====================

    def export_private_key(self):
        """
        钱包详情 → 导出私钥 → 勾选声明 → 下一步
        → 输入密码 → 确认 → 点击查看 → 返回私钥
        """
        self._wait("导出私钥", 5, "export_key_btn")
        self.d.click(cfg.WALLET_DETAIL["export_key"], "导出私钥")
        self._wait("下一步", 3, "export_warning")
        self.d.screenshot("export_warning")

        # 勾选 3 个声明
        for loc in cfg.EXPORT_KEY["checkboxes"]:
            x, y = loc["fallback"]
            subprocess.run(
                ["adb", "-s", self.d.serial, "shell", "input", "tap",
                 str(x), str(y)],
                capture_output=True,
            )
            time.sleep(0.3)
        self.d.log("勾选私钥声明")
        self.d.screenshot("export_checked")

        # 下一步
        self.d.click(cfg.EXPORT_KEY["next"], "下一步")
        time.sleep(1.5)

        # 输入密码验证
        self._wait("确认", 3, "export_pwd_dialog")
        self.d.setup_ime()
        self.d.input_text(cfg.EXPORT_KEY["pwd_input"], cfg.PASSWORD, "验证密码")
        self.d.click(cfg.EXPORT_KEY["pwd_confirm"], "确认")
        self._wait("点击查看私钥", 5, "export_reveal_page")

        # 点击查看私钥
        self.d.click(cfg.EXPORT_KEY["reveal"], "点击查看私钥")
        time.sleep(2)
        self.d.screenshot("private_key_shown")

        # 读取私钥（在 text 属性中）
        pk = None
        xml = self.dump_xml()
        for m in re.finditer(rb'text="(0x[0-9a-f]{64})"', xml.encode("utf-8")):
            pk = m.group(1).decode()
            self.d.log(f"私钥: {pk}")
            self.d.screenshot("private_key_read")
            break

        if not pk:
            self.d.log("警告: 未读到私钥")
            self.d.dump_xml_debug("private_key_fail")
            return None

        # 点击「复制私钥」并验证剪贴板
        self._click_copy_and_verify(pk)
        return pk

    def _click_copy_and_verify(self, expected: str):
        """查找复制按钮 → 点击 → 验证剪贴板内容"""
        copy_btn = None
        for elem in self.d.d(clickable=True):
            cd = elem.info.get("contentDescription", "").strip()
            if "复制" in cd:
                copy_btn = elem
                break

        if not copy_btn:
            self.d.log("未找到复制按钮，尝试坐标点击")
            loc = cfg.EXPORT_KEY.get("copy", {"fallback": (540, 950)})
            fb = loc.get("fallback", (540, 950))
            self.d.click(fb, "复制私钥(fallback)")
        else:
            b = copy_btn.info["bounds"]
            cx = (b["left"] + b["right"]) // 2
            cy = (b["top"] + b["bottom"]) // 2
            subprocess.run(
                ["adb", "-s", self.d.serial, "shell", "input", "tap",
                 str(cx), str(cy)],
                capture_output=True,
            )
            self.d.log(f"点击复制按钮 ({cx},{cy})")

        time.sleep(1)
        self.d.screenshot("after_copy")

        # 验证剪贴板
        try:
            clip = self.d.d.clipboard
            if clip == expected:
                self.d.log("[OK] 私钥已复制到剪贴板，内容验证通过")
            else:
                self.d.log(f"[WARN] 剪贴板内容与私钥不匹配")
                self.d.log(f"  期望: {expected[:20]}...")
                self.d.log(f"  剪贴板: {clip[:20] if clip else '空'}...")
                self.d.screenshot("clipboard_mismatch")
        except Exception as e:
            self.d.log(f"剪贴板检查跳过 ({e})")

    # ==================== 导入-私钥输入 ====================

    def import_private_key(self, private_key, name):
        """导入方式页选私钥 → 输入私钥 → 钱包名 → 提交"""
        self._wait("导入方式", 5, "import_method_page")
        self.d.click(cfg.PRIVATE_KEY_IMPORT["option"], "私钥方式")
        time.sleep(1)
        self.d.screenshot("import_pk_method")
        self.d.setup_ime()
        # 输入私钥
        self.d.input_text(cfg.PRIVATE_KEY_IMPORT["textarea"],
                          private_key, "私钥")
        # input_text 自带 clear_text，钱包名称会清掉默认值再填入
        self.d.input_text(cfg.PRIVATE_KEY_IMPORT["wallet_name"],
                          name, "钱包名称")
        # 等按钮从 enabled=false 变为可用，用 adb tap 绕过键盘遮挡
        time.sleep(2)
        self.d.click(cfg.PRIVATE_KEY_IMPORT["submit"], "导入钱包")
        self.d.wait_for_any_text(["管理密码", "设置PIN"], 25)

    # ==================== 自定义网络 ====================

    def add_custom_network(self, name, rpc, chain_id, symbol="", explorer=""):
        """我的 → 网络管理 → 添加自定义网络 → 填写表单 → 保存 → 返回列表"""
        self._wait("我的", 5, "profile_page")
        # 点击「网络管理」
        net_elem = self.d.find_text("网络管理")
        if net_elem:
            b = net_elem.info["bounds"]
            cx = (b["left"] + b["right"]) // 2
            cy = (b["top"] + b["bottom"]) // 2
            subprocess.run(
                ["adb", "-s", self.d.serial, "shell", "input", "tap",
                 str(cx), str(cy)],
                capture_output=True,
            )
        else:
            self.d.click((665, 858), "网络管理(fallback)")
        self._wait("网络管理", 5, "network_list_page")

        # 点击「添加自定义网络」
        self.d.click((540, 1809), "添加自定义网络")
        self._wait("自定义网络", 5, "custom_network_form")
        self.d.screenshot("custom_network_form")
        self.d.setup_ime()

        # NAF EditText：用 adb tap 聚焦 + adb input text 输入
        self.d.input_text_adb(cfg.CUSTOM_NETWORK["network_name"], name)
        self.d.input_text_adb(cfg.CUSTOM_NETWORK["rpc_url"], rpc)
        self.d.input_text_adb(cfg.CUSTOM_NETWORK["chain_id"], chain_id)
        if symbol:
            self.d.input_text_adb(cfg.CUSTOM_NETWORK["symbol"], symbol)

        # 在最后一个字段按 Enter 尝试提交表单
        subprocess.run(
            ["adb", "-s", self.d.serial, "shell", "input", "keyevent", "KEYCODE_ENTER"],
            capture_output=True,
        )
        time.sleep(2)

        # 验证是否跳转到网络管理列表
        if self.d.wait_for_text("添加自定义网络", 5):
            self.d.log("添加自定义网络文本已找到")
            self.d.dump_xml_debug("after_enter_success")
            self.d.screenshot("network_list_after_add")
            return True
        self.d.dump_xml_debug("after_enter_fail")
        self.d.log("Enter未生效")

        # Enter 没生效，尝试点击保存按钮
        # 保存按钮居中全宽 [45,1743][1035,1875]
        self.d.wait_clickable("保存", 8)
        subprocess.run(
            ["adb", "-s", self.d.serial, "shell", "input", "tap",
             "540", "1809"],
            capture_output=True,
        )
        self.d.log("点击保存按钮 (810, 1809)")
        time.sleep(2)

        # 验证回到网络管理列表
        if not self.d.wait_for_text("添加自定义网络", 5):
            self.d.log("[FAIL] 保存后未回到网络管理列表")
            self.d.dump_xml_debug("after_save_fail")
            self.d.screenshot("save_fail")
            return False
        self.d.log("保存成功，回到网络管理列表")
        self.d.dump_xml_debug("after_save_ok")
        self.d.screenshot("network_list_after_add")
        return True

    def refresh_balance(self):
        """下拉刷新首页余额"""
        import subprocess
        subprocess.run(
            ["adb", "-s", self.d.serial, "shell", "input", "swipe",
             "540", "300", "540", "1000", "300"],
            capture_output=True,
        )
        time.sleep(3)

    def find_nearest_card_below(self, header_bottom, keyword="BNB"):
        """在 header 下方找最近的可点击钱包卡片"""
        best = None
        best_dist = float("inf")
        for elem in self.d.d(clickable=True):
            eb = elem.info["bounds"]
            cd = elem.info.get("contentDescription", "").strip()
            if cd and keyword in cd and eb["top"] >= header_bottom - 20:
                dist = eb["top"] - header_bottom
                if dist < best_dist:
                    best_dist = dist
                    best = elem
        return best

    # ==================== 助记词验证-错误尝试 ====================

    def verify_mnemonic_wrong_attempt(self, words):
        """
        在验证页故意点一个错误单词，验证 App 有错误反馈。
        返回 True 表示检测到了错误提示。
        """
        self.d.wait_for_any_text(["确定助记词", "确认助记词", "验证助记词"], 5)
        time.sleep(1)

        xml = self.dump_xml()
        raw = xml.encode("utf-8")

        tokens = []
        for m in re.finditer(rb'content-desc="([^"]*?)"', raw):
            val = m.group(1).strip()
            if not val:
                continue
            try:
                dcd = val.decode("utf-8")
            except Exception:
                continue
            if re.match(r"^\d{1,2}$", dcd) and 1 <= int(dcd) <= 12:
                tokens.append(("pos", int(dcd)))
            elif re.match(r"^[a-z]+$", dcd):
                tokens.append(("word", dcd))

        rows = {}
        i = 0
        while i < len(tokens):
            if tokens[i][0] == "pos":
                pos = tokens[i][1]
                i += 1
                wl = []
                while i < len(tokens) and tokens[i][0] == "word":
                    wl.append(tokens[i][1])
                    i += 1
                if wl:
                    rows[pos] = wl
            else:
                i += 1

        if not rows:
            self.d.log("verify_wrong: 页面解析失败")
            return False

        first_pos = sorted(rows.keys())[0]
        candidates = rows[first_pos]
        expected = words[first_pos] if first_pos < len(words) else ""
        wrong = [w for w in candidates if w != expected]
        if not wrong:
            self.d.log(f"位置 {first_pos}: 没有错误候选词")
            return False

        self.d.log(f"位置 {first_pos}: 期望 '{expected}', 故意点 '{wrong[0]}'")
        try:
            idx = candidates.index(wrong[0])
            ri = list(rows.keys()).index(first_pos)
            x = 60 + idx * 320 + 160
            y = 735 + ri * 255
            subprocess.run(
                ["adb", "-s", self.d.serial, "shell", "input", "tap", str(x), str(y)],
                capture_output=True,
            )
            time.sleep(1.5)
        except ValueError:
            return False

        error_found = self.d.wait_for_any_text(
            ["错误", "不正确", "重试", "wrong", "失败"], 4
        )
        self.d.log(f"错误反馈: {'检测到' if error_found else '未检测到'}")
        return bool(error_found)

    # ==================== XML ====================

    def dump_xml(self):
        return self.d.dump_xml()

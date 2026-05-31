# -*- coding:utf-8 -*-
"""
测试运行器——逐步骤执行并报告 PASS / FAIL，自动截图。

用法:
  python run_tests.py              # 依次跑创建 + 导入
  python run_tests.py --create     # 只跑创建
  python run_tests.py --import     # 只跑导入
"""

import sys
import io
# 修复 Windows GBK 终端编码
if sys.stdout.encoding and sys.stdout.encoding.upper() != "UTF-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
if sys.stderr.encoding and sys.stderr.encoding.upper() != "UTF-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

import time
import traceback

from device import Device
from pages import Pages
import config as cfg

# Windows GBK 终端下避免 Unicode 编码错误
_OK = "[OK]"
_FAIL = "[FAIL]"


class TestCase:
    """单个测试用例：包含多个步骤，自动截图 + 结果报告"""

    def __init__(self, name):
        self.name = name
        self.results = []          # [(step_name, ok, error_msg)]
        self.dev = Device()

    def step(self, desc, fn, *args, **kwargs):
        """执行一步，记录结果"""
        try:
            self.dev.log(">> " + desc)
            fn(*args, **kwargs)
            self.results.append((desc, True, ""))
            print(f"       {_OK} PASS")
        except Exception as e:
            tb = traceback.format_exc()
            self.results.append((desc, False, str(e)))
            print(f"       {_FAIL} FAIL: {e}")
            self.dev.screenshot(f"FAIL_{desc[:20]}")
            # 不中断，继续下一步

    def report(self):
        total = len(self.results)
        passed = sum(1 for _, ok, _ in self.results if ok)
        print(f"\n{'='*50}")
        print(f"  用例: {self.name}")
        print(f"  结果: {passed}/{total} 通过 ({passed*100//total}%)")
        for desc, ok, err in self.results:
            icon = _OK if ok else _FAIL
            print(f"  {icon} {desc}")
            if err:
                print(f"      原因: {err}")
        print(f"{'='*50}\n")
        return passed == total


# ==================== 测试用例 ====================

def test_create_wallet():
    tc = TestCase("创建钱包")
    p = Pages(tc.dev)

    tc.dev.clear_and_launch()

    tc.step("欢迎页 - 创建钱包", p.welcome_create)
    tc.step("选择 BNB Chain", p.select_bnb)
    tc.step("安全提示确认", p.security_acknowledge)
    tc.step("备份声明勾选", p.backup_proceed)

    words = [None] * 13
    def _reveal():
        nonlocal words
        words = p.reveal_and_read()
    tc.step("读取助记词", _reveal)

    tc.step("点击验证", p.click_verify_button)

    def _verify():
        p.verify_mnemonic(words)
    tc.step("验证助记词", _verify)

    tc.step("设置密码", p.set_password)
    tc.step("完成", p.click_complete)

    tc.report()
    return words


def test_create_wallet_backup_later():
    tc = TestCase("创建钱包-稍后备份")
    p = Pages(tc.dev)

    tc.dev.clear_and_launch()

    tc.step("欢迎页 - 创建钱包", p.welcome_create)
    tc.step("选择 BNB Chain", p.select_bnb)
    tc.step("安全提示确认", p.security_acknowledge)
    tc.step("备份声明勾选", p.backup_proceed)

    words = [None] * 13
    def _reveal():
        nonlocal words
        words = p.reveal_and_read()
    tc.step("读取助记词", _reveal)

    tc.step("稍后备份", p.backup_later)
    tc.step("设置密码", p.set_password)

    tc.report()
    return words


def test_export_private_key(prev_words=None):
    tc = TestCase("导出私钥")
    p = Pages(tc.dev)

    # 从首页开始，不清除数据
    tc.step("进入钱包详情", p.home_to_wallet_detail)

    pk = [None]
    def _export():
        pk[0] = p.export_private_key()
    tc.step("导出私钥", _export)

    tc.report()
    return pk[0]


def test_import_wallet():
    tc = TestCase("导入钱包-助记词")
    p = Pages(tc.dev)

    tc.dev.clear_and_launch()

    tc.step("欢迎页 - 导入钱包", p.welcome_import)
    tc.step("选择 BNB Chain", p.select_bnb)

    def _import():
        p.import_mnemonic(cfg.MNEMONIC, cfg.WALLET_NAME)
    tc.step("输入助记词并提交", _import)

    time.sleep(1)

    tc.step("设置密码", p.set_password)
    tc.step("完成", p.click_complete)

    tc.report()


def test_import_by_private_key(private_key):
    tc = TestCase("导入钱包-私钥")
    p = Pages(tc.dev)

    tc.dev.clear_and_launch()

    tc.step("欢迎页 - 导入钱包", p.welcome_import)
    tc.step("选择 BNB Chain", p.select_bnb)

    def _import():
        p.import_private_key(private_key, "PKWallet")
    tc.step("输入私钥并提交", _import)

    time.sleep(1)

    tc.step("设置密码", p.set_password)
    tc.step("完成", p.click_complete)

    tc.report()


def main():
    mode = "all"
    if len(sys.argv) > 1:
        mode = sys.argv[1].lstrip("-").lower()

    if mode in ("create", "c"):
        words = test_create_wallet()
        if words and words[1]:
            print(f"\n助记词: {' '.join(words[1:])}")

    elif mode in ("import", "i"):
        test_import_wallet()

    elif mode == "backup_later":
        test_create_wallet_backup_later()

    elif mode == "export":
        # 先创建钱包，再导出私钥
        words = test_create_wallet()
        if words and words[1]:
            print(f"\n助记词: {' '.join(words[1:])}")
        pk = test_export_private_key()
        if pk:
            print(f"\n私钥: {pk}")

    elif mode == "pk":
        pk = test_export_private_key()
        if pk:
            test_import_by_private_key(pk)

    else:
        # 完整流程：创建 → 导出私钥 → 私钥导入
        words = test_create_wallet()
        if words and words[1]:
            print(f"\n创建的钱包助记词: {' '.join(words[1:])}")

        pk = test_export_private_key()
        if pk:
            print(f"\n导出的私钥: {pk}")
            test_import_by_private_key(pk)

        test_import_wallet()


if __name__ == "__main__":
    main()

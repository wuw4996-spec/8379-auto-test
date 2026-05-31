# -*- coding:utf-8 -*-
"""业务流程——编排完整的创建/导入链路"""

import time
import subprocess

import config as cfg
from device import Device
from pages import Pages


def create_wallet(device: Device) -> list:
    """
    创建钱包完整流程。
    返回 12 个助记词 (list[12])。
    """
    pages = Pages(device)
    total = 9

    device.step(1, total, "创建钱包")
    pages.welcome_create()

    device.step(2, total, "选择 BNB Chain")
    pages.select_bnb()

    device.step(3, total, "安全提示确认")
    pages.security_acknowledge()

    device.step(4, total, "备份声明勾选")
    pages.backup_proceed()

    device.step(5, total, "读取助记词")
    words = pages.reveal_and_read()

    device.step(6, total, "进入验证")
    pages.click_verify_button()

    device.step(7, total, "验证助记词")
    pages.verify_mnemonic(words)

    device.step(8, total, "设置密码")
    pages.set_password()

    device.step(9, total, "完成")
    pages.click_complete()

    device.log("[OK] 钱包创建成功")
    return words


def create_wallet_backup_later(device: Device, set_pwd=True) -> list:
    """
    创建钱包 + 稍后备份，不验证助记词。
    """
    pages = Pages(device)
    total = 7 if set_pwd else 5

    device.step(1, total, "创建钱包")
    pages.welcome_create()

    device.step(2, total, "选择 BNB Chain")
    pages.select_bnb()

    device.step(3, total, "安全提示确认")
    pages.security_acknowledge()

    device.step(4, total, "备份声明勾选")
    pages.backup_proceed()

    device.step(5, total, "读取助记词")
    words = pages.reveal_and_read()

    device.step(6, total, "稍后备份")
    pages.backup_later()

    if set_pwd:
        device.step(7, total, "设置密码")
        pages.set_password()

    device.log("[OK] 钱包创建（稍后备份）")
    return words


def export_private_key(device: Device) -> str:
    """
    首页 → 钱包详情 → 导出私钥
    返回私钥字符串。
    """
    pages = Pages(device)
    total = 2

    device.step(1, total, "进入钱包详情")
    pages.home_to_wallet_detail()

    device.step(2, total, "导出私钥")
    pk = pages.export_private_key()

    if pk:
        device.log(f"[OK] 私钥导出成功")
    else:
        device.log("[FAIL] 私钥导出失败")
    return pk


def import_wallet(device: Device,
                  mnemonic=cfg.MNEMONIC,
                  name=cfg.WALLET_NAME):
    """
    导入钱包完整流程（助记词方式）。
    """
    pages = Pages(device)
    total = 7

    device.step(1, total, "导入钱包")
    pages.welcome_import()

    device.step(2, total, "选择 BNB Chain")
    pages.select_bnb()

    device.step(3, total, "选择助记词方式")
    pages.import_mnemonic(mnemonic, name)

    device.step(4, total, "等待导入")
    time.sleep(1)

    device.step(5, total, "设置密码")
    pages.set_password()

    device.step(6, total, "完成")
    pages.click_complete()

    device.step(7, total, "验证")
    device.log("[OK] 钱包导入成功")
    return True


def import_wallet_by_private_key(device: Device,
                                  private_key: str,
                                  name: str = "ImportPK"):
    """
    私钥导入钱包。密码后直接进入首页，无"备份完成"中间页。
    """
    pages = Pages(device)
    total = 5

    device.step(1, total, "导入钱包")
    pages.welcome_import()

    device.step(2, total, "选择 BNB Chain")
    pages.select_bnb()

    device.step(3, total, "私钥导入")
    pages.import_private_key(private_key, name)

    device.step(4, total, "设置密码")
    pages.set_password(after_kw="发送")

    device.step(5, total, "验证首页")
    pages.d.screenshot("home_page")
    device.log("[OK] 私钥导入成功")
    return True


def add_bsc_testnet(device: Device):
    """添加 BSC 测试网自定义网络并同步钱包，然后发送测试转账"""
    pages = Pages(device)
    total = 5

    device.step(1, total, "进入我的")
    pages.d.click((108, 1836), "首页")
    time.sleep(1)
    pages.d.click((954, 1836), "我的")
    time.sleep(1.5)

    device.step(2, total, "添加自定义网络")
    ok = pages.add_custom_network(
        name=cfg.BSC_TESTNET["name"],
        rpc=cfg.BSC_TESTNET["rpc"],
        chain_id=cfg.BSC_TESTNET["chain_id"],
        symbol=cfg.BSC_TESTNET["symbol"],
    )
    if not ok:
        device.log("[FAIL] 添加 BSC 测试网失败")
        return False

    device.step(3, total, "返回首页")
    pages.d.click((84, 156), "返回")
    time.sleep(1.5)
    pages.d.click((108, 1836), "首页")
    time.sleep(2)

    device.step(4, total, "钱包同步到测试网")
    pages.home_to_wallet_detail()
    pages.sync_wallet(cfg.BSC_TESTNET["name"])

    # 首页 → 点三横杠打开钱包列表 → 下滑 → 选 BSC-Test 下的钱包卡片
    pages.d.click((42, 156), "三横杠")
    time.sleep(2)
    for _ in range(6):
        subprocess.run(
            ["adb", "-s", device.serial, "shell", "input", "swipe",
             "540", "900", "540", "300", "80"],
            capture_output=True,
        )
        time.sleep(0.8)
        net = pages.d.find_text(cfg.BSC_TESTNET["name"])
        if net:
            break
    pages.d.dump_xml_debug("wallet_list")
    net = pages.d.find_text(cfg.BSC_TESTNET["name"])
    if net:
        b = net.info["bounds"]
        header_bottom = b["bottom"]
        wallet_card = pages.find_nearest_card_below(header_bottom, "BNB")
        if wallet_card:
            wb = wallet_card.info["bounds"]
            cx = (wb["left"] + wb["right"]) // 2
            cy = (wb["top"] + wb["bottom"]) // 2
            pages.d.click((cx, cy), "切换到BSC-Test钱包")
        else:
            cx = (b["left"] + b["right"]) // 2
            cy = (b["top"] + b["bottom"]) // 2
            pages.d.click((cx, cy), "切换到BSC-Test(header)")
        time.sleep(2)
    else:
        device.log("[FAIL] 钱包列表中未找到 BSC-Test")
        pages.d.screenshot("wallet_list_fail")

    pages.d.screenshot("bsc_testnet_home")
    device.log("[OK] BSC 测试网已添加并同步")

    device.step(5, total, "发送测试转账")
    from faucet_utils import get_address
    to_addr = cfg.SEND.get("to_address", "") or get_address(cfg.PRIVATE_KEY)
    amt = cfg.SEND.get("amount", "0.001")
    device.log(f"转账 {amt} tBNB → {to_addr[:10]}...{to_addr[-6:]}")

    # 点击"发送"
    send_btn = pages.d.find_text("发送")
    assert send_btn, "未找到发送按钮"
    pages.d.click(send_btn, "发送")
    time.sleep(2)

    # 选 tBNB 代币
    tbnb = pages.d.find_text("tBNB")
    assert tbnb, "未找到 tBNB 代币"
    pages.d.click(tbnb, "选择tBNB")
    time.sleep(2)

    # 填表单 (NAF EditText 用 adb input text)
    pages.d.setup_ime()
    subprocess.run(["adb", "-s", device.serial, "shell", "input", "tap", "540", "405"])
    time.sleep(0.5)
    subprocess.run(["adb", "-s", device.serial, "shell", "input", "text", to_addr])
    device.log("已填入地址")
    subprocess.run(["adb", "-s", device.serial, "shell", "input", "tap", "427", "693"])
    time.sleep(0.5)
    subprocess.run(["adb", "-s", device.serial, "shell", "input", "text", amt])
    device.log("已填入金额")
    time.sleep(1)

    # 点确认
    confirm = pages.d.find_text("确认")
    assert confirm and confirm.info.get("enabled"), "确认按钮不可用"
    pages.d.click(confirm, "确认提交")
    time.sleep(2)

    # 输密码
    subprocess.run(["adb", "-s", device.serial, "shell", "input", "tap", "540", "1437"])
    time.sleep(0.5)
    subprocess.run(["adb", "-s", device.serial, "shell", "input", "text", cfg.PASSWORD])
    device.log("已输入密码")
    time.sleep(1)
    pwd_confirm = pages.d.find_text("确认")
    if pwd_confirm and pwd_confirm.info.get("enabled"):
        pages.d.click(pwd_confirm, "密码确认")
    else:
        subprocess.run(["adb", "-s", device.serial, "shell", "input", "tap", "786", "1625"])
    device.log("交易已提交")

    time.sleep(3)
    pages.d.screenshot("tx_done")
    device.log("[OK] 测试转账完成")
    return True

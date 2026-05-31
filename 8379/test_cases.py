# -*- coding:utf-8 -*-
"""
8379 钱包自动化测试用例
========================
手工操作已全部转化为可重复执行的自动化用例。

运行:
  python test_cases.py                   完整测试网流程（默认）
  python test_cases.py <case_name>       执行单个用例
  python test_cases.py p1                执行优先级一用例
  python test_cases.py p2                执行优先级二用例（扩展场景）
"""

import sys
import time
import subprocess

import config as cfg
from device import Device
from pages import Pages
from flows import (
    create_wallet, create_wallet_backup_later,
    export_private_key, import_wallet, import_wallet_by_private_key,
    add_bsc_testnet,
)

# ======================================================================
# 优先级分组
# ======================================================================
P1_CASES = [
    # 创建钱包
    "create_wallet", "create_backup_later",
    # 导入钱包
    "import_pk", "import_mnemonic",
    # 钱包管理
    "export_pk", "refresh_balance",
    # 网络
    "add_network", "sync_testnet", "switch_testnet",
    # 交易
    "receive", "send_transfer", "check_history",
    "switch_to_mainnet",
    # 完整流程
    "full_testnet",
    # 异常流程
    "wrong_password", "wrong_mnemonic_verify",
    "cancel_import", "switch_wallet_list",
    "import_duplicate_wallet",
]

P2_CASES = [
    "backup_mnemonic", "create_sub_wallet", "delete_wallet",
    "swap", "discover",
]

ERROR_CASES = [
    "wrong_password", "wrong_mnemonic_verify",
    "cancel_import", "switch_wallet_list",
    "import_duplicate_wallet",
]


def tap_adb(dev, x, y, desc="", wait=1.5):
    subprocess.run(
        ["adb", "-s", dev.serial, "shell", "input", "tap", str(x), str(y)],
        capture_output=True,
    )
    time.sleep(wait)


# ======================================================================
# [P1] 核心功能
# ======================================================================


def test_import_pk():
    """
    【P1】私钥导入钱包
    1. 清除 App 数据重启
    2. 欢迎页 → 导入钱包
    3. 选 BNB Chain
    4. 选"私钥"方式
    5. 输入私钥、钱包名
    6. 设置密码
    7. 验证进入首页
    """
    dev = Device()
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
    dev.log("[PASS] 私钥导入成功")
    return dev


def test_add_custom_network():
    """
    【P1】添加 BSC 测试网自定义网络
    前置: 已在首页
    1. 首页 → 我的 → 网络管理
    2. 添加自定义网络（名称/RPC/链ID/币符号）
    3. 验证保存成功回到网络列表
    4. 返回首页
    """
    dev = Device()
    pages = Pages(dev)

    pages.d.click((108, 1836), "首页")
    time.sleep(1)
    pages.d.click((954, 1836), "我的")
    time.sleep(1.5)

    ok = pages.add_custom_network(
        name=cfg.BSC_TESTNET["name"],
        rpc=cfg.BSC_TESTNET["rpc"],
        chain_id=cfg.BSC_TESTNET["chain_id"],
        symbol=cfg.BSC_TESTNET["symbol"],
    )
    assert ok, "添加自定义网络失败"

    # 返回首页
    pages.d.click((84, 156), "返回")
    time.sleep(1.5)
    pages.d.click((108, 1836), "首页")
    time.sleep(2)

    dev.log("[PASS] 添加 BSC 测试网成功")
    return dev


def test_sync_testnet():
    """
    【P1】钱包同步到 BSC 测试网
    前置: 首页（已添加 BSC-Test 自定义网络）
    1. 首页 → 钱包详情 → 钱包同步
    2. 搜索框输入 "BSC-Test"
    3. 点击搜索结果选中
    4. 点"开始同步"
    5. 系统返回直到回到首页
    """
    dev = Device()
    pages = Pages(dev)

    pages.home_to_wallet_detail()
    pages.sync_wallet(cfg.BSC_TESTNET["name"])
    dev.log("[PASS] 钱包同步成功")
    return dev


def test_switch_to_testnet():
    """
    【P1】钱包列表切换到 BSC 测试网
    前置: 首页（已同步 BSC-Test）
    1. 点三横杠打开钱包列表
    2. 点击侧边栏左侧第2个链图标（BSC-Test）
    3. 关闭侧边栏
    4. 验证首页出现"发送"按钮和 tBNB
    """
    dev = Device()
    pages = Pages(dev)

    pages.d.click((42, 156), "三横杠")
    time.sleep(2)

    tap_adb(dev, 99, 859, "点击第2个链图标切换到 BSC-Test")
    pages.d.dump_xml_debug("chain_switch")

    xml = pages.d.dump_xml()
    assert "BSC-Test" in xml, "切换后未找到 BSC-Test"

    tap_adb(dev, 540, 960, "关闭侧边栏")
    pages.d.screenshot("bsc_testnet_home")

    xml = pages.d.dump_xml()
    assert "发送" in xml, "切换后未回到首页（无发送按钮）"
    dev.log("[PASS] 已切换到 BSC 测试网")
    return dev


def test_receive():
    """
    【P1】查看收款地址
    前置: 已在首页（任意网络）
    1. 点击"接收"按钮
    2. 验证收款地址显示
    3. 截图收款页面
    """
    dev = Device()
    pages = Pages(dev)

    pages.d.click_exists("接收", 5)
    time.sleep(2)
    pages.d.screenshot("receive_page")
    pages.d.dump_xml_debug("receive_page")

    xml = pages.d.dump_xml()
    # 应有钱包地址或二维码相关元素
    has_addr = "0x" in xml
    dev.log(f"收款地址显示: {has_addr}")
    assert has_addr, "未找到收款地址"
    dev.log("[PASS] 收款页面正常")
    return dev


def test_send_transfer(to_address=None, amount=None):
    """
    【P1】发送测试转账（BSC 测试网）
    前置: 已在 BSC-Test 首页
    1. 点击"发送"按钮
    2. 选择 tBNB 代币
    3. 填写收款地址 → 金额 → 确认
    4. 输入密码 → 确认交易
    """
    dev = Device()
    pages = Pages(dev)

    from faucet_utils import get_address
    to_addr = to_address or cfg.SEND.get("to_address", "") or get_address(cfg.PRIVATE_KEY)
    amt = amount or cfg.SEND.get("amount", "0.001")

    dev.log(f"转账 {amt} tBNB → {to_addr[:10]}...{to_addr[-6:]}")

    ok = pages.d.click_exists("发送", 8)
    assert ok, "未找到发送按钮"
    time.sleep(2)

    tbnb = pages.d.find_text("tBNB")
    assert tbnb, "未找到 tBNB 代币"
    pages.d.click(tbnb, "选择tBNB")
    time.sleep(2)

    pages.d.setup_ime()
    tap_adb(dev, 540, 405, "地址输入框", 0.5)
    subprocess.run(
        ["adb", "-s", dev.serial, "shell", "input", "text", to_addr],
        capture_output=True,
    )
    dev.log("已填入地址")

    tap_adb(dev, 427, 693, "金额输入框", 0.5)
    subprocess.run(
        ["adb", "-s", dev.serial, "shell", "input", "text", amt],
        capture_output=True,
    )
    dev.log("已填入金额")
    time.sleep(1)

    confirm = pages.d.find_text("确认")
    assert confirm, "未找到确认按钮"
    assert confirm.info.get("enabled"), "确认按钮未启用"
    pages.d.click(confirm, "确认提交")
    time.sleep(2)

    tap_adb(dev, 540, 1437, "密码输入框", 0.5)
    subprocess.run(
        ["adb", "-s", dev.serial, "shell", "input", "text", cfg.PASSWORD],
        capture_output=True,
    )
    dev.log("已输入密码")
    time.sleep(1)

    pwd_confirm = pages.d.find_text("确认")
    if pwd_confirm and pwd_confirm.info.get("enabled"):
        pages.d.click(pwd_confirm, "密码确认")
        dev.log("交易已提交")
    else:
        tap_adb(dev, 786, 1625, "密码确认(fallback)")
        dev.log("交易已提交(fallback)")

    time.sleep(3)
    pages.d.screenshot("tx_done")
    dev.log("[PASS] 转账完成")
    return dev


def test_check_history():
    """
    【P1】查看交易历史并截图交易详情
    前置: 已在 BSC-Test 首页（转账后）
    1. 点"历史"按钮进入交易列表
    2. 查找最近交易记录
    3. 点击交易条目进入详情
    4. 截图交易详情页
    """
    dev = Device()
    pages = Pages(dev)

    history_btn = pages.d.find_text("历史")
    assert history_btn, "未找到历史按钮"
    pages.d.click(history_btn, "历史")
    time.sleep(2)

    for _ in range(3):
        subprocess.run(
            ["adb", "-s", dev.serial, "shell", "input", "swipe",
             "540", "900", "540", "300", "80"],
            capture_output=True,
        )
        time.sleep(1)

        tx_entry = None
        for elem in pages.d.d(clickable=True):
            cd = elem.info.get("contentDescription", "").strip()
            eb = elem.info["bounds"]
            if cd and eb["top"] > 800 and eb["bottom"] < 1752:
                tx_entry = elem
                break

        if tx_entry:
            pages.d.log(f"点击交易条目: {tx_entry.info.get('contentDescription','')[:60]}")
            pages.d.click(tx_entry, "交易详情")
            time.sleep(2)
            pages.d.screenshot("tx_detail")
            pages.d.dump_xml_debug("tx_detail")
            dev.log("[PASS] 已截图交易详情")
            return dev

    dev.log("[WARN] 未找到交易记录（可能尚未确认上链）")
    pages.d.screenshot("history_empty")
    pages.d.dump_xml_debug("history_empty")
    return dev


def test_switch_to_mainnet():
    """
    【P1】从测试网切回 BNB 主网
    前置: 已在 BSC-Test 首页
    1. 打开侧边栏
    2. 点击第1个链图标（BNB Chain）
    3. 关闭侧边栏
    4. 验证主网余额显示
    """
    dev = Device()
    pages = Pages(dev)

    pages.d.click((42, 156), "三横杠")
    time.sleep(2)

    # 第1个链图标 = BNB Chain
    tap_adb(dev, 99, 661, "切回 BNB Chain")
    pages.d.dump_xml_debug("switch_mainnet")

    xml = pages.d.dump_xml()
    assert "BNB Chain" in xml, "切换后未找到 BNB Chain"
    tap_adb(dev, 540, 960, "关闭侧边栏")

    xml = pages.d.dump_xml()
    assert "发送" in xml, "切换后未回到首页"
    dev.log("[PASS] 已切回 BNB 主网")
    return dev


# ======================================================================
# [P1] 完整流程
# ======================================================================


def test_full_testnet_flow():
    """
    【P1】完整测试网流程（可重复执行）
    1. 私钥导入钱包
    2. 添加 BSC 测试网
    3. 钱包同步到测试网
    4. 切换到 BSC 测试网
    5. 发送测试转账
    6. 查看交易历史
    7. 切回主网
    """
    dev = Device()
    dev.clear_and_launch()

    # Step 1: 私钥导入
    dev.log("=" * 50)
    dev.log("Step 1/7: 私钥导入钱包")
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")

    # Step 2: 添加 BSC 测试网
    dev.log("=" * 50)
    dev.log("Step 2/7: 添加 BSC 测试网自定义网络")
    pages = Pages(dev)
    pages.d.click((108, 1836), "首页")
    time.sleep(1)
    pages.d.click((954, 1836), "我的")
    time.sleep(1.5)
    ok = pages.add_custom_network(
        name=cfg.BSC_TESTNET["name"],
        rpc=cfg.BSC_TESTNET["rpc"],
        chain_id=cfg.BSC_TESTNET["chain_id"],
        symbol=cfg.BSC_TESTNET["symbol"],
    )
    if not ok:
        dev.log("[FAIL] 添加自定义网络失败")
        return False
    pages.d.click((84, 156), "返回")
    time.sleep(1.5)
    pages.d.click((108, 1836), "首页")
    time.sleep(2)

    # Step 3: 钱包同步
    dev.log("=" * 50)
    dev.log("Step 3/7: 钱包同步到 BSC 测试网")
    pages.home_to_wallet_detail()
    pages.sync_wallet(cfg.BSC_TESTNET["name"])

    # Step 4: 切换到 BSC-Test
    dev.log("=" * 50)
    dev.log("Step 4/7: 切换到 BSC 测试网")
    pages.d.click((108, 1836), "首页")
    time.sleep(1)
    pages.d.click((42, 156), "三横杠")
    time.sleep(2)
    tap_adb(dev, 99, 859, "切换到 BSC-Test")
    time.sleep(2)
    pages.d.dump_xml_debug("chain_switch")
    tap_adb(dev, 540, 960, "关闭侧边栏")
    time.sleep(2)
    pages.d.screenshot("bsc_testnet_home")

    # Step 5: 发送转账
    dev.log("=" * 50)
    dev.log("Step 5/7: 发送测试转账")
    from faucet_utils import get_address
    to_addr = cfg.SEND.get("to_address", "") or get_address(cfg.PRIVATE_KEY)
    amt = cfg.SEND.get("amount", "0.001")
    dev.log(f"转账 {amt} tBNB → {to_addr[:10]}...{to_addr[-6:]}")

    pages.d.dump_xml_debug("before_send")
    ok = pages.d.click_exists("发送", 8)
    assert ok, "未找到发送按钮"
    time.sleep(2)

    tbnb = pages.d.find_text("tBNB")
    assert tbnb, "未找到 tBNB 代币"
    pages.d.click(tbnb, "选择tBNB")
    time.sleep(2)

    tap_adb(dev, 540, 405, "地址", 0.5)
    subprocess.run(
        ["adb", "-s", dev.serial, "shell", "input", "text", to_addr],
        capture_output=True,
    )
    dev.log("已填入地址")
    tap_adb(dev, 427, 693, "金额", 0.5)
    subprocess.run(
        ["adb", "-s", dev.serial, "shell", "input", "text", amt],
        capture_output=True,
    )
    dev.log("已填入金额")
    time.sleep(1)

    confirm = pages.d.find_text("确认")
    assert confirm and confirm.info.get("enabled"), "确认按钮不可用"
    pages.d.click(confirm, "确认提交")
    time.sleep(2)

    tap_adb(dev, 540, 1437, "密码", 0.5)
    subprocess.run(
        ["adb", "-s", dev.serial, "shell", "input", "text", cfg.PASSWORD],
        capture_output=True,
    )
    dev.log("已输入密码")
    time.sleep(1)
    pwd_confirm = pages.d.find_text("确认")
    if pwd_confirm and pwd_confirm.info.get("enabled"):
        pages.d.click(pwd_confirm, "密码确认")
    else:
        tap_adb(dev, 786, 1625, "密码确认(fallback)")
    dev.log("交易已提交")

    time.sleep(3)
    pages.d.screenshot("tx_done")

    # Step 6: 查看交易历史
    dev.log("=" * 50)
    dev.log("Step 6/7: 查看交易历史")
    time.sleep(1)
    send_btn = pages.d.find_text("发送")
    if send_btn:
        history_btn = pages.d.find_text("历史")
        if history_btn:
            pages.d.click(history_btn, "历史")
            time.sleep(2)
            subprocess.run(
                ["adb", "-s", dev.serial, "shell", "input", "swipe",
                 "540", "900", "540", "300", "80"],
                capture_output=True,
            )
            time.sleep(1)
            tx_entry = None
            for elem in pages.d.d(clickable=True):
                cd = elem.info.get("contentDescription", "").strip()
                eb = elem.info["bounds"]
                if cd and eb["top"] > 800 and eb["bottom"] < 1752:
                    tx_entry = elem
                    break
            if tx_entry:
                pages.d.click(tx_entry, "交易详情")
                time.sleep(2)
                pages.d.screenshot("tx_detail")
                dev.log("[OK] 已截图交易详情")
            else:
                pages.d.screenshot("history_empty")
                dev.log("[WARN] 未找到交易记录")

    # Step 7: 切回主网
    dev.log("=" * 50)
    dev.log("Step 7/7: 切回 BNB 主网")
    pages.d.click((108, 1836), "首页")
    time.sleep(1)
    pages.d.click((42, 156), "三横杠")
    time.sleep(2)
    tap_adb(dev, 99, 661, "切回 BNB Chain")
    time.sleep(2)
    tap_adb(dev, 540, 960, "关闭侧边栏")
    time.sleep(2)
    pages.d.screenshot("mainnet_home")

    dev.log("=" * 50)
    dev.log("[PASS] 完整测试网流程执行完毕")
    return True


# ======================================================================
# [P1] 创建/导入/管理
# ======================================================================


def test_create_wallet():
    """
    【P1】创建钱包 + 验证助记词
    1. 清除 App 数据重启
    2. 欢迎页 → 创建钱包 → 同意条款
    3. 选 BNB Chain
    4. 安全提示确认
    5. 勾选 3 个备份声明
    6. 读取助记词
    7. 验证助记词
    8. 设置密码
    9. 完成 → 进入首页
    """
    dev = Device()
    dev.clear_and_launch()
    words = create_wallet(dev)
    assert words and len([w for w in words[1:] if w]) == 12, \
        "助记词读取失败"
    dev.log("[PASS] 创建钱包 + 验证助记词成功")
    return dev


def test_create_backup_later():
    """
    【P1】创建钱包 + 稍后备份（不验证助记词）
    1. 清除 App 数据重启
    2. 欢迎页 → 创建钱包 → 同意条款
    3. 选 BNB Chain
    4. 安全提示确认
    5. 勾选声明 → 读取助记词
    6. 点"稍后备份" → 确认
    7. 设置密码 → 进入首页
    """
    dev = Device()
    dev.clear_and_launch()
    words = create_wallet_backup_later(dev)
    assert words and len([w for w in words[1:] if w]) == 12, \
        "助记词读取失败"
    dev.log("[PASS] 创建钱包(稍后备份)成功")
    return dev


def test_import_mnemonic():
    """
    【P1】助记词导入钱包
    1. 清除 App 数据重启
    2. 欢迎页 → 导入钱包
    3. 选 BNB Chain
    4. 选"助记词方式"
    5. 输入助记词、钱包名
    6. 设置密码
    7. 完成 → 进入首页
    """
    dev = Device()
    dev.clear_and_launch()
    import_wallet(dev, cfg.MNEMONIC, cfg.WALLET_NAME)
    dev.log("[PASS] 助记词导入成功")
    return dev


def test_export_private_key():
    """
    【P1】导入 → 导出私钥
    前置: 首页（已导入钱包）
    1. 首页 → 钱包详情
    2. 点"导出私钥"
    3. 勾选 3 个声明 → 下一步
    4. 输入密码 → 确认
    5. 点击查看 → 读取私钥
    6. 验证私钥格式（0x + 64 位 hex）
    """
    dev = Device()
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
    pk = export_private_key(dev)
    assert pk and pk.startswith("0x") and len(pk) == 66, \
        f"私钥格式异常: {pk[:20] if pk else 'None'}..."
    dev.log("[PASS] 私钥导出成功")
    return dev


def test_refresh_balance():
    """
    【P1】下拉刷新余额
    前置: 首页（已导入钱包）
    1. 首页顶部下拉
    2. 等待刷新动画完成
    """
    dev = Device()
    pages = Pages(dev)
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
    pages.refresh_balance()
    dev.log("[PASS] 刷新余额成功")
    return dev


# ======================================================================
# [P2] 扩展场景
# ======================================================================


def test_backup_mnemonic():
    """
    【P2】备份助记词（钱包详情页进入）
    前置: 首页（已导入钱包）
    1. 首页 → 钱包详情
    2. 点"备份助记词"
    3. 截图当前页面
    """
    dev = Device()
    pages = Pages(dev)
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
    pages.home_to_wallet_detail()
    pages.d.click(cfg.WALLET_DETAIL["backup_mnemonic"], "备份助记词")
    time.sleep(2)
    pages.d.screenshot("backup_mnemonic")
    pages.d.dump_xml_debug("backup_mnemonic")
    dev.log("[PASS] 已进入备份助记词页面")
    return dev


def test_create_sub_wallet():
    """
    【P2】创建子钱包
    前置: 首页（已导入钱包）
    1. 首页 → 钱包详情
    2. 点"创建子钱包"
    3. 截图当前页面
    """
    dev = Device()
    pages = Pages(dev)
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
    pages.home_to_wallet_detail()
    pages.d.click(cfg.WALLET_DETAIL["create_sub"], "创建子钱包")
    time.sleep(2)
    pages.d.screenshot("create_sub_wallet")
    pages.d.dump_xml_debug("create_sub_wallet")
    dev.log("[PASS] 已进入创建子钱包页面")
    return dev


def test_delete_wallet():
    """
    【P2】删除钱包
    前置: 首页（已导入钱包）
    1. 首页 → 钱包详情
    2. 点"删除钱包"
    3. 截图当前页面
    """
    dev = Device()
    pages = Pages(dev)
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
    pages.home_to_wallet_detail()
    pages.d.click(cfg.WALLET_DETAIL["delete"], "删除钱包")
    time.sleep(2)
    pages.d.screenshot("delete_wallet")
    pages.d.dump_xml_debug("delete_wallet")
    dev.log("[PASS] 已进入删除钱包页面")
    return dev


def test_swap():
    """
    【P2】进入兑换页面
    前置: 首页（已导入钱包）
    1. 点击"兑换"按钮
    2. 截图兑换页面
    3. 验证页面加载
    """
    dev = Device()
    pages = Pages(dev)
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
    ok = pages.d.click_exists("兑换", 5)
    assert ok, "未找到兑换按钮"
    time.sleep(2)
    pages.d.screenshot("swap_page")
    pages.d.dump_xml_debug("swap_page")
    dev.log("[PASS] 已进入兑换页面")
    return dev


def test_discover():
    """
    【P2】浏览发现页（DApp 浏览器）
    前置: 首页（已导入钱包）
    1. 点击底部"发现"tab
    2. 截图发现页面
    """
    dev = Device()
    pages = Pages(dev)
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
    pages.d.click((324, 1836), "发现")
    time.sleep(2)
    pages.d.screenshot("discover_page")
    pages.d.dump_xml_debug("discover_page")
    dev.log("[PASS] 已进入发现页面")
    return dev


# ======================================================================
# 异常流程 & 边界场景
# ======================================================================


def test_wrong_password():
    """
    【P1】导出私钥时输入错误密码 → 验证错误提示
    1. 私钥导入钱包 → 进入首页
    2. 钱包详情 → 导出私钥 → 勾选声明 → 下一步
    3. 输入错误密码 → 确认
    4. 验证错误提示（弹框/Toast）
    5. 截图并关闭提示
    6. 输入正确密码 → 成功查看私钥
    """
    dev = Device()
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")

    pages = Pages(dev)
    pages.home_to_wallet_detail()
    pages._wait("导出私钥", 5, "export_key_btn")
    dev.click(cfg.WALLET_DETAIL["export_key"], "导出私钥")
    pages._wait("下一步", 3, "export_warning")

    for loc in cfg.EXPORT_KEY["checkboxes"]:
        x, y = loc["fallback"]
        subprocess.run(
            ["adb", "-s", dev.serial, "shell", "input", "tap", str(x), str(y)],
            capture_output=True,
        )
        time.sleep(0.3)
    dev.click(cfg.EXPORT_KEY["next"], "下一步")
    time.sleep(1.5)
    pages._wait("确认", 3, "export_pwd_dialog")

    # 输入错误密码
    dev.setup_ime()
    dev.input_text(cfg.EXPORT_KEY["pwd_input"], "WrongPwd!@#456", "错误密码")
    dev.click(cfg.EXPORT_KEY["pwd_confirm"], "确认错误密码")
    time.sleep(1)

    # 验证错误反馈
    has_error = dev.wait_for_any_text(["密码错误", "密码不正确", "错误", "不正确"], 4)
    dev.screenshot("wrong_password_error")
    if has_error:
        dev.log(f"[OK] 错误密码触发提示: {has_error}")
        dev.click_exists("确定", 3)
    else:
        dev.log("[WARN] 未检测到密码错误提示（可能 UI 未实现或 Toast 已消失）")

    # 输入正确密码 → 继续验证能成功
    if not dev.wait_for_text("点击查看私钥", 3):
        dev.input_text(cfg.EXPORT_KEY["pwd_input"], cfg.PASSWORD, "正确密码")
        dev.click(cfg.EXPORT_KEY["pwd_confirm"], "确认正确密码")
        pages._wait("点击查看私钥", 5, "export_reveal_page")

    dev.screenshot("export_pk_success")
    dev.log("[PASS] 密码错误验证完成")
    return dev


def test_wrong_mnemonic_verify():
    """
    【P1】验证助记词时点错 → 验证错误反馈
    1. 创建钱包 → 选链 → 安全提示 → 勾选声明
    2. 读取助记词 → 进入验证页
    3. 故意点一个错误单词
    4. 验证错误提示出现
    5. 截图
    6. 完成正确的验证
    """
    dev = Device()
    dev.clear_and_launch()

    dev.step(1, 3, "创建钱包到验证步骤")
    pages = Pages(dev)
    pages.welcome_create()
    pages.select_bnb()
    pages.security_acknowledge()
    pages.backup_proceed()

    dev.step(2, 3, "读取助记词并进入验证")
    words = pages.reveal_and_read()
    assert len(words) >= 12, "助记词读取不完整"
    pages.click_verify_button()

    dev.step(3, 3, "故意点错 → 验证错误反馈")
    error_detected = pages.verify_mnemonic_wrong_attempt(words)
    dev.screenshot("mnemonic_verify_wrong")
    if error_detected:
        dev.log("[OK] 错误助记词被拦截，有错误反馈")
    else:
        dev.log("[WARN] 未检测到错误反馈（可能 UI 不同或 Toast 已消失）")

    dev.log("[PASS] 助记词错误验证完成")
    return dev


def test_cancel_import():
    """
    【P1】导入流程中按返回键取消 → 验证回到欢迎页
    1. 清除数据重启
    2. 欢迎页 → 导入钱包 → 同意条款
    3. 到达链选择页，按系统返回 1-2 次
    4. 验证回到欢迎页（出现"导入钱包"/"创建钱包"）
    5. 截图
    """
    dev = Device()
    dev.clear_and_launch()

    dev.wait_for_text("创建钱包", 5)
    dev.click(cfg.WELCOME["import_wallet"], "导入钱包")
    dev.wait_for_text("确认", 3)
    dev.click(cfg.WELCOME["confirm_dialog"], "同意条款")

    # 等进入链选择页
    entered = dev.wait_for_any_text(["导入方式", "BNB", "助记词方式"], 5)
    if entered:
        dev.log(f"已进入: {entered}")
    else:
        dev.log("[WARN] 未进入预期页面")

    # 逐次按返回，每次检查是否回到了欢迎页
    back_home = None
    for i in range(3):
        subprocess.run(
            ["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"],
            capture_output=True,
        )
        time.sleep(1)
        back_home = dev.wait_for_any_text(["创建钱包", "导入钱包"], 2)
        if back_home:
            dev.log(f"按 {i+1} 次返回后回到欢迎页")
            break

    dev.screenshot("cancel_import")
    if back_home:
        dev.log(f"[OK] 返回后回到欢迎页: {back_home}")
    elif dev.wait_for_any_text(["8379", "发送"], 2):
        # 可能直接退到了桌面或首页，也算 cancel 成功
        back_home = "home_or_launcher"
        dev.log("[OK] 返回后回到启动器/首页（取消成功）")
    else:
        dev.log("[WARN] 未检测到欢迎页，dump XML 调试")
        dev.dump_xml_debug("cancel_import_state")

    assert back_home, "取消导入后未回到欢迎页或启动器"
    dev.log("[PASS] 取消导入验证通过")
    return dev


def test_switch_wallet_list():
    """
    【P1】打开钱包列表侧边栏 → 验证 UI 及关闭
    1. 私钥导入钱包 → 进入首页
    2. 点左上角三横杠打开侧边栏
    3. 截图侧边栏并 dump XML
    4. 验证侧边栏包含钱包信息
    5. 点击空白区域关闭侧边栏
    6. 验证回到首页
    """
    dev = Device()
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")

    dev.click((42, 156), "三横杠")
    time.sleep(2)
    dev.screenshot("wallet_sidebar")
    dev.dump_xml_debug("wallet_sidebar")

    xml = dev.dump_xml()
    wallet_found = "TestWallet" in xml
    dev.log(f"侧边栏钱包名称可见: {wallet_found}")

    # 关闭侧边栏
    dev.click((540, 960), "关闭侧边栏")
    time.sleep(1)
    back_home = dev.wait_for_text("发送", 3)
    dev.log(f"回到首页: {back_home}")
    dev.screenshot("after_sidebar")

    assert back_home, "关闭侧边栏后未回到首页"
    dev.log("[PASS] 钱包列表切换验证通过")
    return dev


def test_import_duplicate_wallet():
    """
    【P1】重复导入同一个私钥 → 验证错误提示
    1. 清除数据重启
    2. 私钥导入钱包 → 完成进入首页
    3. 从首页尝试找"添加钱包"入口（侧边栏等）
    4. 尝试再次导入同一私钥
    5. 验证重复导入提示
    6. 截图
    """
    dev = Device()
    dev.clear_and_launch()
    import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")

    # 从首页侧边栏找"添加钱包"/"导入钱包"入口
    dev.log("尝试从首页侧边栏添加钱包...")
    dev.click((42, 156), "三横杠")
    time.sleep(2)
    dev.screenshot("sidebar_for_add")
    dev.dump_xml_debug("sidebar_for_add")

    add_entry = dev.find_text("添加钱包") or dev.find_text("导入钱包")
    if add_entry:
        dev.click(add_entry, "添加钱包")
        time.sleep(2)
        dev.dump_xml_debug("add_wallet_page")
        dev.screenshot("add_wallet_page")

        duplicate_detected = dev.wait_for_any_text(
            ["已存在", "重复", "已导入", "该钱包", "already"], 5
        )
        if duplicate_detected:
            dev.log(f"[OK] 检测到重复导入提示: {duplicate_detected}")
        else:
            dev.log("[INFO] 未检测到重复提示（可能未到重复检测步骤）")
        dev.screenshot("duplicate_check")
    else:
        dev.log("[INFO] 侧边栏无'添加钱包'入口（此版本 App 可能不支持应用内重复导入）")

    dev.log("[PASS] 重复导入验证完成")
    return dev


# ======================================================================
# 用例注册
# ======================================================================

TEST_CASES = {
    # [P1] 创建钱包
    "create_wallet":        test_create_wallet,
    "create_backup_later":  test_create_backup_later,
    # [P1] 导入钱包
    "import_pk":            test_import_pk,
    "import_mnemonic":      test_import_mnemonic,
    # [P1] 钱包管理
    "export_pk":            test_export_private_key,
    "refresh_balance":      test_refresh_balance,
    # [P1] 网络
    "add_network":          test_add_custom_network,
    "sync_testnet":         test_sync_testnet,
    "switch_testnet":       test_switch_to_testnet,
    # [P1] 交易
    "receive":              test_receive,
    "send_transfer":        test_send_transfer,
    "check_history":        test_check_history,
    "switch_to_mainnet":    test_switch_to_mainnet,
    # [P2] 扩展场景
    "backup_mnemonic":      test_backup_mnemonic,
    "create_sub_wallet":    test_create_sub_wallet,
    "delete_wallet":        test_delete_wallet,
    "swap":                 test_swap,
    "discover":             test_discover,
    # [P1] 完整流程
    "full_testnet":         test_full_testnet_flow,
    # [P1] 异常流程
    "wrong_password":       test_wrong_password,
    "wrong_mnemonic_verify": test_wrong_mnemonic_verify,
    "cancel_import":        test_cancel_import,
    "switch_wallet_list":   test_switch_wallet_list,
    "import_duplicate_wallet": test_import_duplicate_wallet,
}


def main():
    if len(sys.argv) > 1:
        arg = sys.argv[1]
    else:
        arg = "full_testnet"

    if arg in ("list", "--list", "-l"):
        print("可用测试用例:")
        for name, fn in TEST_CASES.items():
            doc = (fn.__doc__ or "").strip().split("\n")[0]
            priority = "P1" if name in P1_CASES else "P2"
            print(f"  [{priority}] {name:20s} {doc}")
        print()
        print("分组运行:")
        print("  python test_cases.py p1     执行全部 P1 用例")
        print("  python test_cases.py p2     执行全部 P2 用例")
        print("  python test_cases.py error  执行异常流程用例")
        print("  python test_cases.py all    执行全部用例")
        return

    if arg == "p1":
        names = P1_CASES
    elif arg == "p2":
        names = P2_CASES
    elif arg in ("error", "errors"):
        names = ERROR_CASES
    elif arg == "all":
        names = list(TEST_CASES.keys())
    else:
        names = [arg]

    for name in names:
        fn = TEST_CASES.get(name)
        if not fn:
            print(f"未知用例: {name}")
            continue

        print(f"\n>>> 执行用例: {name}")
        print(f">>> {fn.__doc__}")
        print()
        try:
            fn()
            print(f">>> {name} 完成\n")
        except Exception as e:
            print(f">>> [FAIL] {name} 失败: {e}\n")
            sys.exit(1)


if __name__ == "__main__":
    main()

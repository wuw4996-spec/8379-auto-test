"""调试同步流程：精确查看点击"开始同步"后发生了什么"""
import sys
import subprocess
import time

from device import Device
from pages import Pages
import config as cfg

device = Device(cfg.DEVICE_ID)
pages = Pages(device)
d = device.d

# 先去首页
device.log("=== 回首页 ===")
for _ in range(3):
    subprocess.run(
        ["adb", "-s", device.serial, "shell", "input", "keyevent", "KEYCODE_BACK"],
        capture_output=True,
    )
    time.sleep(0.5)
device.click((108, 1836), "首页")
time.sleep(1.5)

# 去钱包详情
device.log("=== 去钱包详情 ===")
pages.home_to_wallet_detail()

# 点击钱包同步
device.log("=== 点击钱包同步 ===")
device.click(cfg.WALLET_DETAIL["sync"], "钱包同步")
time.sleep(2)
device.dump_xml_debug("sync_page_start")
device.screenshot("sync_page_start")

# 搜索 BSC-Test
device.log("=== 搜索 BSC-Test ===")
subprocess.run(
    ["adb", "-s", device.serial, "shell", "input", "tap", "540", "846"],
    capture_output=True,
)
time.sleep(0.5)
safe = cfg.BSC_TESTNET["name"].replace(" ", "%s")
subprocess.run(
    ["adb", "-s", device.serial, "shell", "input", "text", safe],
    capture_output=True,
)
time.sleep(2)
device.dump_xml_debug("sync_search_result")
device.screenshot("sync_search_result")

# 找 BSC-Test 并点击
net = device.find_text(cfg.BSC_TESTNET["name"])
if net:
    b = net.info["bounds"]
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    subprocess.run(
        ["adb", "-s", device.serial, "shell", "input", "tap", str(cx), str(cy)],
        capture_output=True,
    )
    device.log(f"已点击 BSC-Test 结果 ({cx},{cy})")
    time.sleep(1.5)
    device.dump_xml_debug("after_select_bsc")
    device.screenshot("after_select_bsc")

# 看一下"开始同步"按钮还在不在
sync_btn = d(descriptionContains="开始同步")
if sync_btn.exists():
    info = sync_btn.info
    device.log(f"开始同步按钮: bounds={info.get('bounds')}, enabled={info.get('enabled')}, clickable={info.get('clickable')}")
else:
    device.log("WARN: 开始同步按钮不存在！")

# 点击开始同步
device.log("=== 点击开始同步 ===")
device.click_exists("开始同步", timeout=10)
time.sleep(1)
device.dump_xml_debug("immediately_after_sync")
device.screenshot("immediately_after_sync")

# 等几秒看看
for i in range(5):
    time.sleep(1)
    device.dump_xml_debug(f"after_sync_{i+1}s")
    device.screenshot(f"after_sync_{i+1}s")

    # 检查当前页面内容
    xml = device.dump_xml()
    if "发送" in xml:
        device.log(f"第{i+2}秒: 已回到首页")
    elif "同步" in xml or "同步" in xml.lower():
        device.log(f"第{i+2}秒: 仍在同步页")
    else:
        device.log(f"第{i+2}秒: 其他页面")

# 最后检查钱包列表
device.log("=== 打开钱包列表 ===")
device.click((42, 156), "三横杠")
time.sleep(2)
device.dump_xml_debug("wallet_list_final")
device.screenshot("wallet_list_final")

# 查找 BSC-Test
if device.find_text(cfg.BSC_TESTNET["name"]):
    device.log("SUCCESS: BSC-Test 已出现在钱包列表中！")
else:
    device.log("FAIL: BSC-Test 未出现在钱包列表中")
    # 扫描所有可点击元素
    for e in d.d(clickable=True):
        cd = e.info.get("contentDescription", "").strip()
        if cd:
            device.log(f"  可点击: {cd[:60]}")

device.log("=== 调试完成 ===")

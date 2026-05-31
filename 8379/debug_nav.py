"""调试脚本：查看"我的"页面和网络管理页面的当前状态"""
import sys
import subprocess
import time

from device import Device
import config as cfg

device = Device(cfg.DEVICE_ID)
d = device.d

# 先回到首页
device.click((540, 100), "顶部")
time.sleep(1)

# 点击"我的"tab
device.click((954, 1836), "我的")
time.sleep(2)
device.dump_xml_debug("my_page")
device.log("=== 我的页面 XML dumped ===")

# 找"网络管理"
net_elem = d(descriptionContains="网络管理")
if net_elem.exists():
    info = net_elem.info
    device.log(f"网络管理: bounds={info.get('bounds')}, clickable={info.get('clickable')}")
else:
    device.log("未找到「网络管理」文字")
    # 打印所有可点击的 content-desc
    for elem in d.d(clickable=True):
        cd = elem.info.get("contentDescription", "").strip()
        if cd:
            device.log(f"  可点击: {cd[:50]} at {elem.info.get('bounds')}")
    # 也打印所有可见文本元素
    for elem in d.d():
        cd = elem.info.get("contentDescription", "").strip()
        txt = elem.info.get("text", "").strip()
        if cd or txt:
            b = elem.info.get("bounds")
            device.log(f"  元素: desc='{cd[:40]}' text='{txt[:20]}' bounds={b}")

device.d.screenshot("my_page")
print("调试完成，查看 screenshots/xml_my_page.txt")

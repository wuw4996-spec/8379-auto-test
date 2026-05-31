import subprocess, time, os
from device import Device

dev = Device()
d = dev.d
screenshot_dir = os.path.join(os.path.dirname(__file__), "screenshots")
os.makedirs(screenshot_dir, exist_ok=True)

def dump(tag):
    xml = d.dump_hierarchy()
    with open(os.path.join(screenshot_dir, f"dbg_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(screenshot_dir, f"dbg_{tag}.png"))

# Launch wallet, navigate to home
d.app_start("com.yz8379.wallet")
time.sleep(5)
for _ in range(3):
    if d(descriptionContains="发送").exists(timeout=1):
        break
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)
dump("start")

# =========================================
# APPROACH A: Click "更多" in node management
# =========================================
# Click the network name area in header to open node management
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "126", "156"])
time.sleep(3)
dump("node_mgmt")

# Click "更多" button
xml = d.dump_hierarchy()
for line in xml.split("\n"):
    if "更多" in line:
        print(f"Found 更多: {line.strip()[:200]}")

# Click 更多 at [969,129][1080,183] → center (1024, 156)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1024", "156"])
time.sleep(3)
dump("after_more")
print("\n=== After clicking 更多 ===")
xml2 = d.dump_hierarchy()
for kw in ["BSC", "Test", "网络", "切换", "选择", "添加", "管理"]:
    if kw in xml2:
        for line in xml2.split("\n"):
            if kw in line and ("content-desc" in line or "text=" in line):
                print(f"  {line.strip()[:200]}")

# Click back
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# =========================================
# APPROACH B: Navigate from 我的 -> 网络管理 and click BSC-Test
# =========================================
for _ in range(3):
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(0.5)
    if d(descriptionContains="发送").exists(timeout=1):
        break
dump("back_to_home")

# Go to 我的 tab
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "954", "1836"])
time.sleep(2)
dump("my_page")

# Find and click 网络管理
xml = d.dump_hierarchy()
for line in xml.split("\n"):
    if "网络管理" in line:
        print(f"\nFound 网络管理: {line.strip()[:200]}")

net_mgmt = d(descriptionContains="网络管理")
if net_mgmt.exists():
    b = net_mgmt.info.get("visibleBounds") or net_mgmt.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"Clicking 网络管理 at ({cx}, {cy})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(3)
    dump("net_mgmt_page")

    # Now click on BSC-Test in the list
    bsc_test = d(descriptionContains="BSC-Test")
    if bsc_test.exists():
        b2 = bsc_test.info.get("visibleBounds") or bsc_test.info.get("bounds")
        cx2 = (b2["left"] + b2["right"]) // 2
        cy2 = (b2["top"] + b2["bottom"]) // 2
        print(f"Clicking BSC-Test at ({cx2}, {cy2})")
        subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx2), str(cy2)])
        time.sleep(3)
        dump("bsc_test_detail")
        xml3 = d.dump_hierarchy()
        for kw in ["BSC", "Test", "切换", "导入", "使用", "激活", "详情"]:
            if kw in xml3:
                for line in xml3.split("\n"):
                    if kw in line and ("content-desc" in line or "text=" in line or "class=" in line):
                        print(f"  {line.strip()[:200]}")
    else:
        print("BSC-Test not found in network management list!")
else:
    print("网络管理 not found on 我的 page!")

print("\nDone")

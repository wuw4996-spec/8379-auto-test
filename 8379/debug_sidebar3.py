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

# Launch wallet
d.app_start("com.yz8379.wallet")
time.sleep(4)

# Navigate to home
for _ in range(3):
    if d(descriptionContains="发送").exists(timeout=1):
        break
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)

dump("home_before")

# Approach 1: Click the network name area in the header (right of hamburger menu)
# The header has [0,72][83,240] hamburger, and [83,72][168,240] network selector
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "126", "156"])  # center of [83,168]x[72,240]
time.sleep(3)
dump("network_selector")
print("=== After clicking network selector (126,156) ===")

# Check what appeared
xml = d.dump_hierarchy()
for kw in ["BSC", "Test", "网络", "选择", "BNB", "Chain"]:
    if kw in xml:
        lines = [l for l in xml.split("\n") if kw in l]
        for l in lines[:5]:
            print(f"  {l.strip()[:200]}")

# Close/tap outside
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1000", "500"])
time.sleep(1)

# Approach 2: Try clicking the network management button or going to 我的 page
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "954", "1836"])  # 我的 tab
time.sleep(2)
dump("my_page")
print("\n=== My page ===")

# Look for 网络管理
xml2 = d.dump_hierarchy()
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "1809"])
time.sleep(2)
dump("net_mgmt")
print("\n=== Network management page ===")
xml3 = d.dump_hierarchy()
for kw in ["BSC", "Test", "网络管理"]:
    if kw in xml3:
        lines = [l for l in xml3.split("\n") if kw in l]
        for l in lines[:5]:
            print(f"  {l.strip()[:200]}")

# Click on BSC-Test in the list
if "BSC-Test" in xml3:
    elem = d(descriptionContains="BSC-Test")
    if elem.exists():
        b = elem.info.get("visibleBounds") or elem.info.get("bounds")
        if b:
            cx = (b["left"] + b["right"]) // 2
            cy = (b["top"] + b["bottom"]) // 2
            subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
            time.sleep(3)
            dump("after_bsc_test_click")
            print(f"\n=== After clicking BSC-Test at ({cx},{cy}) ===")
            xml4 = d.dump_hierarchy()
            for kw in ["BSC", "Test", "切换", "导入", "详情", "网"]:
                if kw in xml4:
                    lines = [l for l in xml4.split("\n") if kw in l]
                    for l in lines[:5]:
                        print(f"  {l.strip()[:200]}")
                    break

# Go back to home
for _ in range(6):
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(0.5)
    if d(descriptionContains="发送").exists(timeout=1):
        break

# Open sidebar again to check if BSC-Test is there
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "42", "156"])
time.sleep(3)
dump("sidebar_after_bsc_click")
xml5 = d.dump_hierarchy()
if "BSC-Test" in xml5:
    print("\n>>> BSC-Test now visible in sidebar!")
else:
    print("\n>>> BSC-Test STILL not in sidebar")

print("\nDone")

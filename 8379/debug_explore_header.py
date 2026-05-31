import subprocess, time, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))

from device import Device
import config as cfg

dev = Device()
d = dev.d
sd = os.path.join(os.path.dirname(__file__), "screenshots")

def dump(tag):
    xml = d.dump_hierarchy()
    with open(os.path.join(sd, f"nav_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"nav_{tag}.png"))

# Launch app and wait for home
d.app_start("com.yz8379.wallet")
time.sleep(5)
for _ in range(5):
    xml = d.dump_hierarchy()
    if "发送" in xml:
        break
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)

dump("home")

# Test 1: Click the left NAF icon (hamburger area at 42, 156)
print("\n=== Test 1: Click (42, 156) - hamburger ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "42", "156"])
time.sleep(2)
dump("tap_hamburger")
xml = d.dump_hierarchy()
print("钱包列表:", "钱包列表" in xml)
if "BSC-Test" in xml:
    print("BSC-Test found in sidebar!")
else:
    print("BSC-Test NOT in sidebar")
# Close sidebar by pressing back
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Test 2: Click the right NAF icon (more button at 1000, 156)
print("\n=== Test 2: Click (1000, 156) - right NAF icon ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1000", "156"])
time.sleep(2)
dump("tap_right_icon")
xml = d.dump_hierarchy()
for kw in ["节点设置", "节点管理", "设置", "切换", "网络", "BSC", "更多"]:
    if kw in xml:
        print(f"  Found: {kw}")
# Close any dialog
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Test 3: Click the second left NAF (between hamburger and center, 126, 156)
print("\n=== Test 3: Click (126, 156) - network name area ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "126", "156"])
time.sleep(2)
dump("tap_network_area")
xml = d.dump_hierarchy()
for kw in ["节点管理", "节点设置", "BSC", "网络"]:
    if kw in xml:
        print(f"  Found: {kw}")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Test 4: Click the second right NAF icon (880, 156)
print("\n=== Test 4: Click (880, 156) ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "880", "156"])
time.sleep(2)
dump("tap_second_right")
xml = d.dump_hierarchy()
for kw in ["节点设置", "节点管理", "设置", "切换", "网络", "BSC", "更多", "扫描", "扫一扫"]:
    if kw in xml:
        print(f"  Found: {kw}")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Test 5: From home, try bottom tabs - "我的" tab at (950, 1836)
print("\n=== Test 5: Go to 我的 tab ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "950", "1836"])
time.sleep(2)
dump("my_tab")
xml = d.dump_hierarchy()
for kw in ["网络管理", "设置", "系统设置", "钱包管理"]:
    if kw in xml:
        print(f"  Found: {kw}")
        line = [l for l in xml.split("\n") if kw in l and 'content-desc=' in l]
        if line:
            print(f"  Line: {line[0].strip()[:200]}")

# Test 6: Click on the 网络管理 entry
wm = d(descriptionContains="网络管理")
if wm.exists():
    b = wm.info.get("visibleBounds") or wm.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"Clicking 网络管理 at ({cx}, {cy})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(2)
    dump("net_mgmt_from_my")
    xml = d.dump_hierarchy()
    # Check if there's a way to activate/switch
    for kw in ["使用", "切换", "激活", "启用", "BSC-Test"]:
        if kw in xml:
            print(f"  Found: {kw}")

print("\n=== Done ===")

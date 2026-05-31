import subprocess, time, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))

from device import Device
import config as cfg

dev = Device()
sd = os.path.join(os.path.dirname(__file__), "screenshots")

def dump(tag):
    xml = dev.d.dump_hierarchy()
    if xml:
        with open(os.path.join(sd, f"sc_{tag}.txt"), "w", encoding="utf-8") as f:
            f.write(xml)
    dev.d.screenshot(os.path.join(sd, f"sc_{tag}.png"))
    return xml

# Close sidebar first
print("Close sidebar...")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "960"])
time.sleep(1)

# Go to 我的 → 网络管理
print("Navigate to 我的...")
dev.click((954, 1836), "我的")
time.sleep(1.5)
print("Click 网络管理...")
dev.click_exists("网络管理", 5)
time.sleep(1.5)
xml = dump("net_mgmt")
print("BSC-Test in list:", "BSC-Test" in xml)

# Try 1: Click center of BSC-Test row
print("\nTry 1: Click center of BSC-Test row")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "347"])
time.sleep(2)
xml = dump("tap_center")
print("Header title:", end="")
for line in xml.split("\n"):
    if 'content-desc=' in line and ('网络管理' in line or '自定义' in line or 'BSC-Test' in line):
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 60:
                print(f" '{v}'")
print("发送 on page:", "发送" in xml)

# Back
for _ in range(3):
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(0.5)

# Try 2: Click left icon area
print("\nTry 2: Click left icon of BSC-Test row")
dev.click((954, 1836), "我的")
time.sleep(1.5)
dev.click_exists("网络管理", 5)
time.sleep(1)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "125", "329"])
time.sleep(2)
xml = dump("tap_left_icon")
print("发送 on page:", "发送" in xml)
for line in xml.split("\n"):
    if 'content-desc=' in line:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 60:
                print(f"  '{v}'")

# Back to home
for _ in range(5):
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(0.5)

# Try 3: Chain icons in sidebar
print("\nTry 3: Click chain icons in sidebar")
dev.click((42, 156), "hamburger")
time.sleep(2)
for i, y in enumerate([661, 859, 1057]):
    print(f"  Chain icon {i+1} at (99, {y})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "99", str(y)])
    time.sleep(2)
    xml = dump(f"chain_{i+1}")
    for line in xml.split("\n"):
        if 'content-desc=' in line:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip() and len(v) < 60 and ("BNB" in v or "Test" in v or "tBNB" in v or "BSC" in v):
                    print(f"    '{v}'")

print("\n=== Done ===")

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
    if xml:
        with open(os.path.join(sd, f"sw_{tag}.txt"), "w", encoding="utf-8") as f:
            f.write(xml)
    d.screenshot(os.path.join(sd, f"sw_{tag}.png"))
    return xml

print("=== Exploration: How to switch to BSC-Test ===")

# First, let's check if we're on home page
xml = dump("start")
print("发送 on page:", "发送" in xml)
print("BNB Chain on page:", "BNB Chain" in xml)

# Approach 1: Click the header network icon at (125, 156)
print("\n--- Approach 1: Tap header network icon ---")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "125", "156"])
time.sleep(2)
xml = dump("tap_header_icon")
print("Any dialog/selector opened:", "BSC-Test" in xml or "网络" in xml or "切换" in xml)

# Check content-descs in the result
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 300:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 60:
                print(f"  content-desc: {v}")

# Close any dialog by tapping outside
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "100"])
time.sleep(1)

# Approach 2: Navigate to 我的 → 网络管理 → click BSC-Test
print("\n--- Approach 2: My → Network Management → BSC-Test ---")
d.click((954, 1836), "我的")
time.sleep(1.5)

# Find and click 网络管理
net_mgmt = d(descriptionContains="网络管理")
if net_mgmt.exists(timeout=3):
    b = net_mgmt.info.get("visibleBounds") or net_mgmt.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"网络管理 at ({cx}, {cy})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(2)
    dump("network_list")

    # Click on BSC-Test in the list
    bsc_test = d(descriptionContains="BSC-Test")
    if bsc_test.exists(timeout=3):
        b2 = bsc_test.info.get("visibleBounds") or bsc_test.info.get("bounds")
        cx2 = (b2["left"] + b2["right"]) // 2
        cy2 = (b2["top"] + b2["bottom"]) // 2
        print(f"BSC-Test at ({cx2}, {cy2})")
        subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx2), str(cy2)])
        time.sleep(2)
        xml = dump("after_bsc_click")

        # Check what happened
        print("\nBSC-Test still on page:", "BSC-Test" in xml)
        print("发送 on page:", "发送" in xml)
        print("tBNB on page:", "tBNB" in xml)

        for line in xml.split("\n"):
            if 'content-desc=' in line and len(line) < 300:
                c1 = line.split('content-desc="')
                if len(c1) > 1:
                    v = c1[1].split('"')[0]
                    if v.strip() and len(v) < 60:
                        print(f"  content-desc: {v}")

        # Navigate back to home
        # Try back
        for _ in range(3):
            subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
            time.sleep(1)
            if d(descriptionContains="发送").exists(timeout=1):
                dump("back_home")
                print("\nBack home!")
                break
    else:
        print("BSC-Test not found in network list!")

# Approach 3: Try tapping the wallet name area (network might be in header)
print("\n--- Approach 3: Tap wallet name area ---")
d.click((108, 1836), "首页")
time.sleep(2)

# Tap near the wallet name TestWallet to see if network selector opens
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "200", "270"])
time.sleep(2)
dump("tap_wallet_area")

print("\n=== Done ===")

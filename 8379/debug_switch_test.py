import subprocess, time, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))

from device import Device
from pages import Pages
import config as cfg

dev = Device()
d = dev.d
sd = os.path.join(os.path.dirname(__file__), "screenshots")

def dump(tag):
    xml = d.dump_hierarchy()
    with open(os.path.join(sd, f"sw_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"sw_{tag}.png"))

# ======= SETUP =======
print("=== SETUP ===")
dev.clear_and_launch()
from flows import import_wallet_by_private_key
import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
time.sleep(2)
pages = Pages(dev)
pages.d.click((108, 1836), "home")
time.sleep(1)
pages.d.click((954, 1836), "my")
time.sleep(1.5)
ok = pages.add_custom_network(
    name=cfg.BSC_TESTNET["name"],
    rpc=cfg.BSC_TESTNET["rpc"],
    chain_id=cfg.BSC_TESTNET["chain_id"],
    symbol=cfg.BSC_TESTNET["symbol"],
)
pages.d.click((84, 156), "back")
time.sleep(1.5)

# Stay on 我的 page to test something
print("\n=== Part 1: Explore 我的 for network switch ===")
dump("my_page")
xml = d.dump_hierarchy()
print("Content-desc items on 我的 page:")
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 300:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip():
                print(f"  {v[:100]}")

# Go home
pages.d.click((108, 1836), "home tab")
time.sleep(2)

# ======= TEST: Navigate to BSC-Test via Node Management, then use tab bar =======
print("\n=== Part 2: Navigate to BSC-Test Node Management then use HOME tab ===")

# Step 1: Click network area to open Node Management
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "126", "156"])
time.sleep(2)
dump("nm_bnb")

# Step 2: Click "更多" to open Node Settings
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1024", "156"])
time.sleep(2)
dump("ns_all")

# Step 3: Find and click BSC-Test
bst = d(descriptionContains="BSC-Test")
if bst.exists(timeout=3):
    b = bst.info.get("visibleBounds") or bst.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"Clicking BSC-Test at ({cx}, {cy})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(2)
    dump("nm_bsc")

    # Now we're on Node Management for BSC-Test
    xml = d.dump_hierarchy()
    print("On Node Management for BSC-Test")
    for kw in ["节点管理", "BSC", "testnet"]:
        for line in xml.split("\n"):
            if kw.lower() in line.lower() and 'content-desc=' in line:
                c1 = line.split('content-desc="')
                if len(c1) > 1:
                    v = c1[1].split('"')[0]
                    if v.strip():
                        print(f"  {v[:100]}")

    # Step 4: Click the "首页" tab at bottom
    # Tab bar: 首页 at [0,1752][216,1920], center at (108, 1836)
    print("\nClicking 首页 tab to go to home page...")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "108", "1836"])
    time.sleep(3)
    dump("home_via_tab")

    xml = d.dump_hierarchy()
    print("After home tab click:")
    print("  '发送':", "发送" in xml)
    print("  'TestWallet':", "TestWallet" in xml)
    print("  'BSC-Test':", "BSC-Test" in xml)
    print("  'BNB Chain':", "BNB" in xml)

    # Check balance - if it's 0 or different, we might be on BSC-Test
    for line in xml.split("\n"):
        if '$' in line and 'content-desc' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  Balance info: {v[:100]}")

# ======= Part 3: Try clicking right-side NAF icons on home page =======
print("\n=== Part 3: Click right NAF icons on home ===")

# Click NAF [925,108][1080,204] far right
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1002", "156"])
time.sleep(2)
dump("tap_far_right")
xml = d.dump_hierarchy()
for kw in ["节点", "设置", "切换", "网络", "扫描", "二维码", "更多"]:
    if kw in xml:
        for line in xml.split("\n"):
            if kw in line and 'content-desc=' in line and len(line) < 300:
                c1 = line.split('content-desc="')
                if len(c1) > 1:
                    v = c1[1].split('"')[0]
                    if v.strip():
                        print(f"  Found '{kw}': {v[:100]}")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Click NAF [829,108][925,204]
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "877", "156"])
time.sleep(2)
dump("tap_mid_right")
xml = d.dump_hierarchy()
for kw in ["节点", "设置", "切换", "网络", "扫描", "二维码", "更多"]:
    if kw in xml:
        for line in xml.split("\n"):
            if kw in line and 'content-desc=' in line and len(line) < 300:
                c1 = line.split('content-desc="')
                if len(c1) > 1:
                    v = c1[1].split('"')[0]
                    if v.strip():
                        print(f"  Found '{kw}': {v[:100]}")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

print("\n=== Done ===")

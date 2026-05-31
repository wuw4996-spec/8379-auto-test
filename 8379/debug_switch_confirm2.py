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
    with open(os.path.join(sd, f"sc_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"sc_{tag}.png"))

def tap(x, y, desc="", wait=1.5):
    print(f"Tap ({x},{y}) {desc}")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(x), str(y)])
    time.sleep(wait)

def click_desc(keyword, timeout=5):
    """Find element by descriptionContains and tap it"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        elem = d(descriptionContains=keyword)
        if elem.exists():
            info = elem.info
            if info.get("enabled", False):
                b = info.get("visibleBounds") or info.get("bounds")
                cx = (b["left"] + b["right"]) // 2
                cy = (b["top"] + b["bottom"]) // 2
                print(f"  Click '{keyword}' at ({cx}, {cy})")
                subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
                return True
        time.sleep(0.3)
    return False

# === SETUP ===
print("=== SETUP ===")
dev.clear_and_launch()
from flows import import_wallet_by_private_key
import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
time.sleep(2)

# Navigate to 我的 page
tap(108, 1836, "home", 1)
tap(954, 1836, "my tab", 1.5)

# Click 网络管理
click_desc("网络管理", 5)
time.sleep(2)

# Click 添加自定义网络
click_desc("添加自定义网络", 5)
time.sleep(2)
dump("form_initial")

# Fill form
print("\nFilling form...")
dev.setup_ime()
dev.input_text_adb((540, 553), cfg.BSC_TESTNET["name"])
dev.input_text_adb((540, 878), cfg.BSC_TESTNET["rpc"])
dev.input_text_adb((540, 1204), cfg.BSC_TESTNET["chain_id"])
dev.input_text_adb((540, 1531), cfg.BSC_TESTNET["symbol"])

# CLOSE KEYBOARD first, then find save button
print("\nClosing keyboard...")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Now find save button dynamically
print("Finding save button...")
if click_desc("保存", 8):
    print("Save clicked!")
    time.sleep(2)
    dump("after_save")
else:
    print("Save button not found!")
    dump("save_fail")
    sys.exit(1)

# Check what page we're on
xml = d.dump_hierarchy()
print("\nAfter save page:", "自定义网络" in xml, "添加自定义网络" in xml, "BSC-Test" in xml)

# Navigate home: back to 我的, then home tab
tap(84, 156, "back from net list", 1.5)
tap(108, 1836, "home tab", 2)
dump("home_ready")

# === NAVIGATE TO BSC-TEST NODE MANAGEMENT ===
print("\n=== Navigate to BSC-Test Node Management ===")
tap(126, 156, "open node mgmt", 2)
dump("node_mgmt")

tap(1024, 156, "more button", 2)
dump("node_settings")

bst = d(descriptionContains="BSC-Test")
if bst.exists(timeout=3):
    b = bst.info.get("visibleBounds") or bst.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"BSC-Test at ({cx}, {cy})")
    tap(cx, cy, "click BSC-Test", 2)
    dump("bsc_nm")
else:
    print("BSC-Test NOT in Node Settings!")
    xml = d.dump_hierarchy()
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 250:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  desc: {v[:80]}")
    sys.exit(1)

# === CLICK RPC NODE TO GET SWITCH DIALOG ===
print("\n=== Clicking RPC node ===")
tap(540, 656, "click RPC node", 2)
dump("switch_dialog")

xml = d.dump_hierarchy()
if "确认切换该节点" in xml:
    print("*** SWITCH DIALOG FOUND! ***")
    # Click 确认
    click_desc("确认", 3)
    time.sleep(3)
    dump("after_switch")

    xml = d.dump_hierarchy()
    print("\n=== After switch ===")
    print("  确认切换:", "确认切换该节点" in xml)
    print("  '发送':", "发送" in xml)
    for kw in ["TestWallet", "BSC", "BNB", "tBNB"]:
        print(f"  '{kw}':", kw in xml)

    # Try going to home
    print("\nNavigating to home...")
    tap(108, 1836, "home tab", 2)
    dump("home_switched")

    xml = d.dump_hierarchy()
    print("\n=== Home page after switch ===")
    print("  '发送':", "发送" in xml)
    for kw in ["TestWallet", "BSC", "BNB", "tBNB", "BSC-Test"]:
        print(f"  '{kw}':", kw in xml)
    # Check balance content
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip() and ('$' in v or 'tBNB' in v or 'BSC' in v or '0' in v):
                    print(f"  balance: {v[:100]}")
else:
    print("Switch dialog NOT found!")
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 200:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  desc: {v[:80]}")

print("\n=== Done ===")

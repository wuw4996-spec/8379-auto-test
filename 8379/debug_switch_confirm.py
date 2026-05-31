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
    with open(os.path.join(sd, f"sw_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"sw_{tag}.png"))

def tap(x, y, desc="", wait=1.5):
    print(f"Tap ({x},{y}) {desc}")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(x), str(y)])
    time.sleep(wait)

# Fast setup: import wallet + add BSC-Test
from flows import import_wallet_by_private_key

print("=== SETUP ===")
dev.clear_and_launch()
import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
time.sleep(2)

# Go to 我的 → 网络管理 → 添加自定义网络
tap(954, 1836, "my tab", 1.5)
tap(665, 858, "网络管理", 2)
tap(540, 1809, "添加自定义网络", 2)

# Fill form
print("Filling custom network form...")
dev.setup_ime()
dev.input_text_adb((540, 553), cfg.BSC_TESTNET["name"])
dev.input_text_adb((540, 878), cfg.BSC_TESTNET["rpc"])
dev.input_text_adb((540, 1204), cfg.BSC_TESTNET["chain_id"])
dev.input_text_adb((540, 1531), cfg.BSC_TESTNET["symbol"])

# Click Save (bottom full-width button)
tap(540, 1809, "save", 2)

# Now go home: we should be on network list page
# Back to 我的 page
tap(84, 156, "back from network mgmt", 1.5)
# Click home tab
tap(108, 1836, "home tab", 2)
dump("home_after_setup")

# === NOW test the switch dialog ===
# Navigate: home header → Node Management → 更多 → BSC-Test → RPC → 确认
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
    print(f"BSC-Test at ({cx}, {cy}), bounds={b}")
    tap(cx, cy, "click BSC-Test", 2)
    dump("bsc_node_mgmt")
else:
    print("BSC-Test NOT in Node Settings!")
    # Check what's on the page
    xml = d.dump_hierarchy()
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  desc: {v[:80]}")
    sys.exit(1)

# Click RPC node item
print("\n=== Clicking RPC node to trigger switch dialog ===")
tap(540, 656, "click RPC node", 2)
dump("switch_dialog")

xml = d.dump_hierarchy()
if "确认切换该节点" in xml:
    print("*** SWITCH DIALOG APPEARED! Clicking Confirm... ***")
    tap(751, 1114, "confirm switch", 3)
    dump("after_switch_confirm")

    xml = d.dump_hierarchy()
    print("\n=== After switch confirm ===")
    print("  '发送':", "发送" in xml)
    for kw in ["BSC", "BNB", "tBNB", "Test", "testnet", "BSC-Test"]:
        if kw in xml:
            print(f"  Contains '{kw}': True")

    # Try to go home
    print("\nTrying to go home...")
    tap(108, 1836, "home tab", 2)
    dump("home_after_switch")

    xml = d.dump_hierarchy()
    print("\n=== Home page after switch ===")
    print("  '发送':", "发送" in xml)
    for kw in ["BSC", "BNB", "tBNB", "Test", "TestWallet", "BSC-Test"]:
        if kw in xml:
            print(f"  Contains '{kw}': True")

    # Check balance
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip() and ('$' in v or 'tBNB' in v or 'BSC' in v or '节点' in v):
                    print(f"  Interesting: {v[:100]}")
else:
    print("FAIL: Switch dialog did NOT appear!")
    # Check what's on the page
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 200:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  desc: {v[:80]}")

print("\n=== Done ===")

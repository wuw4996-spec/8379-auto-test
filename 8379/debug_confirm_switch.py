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
    with open(os.path.join(sd, f"cs_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"cs_{tag}.png"))

print("=== SETUP: Import wallet + add BSC-Test ===")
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
print(f"add_custom_network: {ok}")
# Go back to home page first
pages.d.click((108, 1836), "home tab")
time.sleep(2)
pages.home_to_wallet_detail()
time.sleep(1)
pages.sync_wallet("BSC-Test")
time.sleep(2)

# Verify we're on home page
xml = d.dump_hierarchy()
print("On home:", "发送" in xml, "TestWallet" in xml)

# === STEP: Navigate to BSC-Test Node Management ===
print("\n=== Navigate to BSC-Test Node Management ===")
d.click(126, 156)
time.sleep(2)
d.click(1024, 156)
time.sleep(2)

bst = d(descriptionContains="BSC-Test")
if bst.exists(timeout=3):
    b = bst.info.get("visibleBounds") or bst.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"BSC-Test at ({cx}, {cy})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(2)
    dump("before_rpc_click")
else:
    print("BSC-Test not found!")
    sys.exit(1)

# === STEP: Click the RPC node item ===
print("\n=== Click RPC node ===")
# The RPC node item: bounds [35,557][1045,755], center at (540, 656)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "656"])
time.sleep(2)
dump("switch_dialog")

# Verify dialog appeared
xml = d.dump_hierarchy()
if "确认切换该节点" in xml:
    print("SWITCH DIALOG APPEARED! Clicking Confirm...")
    # Click "确认" at center: bounds [564,1042][939,1186], center at (751, 1114)
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "751", "1114"])
    time.sleep(3)
    dump("after_confirm")

    xml = d.dump_hierarchy()
    print("\n=== After confirm ===")
    print("  '发送':", "发送" in xml)
    print("  'TestWallet':", "TestWallet" in xml)
    print("  'BSC-Test':", "BSC-Test" in xml)

    # Check for chain-specific info
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip() and ('test' in v.lower() or 'bsc' in v.lower() or 'bnb' in v.lower() or 'tBNB' in v or '$' in v):
                    print(f"  Found: {v[:100]}")

    # Check if balance section mentions tBNB or BNB
    if "tBNB" in xml:
        print("  *** tBNB balance found - ON BSC-TEST! ***")
    elif "BNB" in xml:
        print("  BNB text found (might still be on BNB Chain)")
else:
    print("FAIL: Switch dialog did NOT appear")
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 200:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  desc: {v[:80]}")

print("\n=== Done ===")

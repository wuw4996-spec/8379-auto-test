import subprocess, time, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))

from device import Device
from pages import Pages
from flows import import_wallet_by_private_key, add_bsc_testnet
import config as cfg

dev = Device()
d = dev.d
sd = os.path.join(os.path.dirname(__file__), "screenshots")

def c(x, y, desc=""):
    """Use Device.click (supports tuples)"""
    dev.click((x, y), desc)
    time.sleep(0.5)

def dump(tag):
    xml = d.dump_hierarchy()
    with open(os.path.join(sd, f"ns_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    try:
        d.screenshot(os.path.join(sd, f"ns_{tag}.png"))
    except:
        pass
    return xml

def tap(x, y, desc="", wait=1.5):
    print(f"  Tap ({x},{y}) {desc}")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(x), str(y)])
    time.sleep(wait)

# ==== Step 1: Setup - import PK + add BSC-Test + sync ====
print("=== Step 1: Import PK ===")
dev.clear_and_launch()
import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")

print("\n=== Step 2: Add BSC-Test ===")
pages = Pages(dev)
dev.click((108, 1836), "首页")
time.sleep(1)
dev.click((954, 1836), "我的")
time.sleep(1.5)
ok = pages.add_custom_network(
    name=cfg.BSC_TESTNET["name"],
    rpc=cfg.BSC_TESTNET["rpc"],
    chain_id=cfg.BSC_TESTNET["chain_id"],
    symbol=cfg.BSC_TESTNET["symbol"],
)
dev.click((84, 156), "返回")
time.sleep(1.5)
dev.click((108, 1836), "首页")
time.sleep(2)

print("\n=== Step 3: Sync to BSC-Test ===")
pages.home_to_wallet_detail()
pages.sync_wallet(cfg.BSC_TESTNET["name"])

# ==== Step 4: Back at home - analyze structure ====
print("\n=== Step 4: Analyze home page ===")
xml = dump("home_after_sync")
lines = xml.split("\n")
cd_items = []
for line in lines:
    if 'content-desc=' in line:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 120:
                b = line.split('bounds="')[1].split('"')[0]
                cd_items.append((v, b))

print("All content-desc items:")
for v, b in cd_items:
    print(f"  '{v}' bounds={b}")

print("\nNetwork-related:")
for line in lines:
    if 'content-desc=' in line:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if any(k in v for k in ["BNB", "BSC", "Test", "tBNB", "网络", "Chain", "chain", "发送", "历史"]):
                b = line.split('bounds="')[1].split('"')[0]
                print(f"  '{v}' bounds={b}")

print("\n'发送':", "发送" in xml)
print("'BNB Chain':", "BNB Chain" in xml)
print("'BSC-Test':", "BSC-Test" in xml)
print("'tBNB':", "tBNB" in xml)

# ==== Step 5: Try header network name tap ====
print("\n=== Step 5: Tap network name area in header ===")
# Look for network indicator in header area [0,0][1080,240]
# Tap near center-top where network name usually appears
tap(540, 156, "header network area", 2)
xml2 = dump("after_tap_header")

print("BSC-Test after tap:", "BSC-Test" in xml2)
print("tBNB after tap:", "tBNB" in xml2)
print("BNB Chain after tap:", "BNB Chain" in xml2)

for line in xml2.split("\n"):
    if 'content-desc=' in line:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 100:
                b = line.split('bounds="')[1].split('"')[0]
                print(f"  '{v[:60]}' bounds={b}")

# ==== Step 6: Try the hamburger + sidebar chain icons ====
print("\n=== Step 6: Sidebar chain icons ===")
# Press back to dismiss any dialog
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Open sidebar
tap(42, 156, "hamburger", 2)
xml3 = dump("sidebar_open")

# Check if BSC-Test is now in sidebar
print("BSC-Test in sidebar:", "BSC-Test" in xml3)
print("BNB Chain in sidebar:", "BNB Chain" in xml3)

# Look for chain list in sidebar
print("\nSidebar content-desc items:")
for line in xml3.split("\n"):
    if 'content-desc=' in line:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 100:
                b = line.split('bounds="')[1].split('"')[0]
                print(f"  '{v[:60]}' bounds={b}")

# Try tapping each chain icon on the left
for i, y in enumerate([661, 859, 1057]):
    print(f"\n  Chain icon {i+1} at (99, {y})")
    tap(99, y, f"chain icon {i+1}", 2)
    xml4 = dump(f"after_chain_{i+1}")
    print(f"  BSC-Test: {'BSC-Test' in xml4}")
    print(f"  tBNB: {'tBNB' in xml4}")
    for line in xml4.split("\n"):
        if 'content-desc=' in line:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip() and len(v) < 100 and any(k in v for k in ["tBNB", "BSC", "Test", "BNB", "发送", "0x"]):
                    print(f"    '{v[:60]}'")
    # Go back to sidebar
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)
    tap(42, 156, "hamburger", 1.5)

# ==== Step 7: Try wallet detail → manage networks ====
print("\n=== Step 7: Wallet detail → network options ===")
# Close sidebar
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "960"])
time.sleep(1)

# Go to wallet detail
tap(540, 156, "wallet name in header", 1.5)
# Check if we're on wallet detail
xml5 = dump("wallet_detail_view")
print("导出私钥 in page:", "导出私钥" in xml5)
print("钱包同步 in page:", "钱包同步" in xml5)

if "导出私钥" in xml5:
    # Look for network-related button
    for line in xml5.split("\n"):
        if 'content-desc=' in line:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip() and len(v) < 60:
                    print(f"  '{v}'")

print("\n=== Done ===")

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
    with open(os.path.join(sd, f"nav_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"nav_{tag}.png"))

# ======= SETUP =======
print("=== SETUP: Import wallet + Add BSC-Test + Sync ===")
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
if not ok:
    print("[FAIL] Add custom network")
    sys.exit(1)
pages.d.click((84, 156), "back")
time.sleep(1.5)
pages.d.click((108, 1836), "home tab")
time.sleep(2)

# Sync wallet
pages.home_to_wallet_detail()
dev.click(cfg.WALLET_DETAIL["sync"], "wallet sync")
time.sleep(2)
# Search and select BSC-Test
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "846"])
time.sleep(0.5)
safe = cfg.BSC_TESTNET["name"].replace(" ", "%s")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", safe])
time.sleep(2)
bsc = d(descriptionContains="BSC-Test")
if bsc.exists(timeout=3):
    b = bsc.info.get("visibleBounds") or bsc.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(1.5)
dev.click_exists("开始同步", timeout=5)
time.sleep(3)
# Back to home
for _ in range(6):
    xml = d.dump_hierarchy()
    if "发送" in xml:
        break
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)

print("SETUP done. Now exploring...")
dump("home_ready")

# ======= EXPLORATION =======
# Test A: Open sidebar, scroll and dump wallet list
print("\n=== A: Sidebar wallet list ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "42", "156"])
time.sleep(2)
dump("sidebar_open")

# Scroll down within sidebar
for i in range(8):
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "swipe",
                    "540", "900", "540", "300", "80"])
    time.sleep(0.8)
    xml = d.dump_hierarchy()
    if "BSC-Test" in xml:
        print(f"BSC-Test found after {i+1} scrolls")
        bsc2 = d(descriptionContains="BSC-Test")
        if bsc2.exists():
            b2 = bsc2.info.get("visibleBounds") or bsc2.info.get("bounds")
            print(f"  BSC-Test bounds: {b2}")
            # Check for wallet card below
            hb = b2["bottom"]
            wc = d(descriptionContains="TestWallet")
            if wc.exists(timeout=1):
                wb = wc.info.get("visibleBounds") or wc.info.get("bounds")
                print(f"  TestWallet bounds: {wb}")
                if wb["top"] > hb:
                    print("  TestWallet found BELOW BSC-Test!")
        break

dump("sidebar_scrolled")

# List all content-desc in sidebar
xml = d.dump_hierarchy()
print("\nContent desc items:")
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 300:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip():
                print(f"  {v[:100]}")

# Close sidebar
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Test C: Click right-side NAF icon on home page header
print("\n=== C: Click (1000, 156) right icon ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "880", "156"])
time.sleep(2)
dump("click_right1")
xml = d.dump_hierarchy()
for kw in ["节点设置", "节点管理", "设置", "切换", "网络", "BSC", "扫描", "扫一扫", "二维码"]:
    if kw in xml:
        print(f"  Found: {kw}")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Test D: Click network area + click 更多
print("\n=== D: Click (126, 156) then (1024, 156) ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "126", "156"])
time.sleep(2)
dump("node_mgmt")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1024", "156"])
time.sleep(2)
dump("node_settings")
xml = d.dump_hierarchy()
for kw in ["节点设置", "BSC-Test", "BNB Chain"]:
    if kw in xml:
        print(f"  Found: {kw}")

# In Node Settings, try long-pressing or double-tapping BSC-Test
print("\n=== E: Click BSC-Test in Node Settings ===")
bst = d(descriptionContains="BSC-Test")
if bst.exists(timeout=3):
    b3 = bst.info.get("visibleBounds") or bst.info.get("bounds")
    cx3 = (b3["left"] + b3["right"]) // 2
    cy3 = (b3["top"] + b3["bottom"]) // 2
    print(f"BSC-Test at ({cx3}, {cy3})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx3), str(cy3)])
    time.sleep(2)
    dump("after_bsc_click")
    xml = d.dump_hierarchy()
    for kw in ["节点管理", "节点设置", "节点列表"]:
        if kw in xml:
            print(f"  Current page: {kw}")

    # Try going back - check if chain switched
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(2)
    dump("after_bsc_back")
    xml = d.dump_hierarchy()
    print("After back, 发送:", "发送" in xml)
    print("After back, BSC-Test:", "BSC-Test" in xml)
    print("After back, TestWallet:", "TestWallet" in xml)
else:
    print("BSC-Test not in Node Settings!")

print("\n=== Done ===")

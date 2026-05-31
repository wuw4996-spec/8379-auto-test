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
    with open(os.path.join(sd, f"ex_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"ex_{tag}.png"))

def tap(x, y, desc="", wait=1.5):
    print(f"Tap ({x},{y}) {desc}")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(x), str(y)])
    time.sleep(wait)

# Launch app
d.app_start("com.yz8379.wallet")
time.sleep(5)
for _ in range(5):
    xml = d.dump_hierarchy()
    if "发送" in xml:
        print("Already at home")
        break
    if "导入钱包" in xml:
        print("Need to import wallet first, importing...")
        break
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)

# Go to home if not already there
for _ in range(3):
    tap(108, 1836, "to home", 1)
    xml = d.dump_hierarchy()
    if "发送" in xml or "TestWallet" in xml:
        break

dump("home_before")

# ====== PART 1: Navigate to BSC-Test Node Management ======
print("\n=== Part 1: Navigate to BSC-Test ===")
# Open Node Management for current chain
tap(126, 156, "open node mgmt", 2)
dump("node_mgmt")
# Verify
xml = d.dump_hierarchy()
if "节点管理" in xml:
    print("Node Management opened")
else:
    print("FAIL: Node Management not opened")
    # What page are we on?
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 200:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  desc: {v[:80]}")
    # If we're not on node mgmt, try to get home and try again
    tap(108, 1836, "try home", 1)
    tap(126, 156, "open node mgmt again", 2)
    dump("node_mgmt2")

# Click 更多 to open Node Settings
tap(1024, 156, "more button", 2)
dump("node_settings")
xml = d.dump_hierarchy()
print("BSC-Test in NS:", "BSC-Test" in xml)

# Click BSC-Test
bst = d(descriptionContains="BSC-Test")
if bst.exists(timeout=3):
    b = bst.info.get("visibleBounds") or bst.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"BSC-Test at ({cx}, {cy})")
    tap(cx, cy, "click BSC-Test", 2)
    dump("bsc_node_mgmt")
    xml = d.dump_hierarchy()
    for kw in ["节点管理", "BSC-Test", "testnet", "152ms", "添加自定义节点", "区块高度"]:
        if kw in xml:
            print(f"  Page has: {kw}")
else:
    print("BSC-Test NOT in Node Settings!")
    sys.exit(1)

# ====== PART 2: Try clicking the RPC node item ======
print("\n=== Part 2: Click RPC node ===")
# RPC node is the main item in the list: bounds [39,564][1041,780]
tap(540, 672, "click RPC node", 2)
dump("after_rpc_click")
xml = d.dump_hierarchy()
for kw in ["切换", "使用", "激活", "选择", "节点", "添加", "删除"]:
    if kw in xml:
        print(f"  Found: {kw}")

# Press back to see what happens
tap(150, 156, "back from rpc", 2)
dump("after_rpc_back")
xml = d.dump_hierarchy()
print("After back: 发送:", "发送" in xml)
print("  BSC-Test:", "BSC-Test" in xml)
print("  TestWallet:", "TestWallet" in xml)

# ====== PART 3: Go to home, open sidebar, check wallet list ======
print("\n=== Part 3: Check wallet list ===")
# Use home tab
tap(108, 1836, "home tab", 2)
dump("home_after")

# Back to home if needed
for _ in range(3):
    xml = d.dump_hierarchy()
    if "发送" in xml:
        break
    tap(108, 1836, "try home", 1)
    dump("home_retry")

# Open sidebar
tap(42, 156, "hamburger", 2)
dump("sidebar")

xml = d.dump_hierarchy()
print("Wallet content found:", "com.yz8379.wallet" in xml)
print("  '发送':", "发送" in xml)
print("  'TestWallet':", "TestWallet" in xml)
print("  'BSC-Test':", "BSC-Test" in xml)
print("  '钱包列表':", "钱包列表" in xml)

# Check what content-desc items exist
items = []
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 300:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and v not in items:
                items.append(v)
print(f"Content-desc items ({len(items)}):")
for it in items[:15]:
    print(f"  {it[:80]}")

# Close sidebar
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# ====== PART 4: Try right side icons as network switch ======
print("\n=== Part 4: Try right side icons ===")
# Click the far right NAF icon
tap(1002, 156, "far right icon", 2)
dump("tap_right1")
xml = d.dump_hierarchy()
for kw in ["节点", "设置", "切换", "网络", "扫描", "二维码", "更多", "添加"]:
    if kw in xml:
        for line in xml.split("\n"):
            if kw in line and 'content-desc=' in line and len(line) < 300:
                c1 = line.split('content-desc="')
                if len(c1) > 1:
                    v = c1[1].split('"')[0]
                    if v.strip():
                        print(f"  Found: {v[:80]}")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Click the mid-right NAF icon
tap(877, 156, "mid right icon", 2)
dump("tap_right2")
xml = d.dump_hierarchy()
for kw in ["节点", "设置", "切换", "网络", "扫描", "二维码", "更多", "添加"]:
    if kw in xml:
        for line in xml.split("\n"):
            if kw in line and 'content-desc=' in line and len(line) < 300:
                c1 = line.split('content-desc="')
                if len(c1) > 1:
                    v = c1[1].split('"')[0]
                    if v.strip():
                        print(f"  Found: {v[:80]}")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

print("\n=== Done ===")

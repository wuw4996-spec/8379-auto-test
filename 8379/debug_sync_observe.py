import subprocess, time, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))
from device import Device
import config as cfg

dev = Device()
d = dev.d
sd = os.path.join(os.path.dirname(__file__), "screenshots")
os.makedirs(sd, exist_ok=True)

def dump(tag):
    xml = d.dump_hierarchy()
    with open(os.path.join(sd, f"obs_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"obs_{tag}.png"))
    return xml

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}")

# Launch app, go home
d.app_start("com.yz8379.wallet")
time.sleep(5)
for _ in range(5):
    xml = d.dump_hierarchy()
    if "发送" in xml or "TestWallet" in xml:
        log("Already at home")
        break
    if "导入钱包" in xml:
        log("At welcome page - need to import first")
        break
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)

dump("00_start")

# Step 1: Go to wallet detail, click sync
log("=== Step 1: Go to wallet detail ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1011", "273"])
time.sleep(3)
dump("01_wallet_detail")

xml = d.dump_hierarchy()
if "钱包同步" in xml:
    log("Found 钱包同步 button")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "1438"])
    time.sleep(3)
    dump("02_sync_page")
else:
    log("ERROR: 钱包同步 not found on wallet detail page")
    # Dump what we do see
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            cd = line.split('content-desc="')
            if len(cd) > 1:
                val = cd[1].split('"')[0]
                if val.strip():
                    print(f"  {val}")
    sys.exit(1)

# Step 2: Search for BSC-Test
log("=== Step 2: Search for BSC-Test ===")
xml = d.dump_hierarchy()
# Find search box
for line in xml.split("\n"):
    if "搜索" in line and "content-desc" in line:
        log(f"Search hint: {line.strip()[:200]}")

# The sync page search box should be at (540, 846) based on earlier analysis
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "846"])
time.sleep(0.5)
safe_name = cfg.BSC_TESTNET["name"].replace(" ", "%s")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", safe_name])
log(f"Typed: {cfg.BSC_TESTNET['name']}")
time.sleep(3)
dump("03_search_result")

# Step 3: Find and click BSC-Test in search results
log("=== Step 3: Select BSC-Test ===")
xml = d.dump_hierarchy()
bsc = d(descriptionContains="BSC-Test")
if bsc.exists():
    b = bsc.info.get("visibleBounds") or bsc.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    log(f"BSC-Test found at ({cx}, {cy}), bounds={b}")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(2)
    dump("04_after_select")
else:
    log("BSC-Test NOT found in search results!")
    # Try KEYCODE_ENTER
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_ENTER"])
    time.sleep(2)
    xml = d.dump_hierarchy()
    bsc2 = d(descriptionContains="BSC-Test")
    if bsc2.exists():
        log("Found after ENTER")
        b2 = bsc2.info.get("visibleBounds") or bsc2.info.get("bounds")
        cx2 = (b2["left"] + b2["right"]) // 2
        cy2 = (b2["top"] + b2["bottom"]) // 2
        subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx2), str(cy2)])
        time.sleep(2)
        dump("04_after_select")
    else:
        log("Still not found after ENTER")
        dump("04_search_fail")
        sys.exit(1)

# Step 4: Click "开始同步"
log("=== Step 4: Click '开始同步' ===")
sync_btn = d(descriptionContains="开始同步")
if sync_btn.exists(timeout=5):
    b3 = sync_btn.info.get("visibleBounds") or sync_btn.info.get("bounds")
    cx3 = (b3["left"] + b3["right"]) // 2
    cy3 = (b3["top"] + b3["bottom"]) // 2
    log(f"开始同步 found at ({cx3}, {cy3})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx3), str(cy3)])
    log("Clicked 开始同步, NOW WAITING...")
else:
    log("开始同步 NOT found!")
    dump("05_no_sync_btn")
    sys.exit(1)

# CRITICAL: Wait without pressing BACK
for i in range(15):
    time.sleep(2)
    xml = d.dump_hierarchy()
    dump(f"05_wait_{i}")

    # Check for key indicators
    indicators = []
    for kw in ["发送", "TestWallet", "同步成功", "同步完成", "完成", "BSC-Test"]:
        if kw in xml:
            indicators.append(kw)

    if "发送" in xml:
        log(f"Wait {i}: HOME PAGE with '发送'!")
    elif "TestWallet" in xml:
        log(f"Wait {i}: TestWallet visible")
    else:
        # Show content-desc items
        items = []
        for line in xml.split("\n"):
            if 'content-desc=' in line and len(line) < 300:
                c1 = line.split('content-desc="')
                if len(c1) > 1:
                    v = c1[1].split('"')[0]
                    if v.strip() and v not in items:
                        items.append(v)
        log(f"Wait {i}: indicators={indicators}, items={items[:10]}")

    if "发送" in xml:
        log(">>> REACHED HOME PAGE after sync!")
        break

log("\n=== DONE: Final state ===")
dump("99_final")
xml = d.dump_hierarchy()
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 300:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip():
                print(f"  {v[:120]}")

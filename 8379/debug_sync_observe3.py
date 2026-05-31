import subprocess, time, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))

from device import Device
from pages import Pages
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

# ======= FULL SETUP =======
log("=== CLEAR & LAUNCH ===")
dev.clear_and_launch()

log("=== IMPORT WALLET ===")
from flows import import_wallet_by_private_key
import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
time.sleep(2)
dump("setup_home")

log("=== ADD BSC-TEST NETWORK ===")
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
    log("[FAIL] Add custom network failed")
    sys.exit(1)

# Go back to home
pages.d.click((84, 156), "back")
time.sleep(1.5)
pages.d.click((108, 1836), "home tab")
time.sleep(2)
dump("setup_ready")

# ======= OBSERVE SYNC FLOW =======
log("=== GO TO WALLET DETAIL ===")
pages.home_to_wallet_detail()

log("=== CLICK 'QianBao TongBu' ===")
dev.click(cfg.WALLET_DETAIL["sync"], "wallet sync")
time.sleep(3)
dump("sync_page")

# Search for BSC-Test
log("=== SEARCH FOR BSC-Test ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "846"])
time.sleep(0.5)
safe_name = cfg.BSC_TESTNET["name"].replace(" ", "%s")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", safe_name])
log(f"Typed: {cfg.BSC_TESTNET['name']}")
time.sleep(3)
dump("search_result")

# Find BSC-Test
bsc = d(descriptionContains="BSC-Test")
if not bsc.exists(timeout=3):
    log("BSC-Test not found, trying ENTER")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_ENTER"])
    time.sleep(2)
    bsc = d(descriptionContains="BSC-Test")

if bsc.exists(timeout=2):
    b = bsc.info.get("visibleBounds") or bsc.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    log(f"BSC-Test at ({cx}, {cy}), bounds={b}")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(2)
    dump("after_select")
else:
    log("FAIL: BSC-Test not found after search")
    sys.exit(1)

# Click begin sync
log("=== CLICK 'KaiShi TongBu' ===")
sync_btn = d(descriptionContains="开始同步")
if sync_btn.exists(timeout=5):
    b3 = sync_btn.info.get("visibleBounds") or sync_btn.info.get("bounds")
    cx3 = (b3["left"] + b3["right"]) // 2
    cy3 = (b3["top"] + b3["bottom"]) // 2
    log(f"begin sync at ({cx3}, {cy3})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx3), str(cy3)])
    log("Clicked begin sync, OBSERVING...")
else:
    log("FAIL: begin sync not found")
    sys.exit(1)

# Observe: wait WITHOUT pressing BACK
for i in range(15):
    time.sleep(2)
    xml = d.dump_hierarchy()
    dump(f"wait_{i}")

    items = []
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip() and v not in items:
                    items.append(v)

    status = []
    for kw in ["发送", "TestWallet", "同步成功", "同步完成", "完成", "BSC-Test", "节点管理", "节点设置", "正在同步"]:
        if kw in xml:
            status.append(kw)

    log(f"[{i}] status={status} desc={items[:8]}")
    if "发送" in xml:
        log(">>> HOME PAGE with 'send'!")
        break

log("\n=== FINAL STATE ===")
xml = d.dump_hierarchy()
for kw in ["发送", "TestWallet", "BSC-Test", "BNB", "tBNB"]:
    if kw in xml:
        for line in xml.split("\n"):
            if kw in line and 'content-desc=' in line and len(line) < 300:
                c1 = line.split('content-desc="')
                if len(c1) > 1:
                    v = c1[1].split('"')[0]
                    if v.strip():
                        print(f"  {kw} -> {v[:120]}")

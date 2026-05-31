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
    with open(os.path.join(sd, f"ib_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"ib_{tag}.png"))
    return xml

def tap_desc(keyword, timeout=5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        elem = d(descriptionContains=keyword)
        if elem.exists():
            info = elem.info
            if info.get("enabled", False):
                b = info.get("visibleBounds") or info.get("bounds")
                cx = (b["left"] + b["right"]) // 2
                cy = (b["top"] + b["bottom"]) // 2
                print(f"  Tap '{keyword}' at ({cx}, {cy})")
                subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
                time.sleep(0.5)
                return True
        time.sleep(0.3)
    return False

def tap(x, y, desc="", wait=1.5):
    print(f"  Tap ({x},{y}) {desc}")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(x), str(y)])
    time.sleep(wait)

# ===== STEP 1: Launch and go to chain selection =====
print("=== Step 1: Launch → Import → Agree ===")
dev.clear_and_launch()
time.sleep(2)

# Click "导入钱包"
tap_desc("导入钱包", 5)
time.sleep(2)

# Click "确认" on terms
tap_desc("确认", 5)
time.sleep(2)
dump("chain_select")

# ===== STEP 2: Add custom network BSC-Test =====
print("\n=== Step 2: Add BSC-Test custom network ===")

# Click "添加自定义网络"
tap_desc("添加自定义网络", 5)
time.sleep(2)
dump("custom_form")

# Fill form fields
print("  Filling form...")
dev.setup_ime()
# Network name
tap(540, 553, "name field", 0.5)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", cfg.BSC_TESTNET["name"]])
time.sleep(0.5)
# RPC URL
tap(540, 878, "rpc field", 0.5)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", cfg.BSC_TESTNET["rpc"].replace(" ", "%s")])
time.sleep(0.5)
# Chain ID
tap(540, 1204, "chain id", 0.5)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", cfg.BSC_TESTNET["chain_id"]])
time.sleep(0.5)
# Symbol
tap(540, 1531, "symbol", 0.5)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", cfg.BSC_TESTNET["symbol"]])
time.sleep(0.5)

# Dismiss keyboard then save
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
time.sleep(1)

# Find and click Save button dynamically
if tap_desc("保存", 8):
    print("  Save clicked!")
    time.sleep(2)
    dump("after_save")
else:
    print("  Save button not found!")
    sys.exit(1)

# ===== STEP 3: Select BSC-Test from chain list =====
print("\n=== Step 3: Select BSC-Test chain ===")
xml = dump("back_to_chain_list")
print("  BSC-Test in list:", "BSC-Test" in xml)

# Search for BSC-Test using the search box
print("  Searching for BSC-Test...")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "591", "306"])
time.sleep(0.5)
safe = cfg.BSC_TESTNET["name"].replace(" ", "%s")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", safe])
time.sleep(2)
xml = dump("search_result")
print("  BSC-Test after search:", "BSC-Test" in xml)

if tap_desc(cfg.BSC_TESTNET["name"], 5):
    print("  BSC-Test selected!")
    time.sleep(2)
else:
    print("  BSC-Test not found even after search!")
    sys.exit(1)

dump("after_chain_select")

# ===== STEP 4: Select import method =====
print("\n=== Step 4: Select import method ===")
xml = dump("import_method")
print("  Keywords - 助记词:", "助记词" in xml, "私钥:", "私钥" in xml)

# Click "助记词方式" / "助记词"
if tap_desc("助记词", 5):
    print("  Mnemonic method selected!")
    time.sleep(2)
else:
    print("  助记词 not found, trying fallback...")
    sys.exit(1)

dump("mnemonic_page")

# ===== STEP 5: Input mnemonic =====
print("\n=== Step 5: Input mnemonic ===")
words = cfg.MNEMONIC.split()
print(f"  {len(words)} words to input")

# Check what the page looks like - is it a 12-field grid or single textarea?
xml = dump("mnemonic_input")
naf_fields = []
for line in xml.split("\n"):
    if 'EditText' in line and 'hint=' in line:
        h = line.split('hint="')[1].split('"')[0] if 'hint="' in line else ""
        b = line.split('bounds="')[1].split('"')[0]
        print(f"  EditText: hint='{h}' bounds={b}")
    if 'NAF=' in line and 'EditText' in line:
        b = line.split('bounds="')[1].split('"')[0]
        print(f"  NAF EditText: bounds={b}")

# Check page structure - single textarea or 12 fields
if "粘贴助记词" in xml or "请用空格分隔" in xml:
    print("  Single textarea mode")
    # Single textarea - tap and input all words with spaces
    textarea_bounds = None
    for line in xml.split("\n"):
        if "请用空格分隔" in line or "粘贴助记词" in line:
            b = line.split('bounds="')[1].split('"')[0]
            print(f"  Textarea: {b}")
            b_parts = b.replace("[", "").replace("]", ",").split(",")
            cx = (int(b_parts[0]) + int(b_parts[2])) // 2
            cy = (int(b_parts[1]) + int(b_parts[3])) // 2
            tap(cx, cy, "textarea", 0.5)
            safe = " ".join(words).replace(" ", "%s")
            subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", safe])
            time.sleep(1.5)
            textarea_bounds = b
            break
    # Clear the pre-filled wallet name field
    tap(540, 1009, "wallet name field", 0.5)
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_MOVE_END"])
    time.sleep(0.2)
    for _ in range(6):
        subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_DEL"])
        time.sleep(0.05)
    time.sleep(0.5)
else:
    print("  Individual field mode")
    idx = 0
    for line in xml.split("\n"):
        if 'NAF=' in line and 'EditText' in line:
            b = line.split('bounds="')[1].split('"')[0]
            b_parts = b.replace("[", "").replace("]", ",").split(",")
            cx = (int(b_parts[0]) + int(b_parts[2])) // 2
            cy = (int(b_parts[1]) + int(b_parts[3])) // 2
            if idx < len(words):
                tap(cx, cy, f"word {idx+1}", 0.3)
                subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", words[idx]])
                time.sleep(0.3)
                idx += 1

dump("after_mnemonic_input")

# ===== STEP 6: Wallet name + password =====
print("\n=== Step 6: Wallet name + password ===")

# Input wallet name
tap_desc("请输入钱包名称", 3) or tap(540, 933, "wallet name")
time.sleep(0.5)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", "BscTestWallet"])
time.sleep(1)

# Click import button
tap_desc("导入钱包", 5) or tap(540, 1785, "import btn")
time.sleep(2)
dump("set_password")

# Set password
print("  Setting password...")
tap_desc("请输入密码", 3) or tap(540, 1067, "pwd")
time.sleep(0.5)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", cfg.PASSWORD])
time.sleep(0.5)
tap_desc("请再次输入密码", 3) or tap(540, 1202, "pwd confirm")
time.sleep(0.5)
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "text", cfg.PASSWORD])
time.sleep(1)

# Click confirm
tap_desc("确认", 5) or tap(540, 1400, "confirm")
time.sleep(3)
dump("home_page")

# ===== STEP 7: Verify on BSC-Test =====
print("\n=== Step 7: Verify on BSC-Test ===")
xml = d.dump_hierarchy()
print("  '发送':", "发送" in xml)
print("  'BSC-Test':", "BSC-Test" in xml)
print("  'tBNB':", "tBNB" in xml)
print("  'BscTestWallet':", "BscTestWallet" in xml)

# Check balance area
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 300:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and ('$' in v or 'tBNB' in v or v.startswith("0")):
                print(f"  balance: {v[:100]}")

# Check header area for network name
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 200:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 40:
                print(f"  item: {v}")

print("\n=== Done ===")

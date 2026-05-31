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
    with open(os.path.join(sd, f"diag_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"diag_{tag}.png"))

# Minimal setup
dev.clear_and_launch()
from flows import import_wallet_by_private_key
import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
time.sleep(2)
pages = Pages(dev)

# Go to 我的 → add network
pages.d.click((108, 1836), "home")
time.sleep(1)
pages.d.click((954, 1836), "my")
time.sleep(1.5)

# Dump 我的 page
xml = d.dump_hierarchy()
print("=== 我的 page ===")
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 300:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip():
                print(f"  {v[:80]}")
print()

# Find and click 网络管理
net = dev.find_text("网络管理")
if net:
    b = net.info["bounds"]
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"网络管理 at ({cx}, {cy}), bounds={b}")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(2)
    dump("net_list")
    xml = d.dump_hierarchy()
    print("=== Network list page ===")
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  {v[:80]}")
else:
    print("网络管理 not found!")
print()

# Check if BSC-Test already in list
print("BSC-Test in list:", "BSC-Test" in d.dump_hierarchy())

# Click 添加自定义网络
add = dev.find_text("添加自定义网络")
if add:
    b = add.info["bounds"]
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"添加自定义网络 at ({cx}, {cy})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(2)
    dump("add_form")
    xml = d.dump_hierarchy()
    print("=== Add form page ===")
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  {v[:80]}")
    for line in xml.split("\n"):
        if 'NAF=' in line and 'EditText' in line:
            if 'hint=' in line:
                h = line.split('hint="')
                if len(h) > 1:
                    hint = h[1].split('"')[0]
                    print(f"  NAF EditText hint: {hint}")

# Now save and check
dev.setup_ime()
dev.input_text_adb((540, 553), cfg.BSC_TESTNET["name"])
dev.input_text_adb((540, 878), cfg.BSC_TESTNET["rpc"])
dev.input_text_adb((540, 1204), cfg.BSC_TESTNET["chain_id"])
dev.input_text_adb((540, 1531), cfg.BSC_TESTNET["symbol"])

# Wait for save button to be enabled
print("\nWaiting for save button...")
if pages.d.wait_clickable("保存", 10):
    print("Save button clickable!")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "1809"])
    time.sleep(2)
    dump("after_save")
    xml = d.dump_hierarchy()
    print("=== After save ===")
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  {v[:80]}")
    print("BSC-Test in page:", "BSC-Test" in xml)
    print("添加自定义网络:", "添加自定义网络" in xml)
else:
    print("Save button not clickable!")
    dump("save_disabled")

# Go back to 我的 page, then home
print("\nGoing home...")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "84", "156"])
time.sleep(1.5)
dump("back_to_my")
# Click home tab
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "108", "1836"])
time.sleep(2)
dump("at_home2")

# Now navigate to Node Settings and check for BSC-Test
print("\n=== Check Node Settings for BSC-Test ===")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "126", "156"])
time.sleep(2)
dump("nm_check")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1024", "156"])
time.sleep(2)
dump("ns_check")
xml = d.dump_hierarchy()
print("BSC-Test in Node Settings:", "BSC-Test" in xml)
if "BSC-Test" not in xml:
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 300:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip():
                    print(f"  desc: {v[:80]}")

print("\n=== Done ===")

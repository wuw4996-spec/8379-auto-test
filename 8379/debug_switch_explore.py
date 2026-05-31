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
    if xml:
        with open(os.path.join(sd, f"ns_{tag}.txt"), "w", encoding="utf-8") as f:
            f.write(xml)
    d.screenshot(os.path.join(sd, f"ns_{tag}.png"))
    return xml

print("=== Explore network switch mechanism ===")

# First, check current page
xml = dump("current")
print("BNB Chain:", "BNB Chain" in xml)
print("发送:", "发送" in xml)
print("BSC-Test:", "BSC-Test" in xml)

# List key clickable elements
print("\n=== Clickable items with text === ")
for line in xml.split("\n"):
    if 'clickable="true"' in line and 'content-desc=' in line:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 60:
                b = line.split('bounds="')[1].split('"')[0]
                print(f"  '{v}' bounds={b}")

# Try tapping the small icon left of wallet name (potential network switch)
print("\n--- Try 1: Tap icon left of wallet name [59,273] ---")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "59", "273"])
time.sleep(2)
xml = dump("tap_left_icon")
print("BSC-Test in page:", "BSC-Test" in xml)
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 300:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 60:
                b = line.split('bounds="')[1].split('"')[0]
                print(f"  '{v}' bounds={b}")

# Close any dialog
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "100"])
time.sleep(1)

# Try tapping network/wallet header area (center top)
print("\n--- Try 2: Tap wallet name area [206,274] ---")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "206", "274"])
time.sleep(2)
xml = dump("tap_wallet_name")
print("BSC-Test in page:", "BSC-Test" in xml)
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 300:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 60:
                print(f"  '{v}'")

# Close
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "100"])
time.sleep(1)

# Try tapping the icon right of wallet name [353,273]
print("\n--- Try 3: Tap icon right of wallet name [353,273] ---")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "353", "273"])
time.sleep(2)
xml = dump("tap_right_icon")
print("BSC-Test in page:", "BSC-Test" in xml)

# Open sidebar and explore chain icons
print("\n--- Try 4: Open sidebar, check chain icons ---")
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "42", "156"])
time.sleep(2)
xml = dump("sidebar_open")

# Check all chain icons in left panel
print("Left sidebar items:")
for line in xml.split("\n"):
    if 'bounds="[0,' in line or 'content-desc=' in line:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip() and len(v) < 60:
                b = line.split('bounds="')[1].split('"')[0]
                print(f"  '{v}' bounds={b}")

# Click on each chain icon to see what wallets appear
print("\n--- Try 5: Click chain icons in sidebar ---")
# Chain icons are at [0,562][198,760], [0,760][198,958], [0,958][198,1156]
for i, (cy_label) in enumerate([("first", 660), ("second", 859), ("third", 1057)]):
    name, cy = cy_label
    print(f"\n  Click chain icon {i+1} at (99, {cy})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "99", str(cy)])
    time.sleep(2)
    xml = dump(f"chain_{i+1}")

    # Check what changed
    for line in xml.split("\n"):
        if 'content-desc=' in line and len(line) < 250:
            c1 = line.split('content-desc="')
            if len(c1) > 1:
                v = c1[1].split('"')[0]
                if v.strip() and len(v) < 60:
                    b = line.split('bounds="')[1].split('"')[0]
                    print(f"    '{v}' bounds={b}")

print("\n=== Done ===")

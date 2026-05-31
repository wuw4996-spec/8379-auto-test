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
        with open(os.path.join(sd, f"cs_{tag}.txt"), "w", encoding="utf-8") as f:
            f.write(xml)
    d.screenshot(os.path.join(sd, f"cs_{tag}.png"))
    return xml

# Launch app fresh
dev.clear_and_launch()

# Use proper flow: find by content-desc "导入钱包"
e = d(descriptionContains="导入钱包")
if e.exists(timeout=5):
    b = e.info.get("visibleBounds") or e.info.get("bounds")
    cx = (b["left"] + b["right"]) // 2
    cy = (b["top"] + b["bottom"]) // 2
    print(f"Import wallet at ({cx}, {cy})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
    time.sleep(2)

# Click "确认" on terms dialog
e2 = d(descriptionContains="确认")
if e2.exists(timeout=3):
    b2 = e2.info.get("visibleBounds") or e2.info.get("bounds")
    cx2 = (b2["left"] + b2["right"]) // 2
    cy2 = (b2["top"] + b2["bottom"]) // 2
    print(f"Confirm at ({cx2}, {cy2})")
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx2), str(cy2)])
    time.sleep(3)

xml = dump("chain_select2")

print("=== Chain Selection Page ===")
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 400:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip():
                print(f"  {v[:100]}")

print("\n=== Keywords ===")
for kw in ["自定义", "添加", "网络", "BNB", "Ethereum", "Polygon", "Optimism", "Arbitrum", "Base"]:
    print(f"  '{kw}': {kw in xml}")

print("\n=== All Buttons ===")
for line in xml.split("\n"):
    if 'Button' in line and 'content-desc=' in line:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip():
                b = line.split('bounds="')[1].split('"')[0]
                print(f"  Button: {v[:80]} bounds={b}")

print("\n=== Done ===")

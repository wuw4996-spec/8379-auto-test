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
    path = os.path.join(sd, f"ex_{tag}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(sd, f"ex_{tag}.png"))
    return xml

# Launch fresh
dev.clear_and_launch()

# Click 导入钱包
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "540", "1119"])
time.sleep(3)

# NOW on chain selection page - dump it
xml = dump("chain_select")
print("=== Chain Selection Page ===")
for line in xml.split("\n"):
    if 'content-desc=' in line and len(line) < 400:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip():
                print(f"  {v[:100]}")

# Check for custom network / add network options
print("\n=== Keywords ===")
for kw in ["自定义", "添加", "网络", "导入", "助记词", "私钥", "BNB", "Ethereum"]:
    print(f"  '{kw}': {kw in xml}")

# Check for buttons at bottom
print("\n=== Buttons ===")
for line in xml.split("\n"):
    if 'Button' in line and 'content-desc=' in line:
        c1 = line.split('content-desc="')
        if len(c1) > 1:
            v = c1[1].split('"')[0]
            if v.strip():
                b = line.split('bounds="')[1].split('"')[0] if 'bounds="' in line else "?"
                print(f"  Button: {v[:60]} bounds={b}")

print("\n=== Done ===")

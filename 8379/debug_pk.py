# -*- coding:utf-8 -*-
"""Debug: dump PK import page structure"""
import subprocess, time, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

serial = "emulator-5554"

subprocess.run(["adb", "-s", serial, "shell", "pm", "clear", "com.yz8379.wallet"],
               capture_output=True)
time.sleep(1)
subprocess.run(["adb", "-s", serial, "shell", "monkey", "-p", "com.yz8379.wallet",
                "-c", "android.intent.category.LAUNCHER", "1"],
               capture_output=True)
time.sleep(5)

import uiautomator2 as u2
d = u2.connect(serial)

# Go to import -> PK input page
d.click(540, 1119)   # import wallet
time.sleep(1.5)
d.click(751, 1116)   # confirm
time.sleep(1.5)
d.click(540, 613)    # BNB
time.sleep(2)
d.click(540, 557)    # select PK method
time.sleep(2)

xml = d.dump_hierarchy()

# Print all clickable elements near bottom
import re
for m in re.finditer(r'content-desc="([^"]*?)".*?class="([^"]*?)".*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
    cd, cls = m.group(1), m.group(2)
    x0, y0, x1, y1 = int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6))
    if y1 > 1200 and cd.strip():
        print(f"  [{x0},{y0}][{x1},{y1}] {cls} desc=\"{cd[:50]}\"")
    if "导入" in cd or "submit" in cd.lower() or ("Button" in cls and y1 > 1500):
        print(f"  >>> [{x0},{y0}][{x1},{y1}] {cls} desc=\"{cd[:60]}\"")

# Also check text fields
for m in re.finditer(r'text="([^"]{0,40})".*?class="([^"]*?)".*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
    txt = m.group(1)
    x0, y0, x1, y1 = int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6))
    if txt.strip():
        print(f"  TXT[{x0},{y0}][{x1},{y1}] = \"{txt}\"")

print("\n--- Header check ---")
for m in re.finditer(r'content-desc="([^"]*?)".*?bounds="\[0,72\]\[1080,240\]"', xml):
    print(f"  Header: {m.group(1)[:60]}")

# Save full XML
with open("C:\\Users\\vv\\Desktop\\pk_page.xml", "w", encoding="utf-8") as f:
    f.write(xml)
print(f"\nFull XML: {len(xml)} chars saved to desktop")

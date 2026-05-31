# -*- coding:utf-8 -*-
"""项目初始化——修复 Windows 终端编码"""
import sys
import io

# 强制 stdout/stderr 使用 UTF-8，避免 GBK 下中文报错
if sys.stdout.encoding and sys.stdout.encoding.upper() != "UTF-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
if sys.stderr.encoding and sys.stderr.encoding.upper() != "UTF-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

# 8379 区块链钱包 App 自动化测试

基于 Python + uiautomator2 + 雷电模拟器(LDPlayer) 的 Android UI 自动化测试框架，覆盖区块链钱包核心业务流程。

## 📋 覆盖场景

| 模块 | 用例 | 状态 |
|------|------|------|
| 创建钱包 | 设置密码 → 备份助记词 → 助记词验证 | ✅ |
| 导入钱包 | 助记词导入 / 私钥导入 | ✅ |
| 钱包管理 | 导出私钥、删除钱包、子钱包创建 | ✅ |
| 网络切换 | BSC主网 ↔ 测试网、自定义网络添加 | ✅ |
| 资产转账 | 链上交易签名、批量发送 | ✅ |
| 安全校验 | 密码验证、交易确认弹框处理 | ✅ |

## 🏗 框架架构

```
├── config.py        # 设备定位器 + 坐标配置
├── device.py        # Device 类 (封装 uiautomator2 + ADB)
├── pages.py         # 页面交互层 (每个屏幕一个方法)
├── flows.py         # 业务流程层 (创建/导入/转账等)
├── test_cases.py    # 测试用例 (P1 核心 / P2 扩展)
├── run_tests.py     # 测试运行器 (PASS/FAIL 报告)
├── UA.py            # 快速执行入口 (CLI)
└── screenshots/     # 失败截图自动保存
```

### 分层设计

**底层 → 上层：**
1. `config.py` — 元素定位器（坐标 + descContains 双策略）
2. `device.py` — ADB tap/input/screenshot/wait 封装
3. `pages.py` — 每屏一个方法，以 _wait() 等待下一屏
4. `flows.py` — 业务组合 (create_wallet, import_wallet 等)
5. `test_cases.py` — 测试用例注册 + 优先级分组
6. `run_tests.py` — Step-by-step 执行 + 结果输出

### 技术特点

- **双重定位策略**：优先 descContains 文本匹配，失败自动 fallback 到坐标
- **失败截图**：超时或断言失败自动截图保存
- **优先级分组**：P1 = 核心回归集，P2 = 扩展场景
- **AI 辅助生成**：部分脚本通过 AI 对话生成，提效约 50%

## 🚀 快速开始

### 环境要求
- Python 3.9+
- Android 模拟器 (雷电模拟器 LDPlayer) 或真机
- ADB 已配置环境变量

### 安装

```bash
# 激活虚拟环境
source venv/Scripts/activate  # Git Bash

# 安装依赖
pip install -r requirements.txt
```

### 运行测试

```bash
# 运行全部用例
python 8379/test_cases.py

# 按优先级运行
python 8379/test_cases.py p1   # 核心回归
python 8379/test_cases.py p2   # 扩展场景

# 运行单个用例
python 8379/test_cases.py import_pk

# 查看可用用例
python 8379/test_cases.py --list

# 快速操作
python 8379/UA.py --create    # 创建钱包
python 8379/UA.py --import    # 导入钱包
python 8379/UA.py --testnet   # BSC测试网流程
```

## 📸 截图

失败自动保存到 `screenshots/` 目录，以用例名+时间戳命名。

## 📄 项目信息

- **时间**：2025.04
- **工具**：Python / uiautomator2 / ADB / 雷电模拟器
- **目标应用**：8379 区块链钱包 (com.yz8379.wallet)

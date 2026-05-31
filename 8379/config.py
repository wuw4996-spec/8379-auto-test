# -*- coding:utf-8 -*-
"""8379 自动化配置——定位器 + 坐标 fallback"""

# ===== 设备 =====
DEVICE_ID = "emulator-5554"

# ===== 钱包 =====
PASSWORD = "Test123456"
WALLET_NAME = "MyWallet"
MNEMONIC = "grunt mule diagram build twist program scatter reduce doctor car juice squirrel"
PRIVATE_KEY = "0xde37721e3aeab8c03c470414d77c62a10db225eec041eed8c44d0f04327f1617"

# ===== 定位器辅助函数 =====
def L(text, x, y):
    """快捷创建按钮定位器"""
    return {"by": "descContains", "value": text, "fallback": (x, y)}

def C(x, y):
    """纯坐标定位器（输入框等无文本元素）"""
    return {"by": "coord", "value": (x, y), "fallback": (x, y)}

# ===== 欢迎页 (1080×1920) =====
WELCOME = {
    "import_wallet": L("导入钱包", 540, 1119),
    "create_wallet": L("创建钱包", 540, 1367),
    "confirm_dialog": C(751, 1116),
}

# ===== 链选择 =====
CHAIN_SELECT = {
    "bnb": L("BNB", 540, 613),
}

# ===== 安全提示 =====
SECURITY = {
    "i_know": L("我知道了", 540, 1821),
}

# ===== 备份提醒（3 个勾选框 + 下一步） =====
BACKUP = {
    "checkboxes": [C(540, 977), C(540, 1178), C(540, 1379)],
    "next": C(540, 1809),
}

# ===== 助记词显示 =====
MNEMONIC_PAGE = {
    "reveal": L("点击查看助记词", 540, 680),
    "verify_btn": L("备份完成并验证", 540, 1572),
    "backup_later": L("稍后备份", 540, 1749),
}

# ===== 助记词验证 =====
VERIFY = {
    "confirm": C(540, 1809),
    "word_row_y": [735, 990, 1245],
    "word_col_x": [220, 540, 860],
}

# ===== 密码设置 =====
PASSWORD_PAGE = {
    "input_pwd": C(540, 748),
    "input_confirm": C(540, 985),
    "confirm_btn": C(540, 1202),
}

# ===== 导入方式 =====
IMPORT = {
    "mnemonic_option": L("助记词方式", 540, 366),
    "textarea": C(540, 510),
    "wallet_name": L("钱包名称", 540, 1010),
    "submit": L("导入钱包", 540, 1809),
}

# ===== 完成 =====
COMPLETE = {
    "btn": C(792, 1218),
}

# ===== 稍后备份确认弹框 =====
BACKUP_CONFIRM = {
    "confirm": L("确认备份", 751, 1152),
    "skip": L("稍后备份", 328, 1152),
}

# ===== 钱包详情页 =====
WALLET_DETAIL = {
    "arrow": C(1011, 273),
    "export_key": L("导出私钥", 540, 973),
    "backup_mnemonic": L("备份助记词", 540, 1129),
    "create_sub": L("创建子钱包", 540, 1285),
    "sync": L("钱包同步", 540, 1438),
    "delete": L("删除钱包", 540, 1809),
}

# ===== 导出私钥 =====
EXPORT_KEY = {
    "checkboxes": [C(540, 1131), C(540, 1341), C(540, 1551)],
    "next": C(540, 1809),
    "pwd_input": C(540, 1437),
    "pwd_confirm": C(786, 1749),
    "pwd_cancel": C(294, 1749),
    "reveal": L("点击查看私钥", 540, 732),
    "copy": L("复制", 540, 870),
}

# ===== 自定义网络 =====
CUSTOM_NETWORK = {
    "network_name": C(540, 553),    # EditText: 网络名称
    "rpc_url": C(540, 878),         # EditText: 节点链接(RPC)
    "chain_id": C(540, 1204),       # EditText: 链ID
    "symbol": C(540, 1531),         # EditText: 原生币符号(选填)
    "save": L("保存", 540, 1809),
}
PRIVATE_KEY_IMPORT = {
    "option": L("私钥", 540, 557),
    "textarea": C(540, 510),
    "wallet_name": L("钱包名称", 540, 1009),
    "submit": L("导入钱包", 540, 1785),
}

# ===== BSC 测试网参数 =====
BSC_TESTNET = {
    "name": "BSC-Test",
    "rpc": "https://data-seed-prebsc-1-s1.bnbchain.org:8545/",
    "chain_id": "97",
    "symbol": "tBNB",
    "explorer": "https://testnet.bscscan.com",
}

# ===== 发送转账 =====
SEND = {
    "to_address": "",
    "amount": "0.001",
}

# ===== 截图 =====
SCREENSHOT_DIR = "screenshots"

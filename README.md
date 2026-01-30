# 洗车机PLC监控系统 - 简化版

基于MODBUS TCP的洗车机PLC监控系统，支持S7-1200 PLC。

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![PyModbus](https://img.shields.io/badge/pymodbus-3.6.6-green.svg)](https://github.com/pymodbus-dev/pymodbus)
## 主要功能

- **核心控制**：连接PLC、开始/停止监控、急停开关、复位按钮
- **状态监控**：实时显示输入(I区)和输出(Q区)变量状态
- **报警功能**：音频报警和视觉报警提示
- **系统日志**：详细的操作和状态日志记录

## 使用步骤

1. **系统设置**：点击"系统设置"按钮，配置PLC连接参数
2. **连接PLC**：点击"连接PLC"按钮，建立与洗车机的连接
3. **开始监控**：点击"开始监控"按钮，实时监控PLC变量状态
4. **控制操作**：使用急停开关和复位按钮控制洗车机

## 测试功能

所有测试功能已移至"系统设置"对话框的"测试功能"选项卡，包括：
- 音频测试（连接失败音频、报警音频）
- 连接测试
- 变量读写测试
- 系统检查

## 注意事项

- 确保网络连接正常
- PLC必须启用MODBUS TCP服务器功能
- 音频报警功能需要安装pygame库
- 配置文件保存在 `config.json` 中


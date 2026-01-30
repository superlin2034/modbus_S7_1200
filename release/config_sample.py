# MODBUS TCP 配置示例
# 复制此文件为config.py并修改配置

PLC_CONFIG = {
    'ip_address': '192.168.0.3',
    'port': 502,
    'unit_id': 1,
    'timeout': 5,
    'retries': 3,
}

ADDRESS_MAPPING = {
    'input_registers': {'i0_1': 0},
    'discrete_inputs': {'i0_1': 0}
}

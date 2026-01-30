# -*- coding: utf-8 -*-
"""
创建初始配置文件
"""

import json

default_config = {
    'plc_config': {
        'ip_address': '192.168.0.3',
        'port': 502,
        'unit_id': 1,
        'timeout': 5,
        'retries': 3
    },
    'modbus_mapping': {
        'coils_start': 0,
        'inputs_start': 0,
        'coil_count': 8,
        'input_count': 49
    },
    'audio_config': {
        'audio_folder': 'audio',
        'audio_enabled': True
    },
    'ui_config': {
        'refresh_interval': 500,
        'window_size': '1000x600',
        'show_address': True,
        'show_description': True
    }
}

# 保存配置文件
with open('config.json', 'w', encoding='utf-8') as f:
    json.dump(default_config, f, indent=4, ensure_ascii=False)

print("配置文件 config.json 已创建")
# -*- coding: utf-8 -*-
"""
洗车机PLC监控系统 - 配置文件
"""

import json
import os


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_file='config.json'):
        self.config_file = config_file
        self.default_config = {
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
                'window_size': '1000x600',  # 默认尺寸调整为1000x600
                'show_address': True,
                'show_description': True
            }
        }
        self.config = self.load_config()

    def load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return self.default_config.copy()
        else:
            return self.default_config.copy()

    def save_config(self):
        """保存配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False

    def get(self, section, key=None, default=None):
        """获取配置值"""
        if key:
            return self.config.get(section, {}).get(key, default)
        return self.config.get(section, default)

    def set(self, section, key, value):
        """设置配置值"""
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = value


# 创建全局配置管理器实例
config_manager = ConfigManager()


# 导出配置函数
def get_config():
    """获取配置"""
    return config_manager.config


def update_config(new_config):
    """更新配置"""
    config_manager.config.update(new_config)
    return config_manager.save_config()


def save_config():
    """保存配置"""
    return config_manager.save_config()
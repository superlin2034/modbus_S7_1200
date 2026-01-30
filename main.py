# -*- coding: utf-8 -*-
"""
洗车机PLC监控系统 - 针对修正地址表
I区：输入区域（只能读取）
Q区：输出区域（可读可写，急停开关和复位按钮可控制）
支持音频报警功能
简化版 - 移除测试功能到设置页面
带有图标支持
"""
import config
from settings import SettingsDialog
import sys
import os
import time
import logging
from datetime import datetime
from threading import Thread, Event
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, font
from pymodbus.client import ModbusTcpClient


# 导入PIL用于处理图片（如果需要）
try:
    from PIL import Image, ImageTk

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("[警告] 未安装PIL/Pillow库，某些图标功能可能受限")

# 尝试导入pygame进行音频播放
try:
    import pygame

    # 初始化音频系统
    pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
    pygame.init()
    AUDIO_ENABLED = True
    print("[初始化] Pygame音频系统初始化成功")
except ImportError:
    print("[警告] 未安装pygame库，音频功能将不可用")
    print("[提示] 请运行: pip install pygame")
    AUDIO_ENABLED = False
except Exception as e:
    print(f"[错误] 音频初始化失败: {e}")
    AUDIO_ENABLED = False


def get_resource_path(relative_path):
    """获取资源文件的绝对路径，支持打包后的exe"""
    try:
        # PyInstaller创建临时文件夹，将路径存储在_MEIPASS中
        base_path = sys._MEIPASS
    except Exception:
        # 正常Python环境
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


class AudioPlayer:
    """音频播放器类"""

    def __init__(self, audio_folder="audio", logger=None):
        self.audio_folder = audio_folder
        self.sounds = {}
        self.logger = logger
        self.loop_sounds = {}  # 正在循环播放的声音
        self.load_audio_files()

    def load_audio_files(self):
        """加载音频文件"""
        if not AUDIO_ENABLED:
            print("[音频] 音频功能被禁用，跳过音频文件加载")
            return False

        try:
            # 检查音频文件夹是否存在
            audio_path = get_resource_path(self.audio_folder)
            if not os.path.exists(audio_path):
                if self.logger:
                    self.logger.error(f"[音频] 音频文件夹不存在: {audio_path}")
                else:
                    print(f"[音频] 音频文件夹不存在: {audio_path}")
                return False

            # 音频文件映射
            audio_files = {
                "connection_failed": "与洗车机连接失败.mp3",
                "alarm_triggered": "洗车机故障.mp3",
            }

            print(f"[音频] 开始加载音频文件，文件夹: {audio_path}")
            print(f"[音频] 需要加载的音频文件: {audio_files}")

            # 加载音频文件
            for sound_name, filename in audio_files.items():
                if filename:
                    filepath = os.path.join(audio_path, filename)
                    if os.path.exists(filepath):
                        try:
                            # 尝试加载音频文件
                            sound = pygame.mixer.Sound(filepath)
                            self.sounds[sound_name] = sound
                            if self.logger:
                                self.logger.info(f"[音频] 成功加载音频文件: {filename}")
                            else:
                                print(f"[音频] 成功加载音频文件: {filename}")
                        except Exception as e:
                            error_msg = f"[音频] 加载音频文件失败 {filename}: {e}"
                            if self.logger:
                                self.logger.error(error_msg)
                            else:
                                print(error_msg)
                    else:
                        error_msg = f"[音频] 音频文件不存在: {filepath}"
                        if self.logger:
                            self.logger.warning(error_msg)
                        else:
                            print(error_msg)

            loaded_count = len(self.sounds)
            print(f"[音频] 音频文件加载完成，成功加载 {loaded_count}/{len(audio_files)} 个文件")
            return loaded_count > 0

        except Exception as e:
            error_msg = f"[音频] 加载音频文件时出错: {e}"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(error_msg)
            return False

    def play_sound(self, sound_name, volume=1.0, loop=False):
        """播放指定音频"""
        if not AUDIO_ENABLED:
            print(f"[音频] 音频功能被禁用，无法播放: {sound_name}")
            return False

        try:
            if sound_name in self.sounds:
                sound = self.sounds[sound_name]
                sound.set_volume(volume)

                if loop:
                    # 循环播放
                    if sound_name in self.loop_sounds:
                        # 如果已经在循环播放，先停止
                        print(f"[音频] 停止正在循环播放的音频: {sound_name}")
                        self.loop_sounds[sound_name].stop()
                        del self.loop_sounds[sound_name]

                    # 播放并保存到循环列表
                    print(f"[音频] 开始循环播放音频: {sound_name}, 音量: {volume}")
                    sound.play(loops=-1)  # -1表示无限循环
                    self.loop_sounds[sound_name] = sound
                    return True
                else:
                    # 单次播放
                    print(f"[音频] 单次播放音频: {sound_name}, 音量: {volume}")
                    sound.play()
                    return True
            else:
                error_msg = f"[音频] 音频不存在: {sound_name}"
                if self.logger:
                    self.logger.warning(error_msg)
                else:
                    print(error_msg)
                return False
        except Exception as e:
            error_msg = f"[音频] 播放音频失败: {e}"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(error_msg)
            return False

    def stop_sound(self, sound_name=None):
        """停止指定音频，如果sound_name为None则停止所有音频"""
        if not AUDIO_ENABLED:
            return

        try:
            if sound_name:
                if sound_name in self.sounds:
                    print(f"[音频] 停止音频: {sound_name}")
                    self.sounds[sound_name].stop()
                if sound_name in self.loop_sounds:
                    self.loop_sounds[sound_name].stop()
                    del self.loop_sounds[sound_name]
            else:
                print("[音频] 停止所有音频")
                pygame.mixer.stop()
                self.loop_sounds.clear()
        except Exception as e:
            error_msg = f"[音频] 停止音频失败: {e}"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(error_msg)


class PLCVariable:
    """PLC变量定义类"""

    def __init__(self, name, data_type, address, is_input=True, controllable=False, description=""):
        self.name = name
        self.data_type = data_type
        self.address = address  # PLC地址，如"I0.0", "Q0.1"
        self.is_input = is_input  # True: I区(输入), False: Q区(输出)
        self.controllable = controllable  # 是否可以控制
        self.description = description
        self.value = False
        self.last_value = False
        self.change_time = None

    def get_modbus_address(self):
        """根据I/Q地址计算MODBUS地址"""
        try:
            if self.address.startswith('I'):
                # 解析I地址，如I0.0
                parts = self.address[1:].split('.')
                if len(parts) == 2:
                    byte_num = int(parts[0])
                    bit_num = int(parts[1])
                    modbus_addr = byte_num * 8 + bit_num
                    return modbus_addr
            elif self.address.startswith('Q'):
                # 解析Q地址，如Q0.0
                parts = self.address[1:].split('.')
                if len(parts) == 2:
                    byte_num = int(parts[0])
                    bit_num = int(parts[1])
                    modbus_addr = byte_num * 8 + bit_num
                    return modbus_addr
        except Exception as e:
            print(f"[错误] 地址解析错误 {self.address}: {e}")
        return 0


class PLCConfig:
    """PLC配置类"""

    def __init__(self):
        print("[配置] 开始加载PLC配置")
        # 从配置文件读取设置
        cfg = config.get_config()

        # PLC连接配置
        self.ip_address = cfg['plc_config']['ip_address']
        self.port = cfg['plc_config']['port']
        self.unit_id = cfg['plc_config']['unit_id']
        self.timeout = cfg['plc_config']['timeout']
        self.retries = cfg['plc_config']['retries']

        # 音频配置
        self.audio_folder = cfg['audio_config']['audio_folder']
        self.audio_enabled = cfg['audio_config']['audio_enabled']

        # MODBUS映射配置
        self.modbus_mapping = cfg['modbus_mapping']

        # 界面配置
        self.ui_config = cfg['ui_config']

        print(f"[配置] PLC连接配置: IP={self.ip_address}, 端口={self.port}, UnitID={self.unit_id}")
        print(f"[配置] 音频配置: 启用={self.audio_enabled}, 文件夹={self.audio_folder}")

        # 根据修正的变量表定义变量
        self.variables = [
            # I区变量 - 输入，只能读取
            PLCVariable("报警指示", "Bool", "I0.0", is_input=True, controllable=False, description="报警指示灯状态"),
            PLCVariable("电源指示", "Bool", "I0.1", is_input=True, controllable=False, description="电源指示灯状态"),
            PLCVariable("TP1", "Bool", "I0.2", is_input=True, controllable=False, description="TP1状态"),
            PLCVariable("TP2", "Bool", "I0.3", is_input=True, controllable=False, description="TP2状态"),
            PLCVariable("手动指示灯", "Bool", "I0.4", is_input=True, controllable=False, description="手动模式指示灯"),
            PLCVariable("自动指示灯", "Bool", "I0.5", is_input=True, controllable=False, description="自动模式指示灯"),
            PLCVariable("同意洗车指示灯", "Bool", "I0.6", is_input=True, controllable=False,
                        description="同意洗车指示灯"),

            # Q区变量 - 输出，可读可写
            PLCVariable("急停开关", "Bool", "Q0.0", is_input=False, controllable=True,
                        description="急停开关状态，可控制"),
            PLCVariable("复位按钮", "Bool", "Q0.1", is_input=False, controllable=True,
                        description="复位按钮状态，可控制"),
            PLCVariable("正在洗车", "Bool", "Q0.2", is_input=False, controllable=False, description="洗车进行中状态"),
            PLCVariable("电源开关", "Bool", "Q0.3", is_input=False, controllable=False, description="电源开关状态"),
            PLCVariable("手动开关", "Bool", "Q0.4", is_input=False, controllable=False, description="手动模式开关"),
            PLCVariable("自动开关", "Bool", "Q0.5", is_input=False, controllable=False, description="自动模式开关"),
            PLCVariable("同意洗车", "Bool", "Q0.6", is_input=False, controllable=False, description="同意洗车开关"),
            PLCVariable("Q0总开关", "Bool", "Q0.7", is_input=False, controllable=False, description="Q0总开关状态"),
        ]

        # 分离I区和Q区变量以便分别处理
        self.input_vars = [v for v in self.variables if v.is_input]
        self.output_vars = [v for v in self.variables if not v.is_input]

        print(f"[配置] 变量定义完成: 总共{len(self.variables)}个变量")
        print(f"[配置] 输入变量(I区): {len(self.input_vars)}个")
        print(
            f"[配置] 输出变量(Q区): {len(self.output_vars)}个，其中可控变量: {len([v for v in self.output_vars if v.controllable])}个")


class PLCVariableMonitor:
    """PLC变量监控主界面"""

    def __init__(self, root):
        print("[系统] 初始化PLC监控系统")
        self.root = root
        self.root.title("洗车机PLC监控系统 - MODBUS TCP")

        # 尝试设置程序图标
        self.set_window_icon()

        # 从配置读取窗口尺寸
        cfg = config.get_config()
        window_size = cfg['ui_config'].get('window_size', '1000x600')

        # 验证窗口尺寸格式
        try:
            width, height = map(int, window_size.split('x'))
            if width < 400 or height < 300:
                raise ValueError("尺寸太小")
            if width > 3840 or height > 2160:
                raise ValueError("尺寸太大")
            self.root.geometry(window_size)
        except Exception as e:
            print(f"[警告] 无效的窗口尺寸 '{window_size}'，使用默认尺寸: {e}")
            self.root.geometry("1000x600")

        # 防抖时间记录
        self._last_toggle_time = 0
        # 加载配置
        self.config = PLCConfig()

        # 设置日志
        self.setup_logging()

        # 音频播放器
        self.audio_player = None
        self.init_audio_player()

        # MODBUS客户端
        self.client = None
        self.is_connected = False
        self.connection_lost_dialog = None  # 连接丢失对话框

        # 线程控制
        self.monitor_thread = None
        self.stop_event = Event()
        self.monitoring_active = False

        # 报警状态跟踪
        self.alarm_triggered = False  # 报警是否被触发
        self.alarm_audio_playing = False  # 报警音频是否在播放
        self.alarm_popup = None  # 报警弹窗引用

        # 连接状态跟踪
        self.connection_failed_audio_playing = False  # 连接失败音频是否在播放

        # 创建GUI
        print("[界面] 创建GUI控件")
        self.create_widgets()

        # 绑定关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # 初始化状态
        self.update_status("未连接")
        print("[系统] PLC监控系统初始化完成")

    def set_window_icon(self):
        """设置窗口图标"""
        try:
            # 尝试加载程序图标
            icon_paths = [
                get_resource_path('ico/image.jpg'),  # 主要图标（jpg格式）
                get_resource_path('ico/warning.ico'),  # 备用图标（ico格式）
            ]

            icon_set = False

            for icon_path in icon_paths:
                if os.path.exists(icon_path):
                    try:
                        # 尝试设置图标
                        self.root.iconbitmap(icon_path)
                        print(f"[图标] 成功设置窗口图标: {icon_path}")
                        icon_set = True
                        break
                    except Exception as e:
                        print(f"[图标] 设置图标失败 {icon_path}: {e}")
                        # 如果是jpg文件，尝试使用PIL转换
                        if icon_path.endswith('.jpg') and PIL_AVAILABLE:
                            try:
                                img = Image.open(icon_path)
                                # 转换为tkinter PhotoImage
                                photo = ImageTk.PhotoImage(img)
                                self.root.iconphoto(True, photo)
                                # 保存引用避免被垃圾回收
                                self._icon_photo = photo
                                print(f"[图标] 成功转换并设置jpg图标: {icon_path}")
                                icon_set = True
                                break
                            except Exception as pil_error:
                                print(f"[图标] PIL转换图标失败: {pil_error}")

            if not icon_set:
                print("[图标] 未能设置窗口图标，将使用默认图标")

        except Exception as e:
            print(f"[图标] 设置窗口图标时发生错误: {e}")

    def setup_logging(self):
        """设置日志"""
        print("[日志] 设置日志系统")
        logging.basicConfig(
            filename='plc_monitor.log',
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        print(f"[日志] 日志系统已设置，日志文件: plc_monitor.log")

    def init_audio_player(self):
        """初始化音频播放器"""
        print("[音频] 初始化音频播放器")
        if self.config.audio_enabled:
            try:
                self.audio_player = AudioPlayer(self.config.audio_folder, self.logger)
                if self.audio_player.load_audio_files():
                    self.logger.info("[音频] 音频功能已启用")
                    print("[音频] 音频播放器初始化成功")
                else:
                    self.logger.warning("[音频] 音频功能初始化失败")
                    print("[音频] 音频播放器初始化失败")
            except Exception as e:
                self.logger.error(f"[音频] 音频播放器初始化失败: {e}")
                print(f"[音频] 音频播放器初始化失败: {e}")
                self.audio_player = None
        else:
            print("[音频] 音频功能被禁用，跳过初始化")

    def create_widgets(self):
        """创建GUI控件 - 简化版"""
        print("[界面] 开始创建简化版GUI控件")

        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # 标题栏
        header_frame = ttk.Frame(main_frame)
        header_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

        # 标题
        title_font = font.Font(family='微软雅黑', size=16, weight='bold')
        title_label = tk.Label(header_frame, text="洗车机监控系统", font=title_font, fg='#0066CC')
        title_label.pack(side=tk.LEFT, padx=(0, 20))

        # 连接状态
        self.status_label = tk.Label(header_frame, text="未连接", foreground="red",
                                     font=('Arial', 10, 'bold'), padx=10)
        self.status_label.pack(side=tk.LEFT, padx=(0, 20))

        # 报警状态
        self.alarm_status_var = tk.StringVar(value="状态正常")
        alarm_label = tk.Label(header_frame, textvariable=self.alarm_status_var,
                               font=('Arial', 10, 'bold'), foreground="green")
        alarm_label.pack(side=tk.LEFT, padx=(0, 20))

        # 设置按钮
        self.settings_btn = ttk.Button(header_frame, text="系统设置", command=self.open_settings, width=10)
        self.settings_btn.pack(side=tk.RIGHT)

        # 控制面板
        control_frame = ttk.LabelFrame(main_frame, text="核心控制", padding="10")
        control_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))

        # 第一行：连接和监控控制
        row1_frame = ttk.Frame(control_frame)
        row1_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))

        # 连接信息
        conn_info_frame = ttk.Frame(row1_frame)
        conn_info_frame.pack(side=tk.LEFT)

        ttk.Label(conn_info_frame, text=f"PLC: {self.config.ip_address}:{self.config.port}").pack(anchor=tk.W)
        ttk.Label(conn_info_frame, text="Unit ID: 1").pack(anchor=tk.W)

        # 连接/断开按钮
        self.connect_btn = ttk.Button(row1_frame, text="连接PLC", command=self.toggle_connection, width=12)
        self.connect_btn.pack(side=tk.LEFT, padx=(20, 10))

        # 开始/停止监控按钮
        self.monitor_btn = ttk.Button(row1_frame, text="开始监控", command=self.toggle_monitoring, width=12)
        self.monitor_btn.pack(side=tk.LEFT, padx=(0, 20))

        # 音频开关
        self.audio_enabled_var = tk.BooleanVar(value=self.config.audio_enabled)
        self.audio_checkbox = ttk.Checkbutton(row1_frame, text="启用音频报警",
                                              variable=self.audio_enabled_var,
                                              command=self.toggle_audio)
        self.audio_checkbox.pack(side=tk.LEFT, padx=(0, 20))

        # 第二行：急停和复位控制
        row2_frame = ttk.Frame(control_frame)
        row2_frame.grid(row=1, column=0, sticky=(tk.W, tk.E))

        # 急停开关控制
        ttk.Label(row2_frame, text="急停开关:", font=('微软雅黑', 11, 'bold')).pack(side=tk.LEFT, padx=(0, 10))
        self.emergency_stop_btn = ttk.Button(row2_frame, text="急停", command=lambda: self.write_output(0, True),
                                             width=10, state="disabled")
        self.emergency_stop_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.emergency_reset_btn = ttk.Button(row2_frame, text="复位", command=lambda: self.write_output(0, False),
                                              width=10, state="disabled")
        self.emergency_reset_btn.pack(side=tk.LEFT, padx=(0, 30))

        # 复位按钮控制
        ttk.Label(row2_frame, text="复位按钮:", font=('微软雅黑', 11, 'bold')).pack(side=tk.LEFT, padx=(0, 10))
        self.reset_set_btn = ttk.Button(row2_frame, text="置位", command=lambda: self.write_output(1, True),
                                        width=10, state="disabled")
        self.reset_set_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.reset_clear_btn = ttk.Button(row2_frame, text="清除", command=lambda: self.write_output(1, False),
                                          width=10, state="disabled")
        self.reset_clear_btn.pack(side=tk.LEFT)

        # 变量监控区域
        monitor_frame = ttk.Frame(main_frame)
        monitor_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 15))
        monitor_frame.columnconfigure(0, weight=1)
        monitor_frame.columnconfigure(1, weight=1)
        monitor_frame.rowconfigure(0, weight=1)

        # 左侧面板 - 输入变量 (I区)
        input_frame = ttk.LabelFrame(monitor_frame, text="输入状态监控 (I区 - 只读)", padding="10")
        input_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        input_frame.columnconfigure(2, weight=1)

        # 右侧面板 - 输出变量 (Q区)
        output_frame = ttk.LabelFrame(monitor_frame, text="输出状态监控 (Q区 - 可控制)", padding="10")
        output_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(5, 0))
        output_frame.columnconfigure(2, weight=1)

        # 创建变量显示
        self.variable_widgets = {}

        print(f"[界面] 创建输入变量显示，共 {len(self.config.input_vars)} 个变量")
        # 输入变量 (I区)
        for i, var in enumerate(self.config.input_vars):
            frame = input_frame
            row = i

            # 地址显示
            addr_label = ttk.Label(frame, text=f"{var.address}:", font=('Arial', 9, 'bold'),
                                   foreground='#FF0000' if var.name == "报警指示" else '#0066CC')
            addr_label.grid(row=row, column=0, sticky=tk.W, pady=2, padx=(0, 5))

            # 变量名称
            name_label = tk.Label(frame, text=f"{var.name}", font=('Arial', 10))
            name_label.grid(row=row, column=1, sticky=tk.W, pady=2, padx=(0, 10))

            # 状态指示灯
            indicator = tk.Canvas(frame, width=20, height=20, bg='SystemButtonFace', highlightthickness=0)
            indicator.grid(row=row, column=2, sticky=tk.W, padx=(0, 10), pady=2)
            self.draw_indicator(indicator, var.value)

            # 值显示
            value_label = tk.Label(frame, text="OFF", foreground="red", font=('Arial', 10, 'bold'))
            value_label.grid(row=row, column=3, sticky=tk.W, pady=2, padx=(0, 10))

            # 如果是报警指示，添加特殊标记
            if var.name == "报警指示":
                alarm_mark = tk.Label(frame, text="⚠", font=('Arial', 12), foreground='red')
                alarm_mark.grid(row=row, column=4, sticky=tk.W, padx=(5, 10), pady=2)

            self.variable_widgets[var.name] = {
                'indicator': indicator,
                'value_label': value_label,
                'var': var,
                'type': 'input'
            }

        print(f"[界面] 创建输出变量显示，共 {len(self.config.output_vars)} 个变量")
        # 输出变量 (Q区)
        for i, var in enumerate(self.config.output_vars):
            frame = output_frame
            row = i

            # 地址显示
            addr_color = '#CC6600' if var.controllable else '#0066CC'
            addr_label = ttk.Label(frame, text=f"{var.address}:", font=('Arial', 9, 'bold'),
                                   foreground=addr_color)
            addr_label.grid(row=row, column=0, sticky=tk.W, pady=2, padx=(0, 5))

            # 变量名称
            name_label = tk.Label(frame, text=f"{var.name}", font=('Arial', 10))
            name_label.grid(row=row, column=1, sticky=tk.W, pady=2, padx=(0, 10))

            # 状态指示灯
            indicator = tk.Canvas(frame, width=20, height=20, bg='SystemButtonFace', highlightthickness=0)
            indicator.grid(row=row, column=2, sticky=tk.W, padx=(0, 10), pady=2)
            self.draw_indicator(indicator, var.value)

            # 值显示
            value_label = tk.Label(frame, text="OFF", foreground="red", font=('Arial', 10, 'bold'))
            value_label.grid(row=row, column=3, sticky=tk.W, pady=2, padx=(0, 10))

            # 控制状态
            if var.controllable:
                ctrl_label = tk.Label(frame, text="[可控]", font=('Arial', 8, 'bold'), foreground='#FF0000')
                ctrl_label.grid(row=row, column=4, sticky=tk.W, padx=(5, 10), pady=2)

            self.variable_widgets[var.name] = {
                'indicator': indicator,
                'value_label': value_label,
                'var': var,
                'type': 'output'
            }

        # 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="系统日志", padding="10")
        log_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(log_frame, width=120, height=8)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 状态栏
        status_frame = ttk.Frame(main_frame)
        status_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))

        self.status_message = tk.StringVar(value="就绪")
        status_label = tk.Label(status_frame, textvariable=self.status_message, foreground="blue")
        status_label.pack(side=tk.LEFT)

        # 添加自定义日志处理器
        self.log_handler = TextHandler(self.log_text)
        self.log_handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        self.log_handler.setFormatter(formatter)
        logging.getLogger().addHandler(self.log_handler)

        print("[界面] 简化版GUI控件创建完成")

    def draw_indicator(self, canvas, state):
        """绘制状态指示灯"""
        canvas.delete("all")

        if state:
            color = "#00FF00"  # 绿色 - ON
            outline = "#00CC00"
        else:
            color = "#FF0000"  # 红色 - OFF
            outline = "#CC0000"

        # 绘制圆形指示灯
        canvas.create_oval(2, 2, 18, 18, fill=color, outline=outline, width=2)

    def toggle_audio(self):
        """切换音频状态"""
        self.config.audio_enabled = self.audio_enabled_var.get()
        print(f"[音频] 切换音频状态: {self.config.audio_enabled}")

        if not self.config.audio_enabled:
            # 如果禁用音频，停止所有音频
            self.stop_all_audio()

        status = "启用" if self.config.audio_enabled else "禁用"
        self.log_info(f"音频报警已{status}")

    def stop_all_audio(self):
        """停止所有音频"""
        print("[音频] 停止所有音频")
        if self.audio_player:
            self.audio_player.stop_sound()
            self.connection_failed_audio_playing = False
            self.alarm_audio_playing = False

    def toggle_connection(self):
        """切换连接状态"""
        print(f"[连接] 切换连接状态，当前状态: {self.is_connected}")
        if self.is_connected:
            self.disconnect()
        else:
            self.connect()

    def connect(self):
        """连接到PLC"""
        ip = self.config.ip_address
        port = self.config.port

        print(f"[连接] 开始连接PLC: {ip}:{port}")

        # 先停止所有音频
        self.stop_all_audio()

        try:
            self.log_info(f"正在连接PLC: {ip}:{port}")
            self.status_message.set("正在连接PLC...")

            # 创建客户端
            self.client = ModbusTcpClient(
                host=ip,
                port=port,
                timeout=self.config.timeout,
                retries=self.config.retries
            )

            # 尝试连接
            print(f"[连接] 尝试建立MODBUS TCP连接，超时: {self.config.timeout}s")
            connection_result = self.client.connect()

            if connection_result:
                self.is_connected = True
                self.update_status("已连接", "green")
                self.connect_btn.config(text="断开连接")
                self.log_info(f"成功连接到PLC {ip}:{port}")
                print(f"[连接] 成功连接到PLC {ip}:{port}")
                self.status_message.set(f"已连接到 {ip}:{port}")
                self.alarm_status_var.set("状态正常")

                # 启用控制按钮
                self.enable_controls(True)
            else:
                self.log_error("连接失败，请检查网络和PLC设置")
                print(f"[连接] 连接失败")
                self.status_message.set("连接失败")
                self.update_status("连接失败", "red")

                # 播放连接失败音频
                self.play_connection_failed_audio()
                self.show_connection_error_dialog()

        except Exception as e:
            self.log_error(f"连接过程中发生错误: {e}")
            print(f"[连接] 连接过程中发生错误: {e}")
            self.status_message.set(f"连接错误: {str(e)}")
            self.update_status("连接失败", "red")

            # 播放连接失败音频
            self.play_connection_failed_audio()
            self.show_connection_error_dialog()

    def play_connection_failed_audio(self):
        """播放连接失败音频"""
        if self.config.audio_enabled and self.audio_player:
            self.audio_player.play_sound("connection_failed", volume=0.8, loop=True)
            self.connection_failed_audio_playing = True

    def stop_connection_failed_audio(self):
        """停止连接失败音频"""
        if self.connection_failed_audio_playing and self.audio_player:
            self.audio_player.stop_sound("connection_failed")
            self.connection_failed_audio_playing = False

    def show_connection_error_dialog(self):
        """显示连接错误对话框"""
        # 尝试使用警告图标
        try:
            warning_icon_path = get_resource_path('ico/warning.ico')
            if os.path.exists(warning_icon_path):
                error_dialog = tk.Toplevel(self.root)
                error_dialog.title("连接失败")
                error_dialog.iconbitmap(warning_icon_path)
                error_dialog.geometry("400x250")
                error_dialog.resizable(False, False)
                error_dialog.transient(self.root)
                error_dialog.grab_set()
            else:
                raise FileNotFoundError("警告图标不存在")
        except Exception:
            # 如果无法设置图标，创建普通对话框
            error_dialog = tk.Toplevel(self.root)
            error_dialog.title("连接失败")
            error_dialog.geometry("400x250")
            error_dialog.resizable(False, False)
            error_dialog.transient(self.root)
            error_dialog.grab_set()

        # 居中显示
        error_dialog.update_idletasks()
        x = (error_dialog.winfo_screenwidth() // 2) - (400 // 2)
        y = (error_dialog.winfo_screenheight() // 2) - (250 // 2)
        error_dialog.geometry(f"400x250+{x}+{y}")

        # 添加内容
        tk.Label(error_dialog, text="⚠", font=('Arial', 48), fg='red').pack(pady=10)
        tk.Label(error_dialog, text="连接失败", font=('Arial', 16, 'bold')).pack(pady=5)

        error_text = "无法连接到PLC，请检查：\n\n"
        error_text += "1. IP地址和端口是否正确\n"
        error_text += "2. 网络连接是否正常\n"
        error_text += "3. PLC是否正常运行\n"
        error_text += "4. MODBUS服务器是否启用"

        tk.Label(error_dialog, text=error_text, font=('Arial', 11), justify=tk.LEFT).pack(pady=10)

        def on_ok():
            self.stop_connection_failed_audio()
            error_dialog.destroy()

        ttk.Button(error_dialog, text="确定", command=on_ok, width=15).pack(pady=15)
        error_dialog.protocol("WM_DELETE_WINDOW", on_ok)

    def disconnect(self):
        """断开连接"""
        print("[连接] 开始断开连接")
        self.stop_monitoring()

        if self.client:
            try:
                print("[连接] 关闭MODBUS客户端")
                self.client.close()
            except Exception as e:
                print(f"[连接] 关闭客户端时出错: {e}")
            self.client = None

        self.is_connected = False
        self.update_status("未连接", "red")
        self.connect_btn.config(text="连接PLC")
        self.log_info("已断开PLC连接")
        self.status_message.set("未连接")

        # 停止所有音频
        self.stop_all_audio()

        # 禁用控制按钮
        self.enable_controls(False)

        print("[连接] 断开连接完成")

    def enable_controls(self, enabled):
        """启用或禁用控制按钮"""
        state = "normal" if enabled else "disabled"
        print(f"[控制] 设置控制按钮状态: {state}")

        self.emergency_stop_btn.config(state=state)
        self.emergency_reset_btn.config(state=state)
        self.reset_set_btn.config(state=state)
        self.reset_clear_btn.config(state=state)
        self.monitor_btn.config(state=state)

        if not enabled:
            self.monitor_btn.config(text="开始监控")

    def toggle_monitoring(self):
        """切换监控状态"""
        # 添加防抖处理
        current_time = time.time()
        if hasattr(self, '_last_toggle_time'):
            if current_time - self._last_toggle_time < 1.0:
                self.log_warning("监控切换操作过于频繁，已忽略")
                return

        self._last_toggle_time = current_time

        print(f"[监控] 切换监控状态，当前状态: {self.monitoring_active}")
        if self.monitoring_active:
            self.stop_monitoring()
        else:
            self.start_monitoring()

    def start_monitoring(self):
        """开始监控"""
        print("[监控] 开始监控")
        if not self.is_connected:
            messagebox.showwarning("未连接", "请先连接到洗车机")
            return

        if self.monitoring_active:
            self.log_warning("监控已经在运行中")
            print("[监控] 监控已经在运行中")
            return

        if self.monitor_thread and self.monitor_thread.is_alive():
            self.log_warning("发现之前的监控线程仍在运行，先停止")
            print("[监控] 发现之前的监控线程仍在运行，先停止")
            self.stop_monitoring()
            time.sleep(0.5)

        self.monitoring_active = True
        self.stop_event.clear()
        self.monitor_btn.config(text="停止监控")

        # 启动监控线程
        self.monitor_thread = Thread(target=self.monitoring_loop, daemon=True)
        self.monitor_thread.start()

        self.log_info("开始监控PLC变量")
        print("[监控] 监控线程已启动")
        self.status_message.set("监控已启动")

    def stop_monitoring(self):
        """停止监控"""
        print("[监控] 停止监控")
        self.monitoring_active = False
        self.stop_event.set()

        if self.monitor_thread and self.monitor_thread.is_alive():
            print("[监控] 等待监控线程结束")
            self.monitor_thread.join(timeout=3.0)
            if self.monitor_thread.is_alive():
                self.log_warning("监控线程未正常结束，强制终止")
                print("[监控] 监控线程未正常结束，强制终止")

        if self.monitor_btn:
            self.monitor_btn.config(text="开始监控")

        self.log_info("停止监控PLC变量")
        self.status_message.set("监控已停止")

        # 停止所有音频
        self.stop_all_audio()

    def monitoring_loop(self):
        """监控循环"""
        interval = 0.5  # 固定0.5秒刷新间隔
        error_count = 0
        max_error_count = 5

        print(f"[监控] 监控循环开始，刷新间隔: {interval}s")
        cycle_count = 0

        while not self.stop_event.is_set() and self.monitoring_active:
            try:
                cycle_count += 1
                print(f"[监控] 第{cycle_count}次监控循环开始")

                if not self.is_connected:
                    self.log_error("监控循环：连接已断开，停止监控")
                    print("[监控] 连接已断开，停止监控")
                    break

                # 读取输入变量 (I区)
                input_result = self.client.read_discrete_inputs(
                    self.config.modbus_mapping['inputs_start'],
                    self.config.modbus_mapping['input_count'],
                    slave=self.config.unit_id
                )

                # 读取输出变量 (Q区)
                output_result = self.client.read_coils(
                    self.config.modbus_mapping['coils_start'],
                    self.config.modbus_mapping['coil_count'],
                    slave=self.config.unit_id
                )

                if not input_result.isError() and not output_result.isError():
                    error_count = 0
                    input_bits = input_result.bits
                    output_bits = output_result.bits

                    # 更新输入变量
                    for var in self.config.input_vars:
                        modbus_addr = var.get_modbus_address()
                        if modbus_addr < len(input_bits):
                            old_value = var.value
                            var.value = input_bits[modbus_addr]

                            if old_value != var.value:
                                var.change_time = datetime.now()
                                var.last_value = old_value
                                self.root.after(0, self.update_variable_display, var.name)

                                # 特殊处理报警指示灯
                                if var.name == "报警指示":
                                    self.root.after(0, self.handle_alarm_indicator, var.value)

                    # 更新输出变量
                    for var in self.config.output_vars:
                        modbus_addr = var.get_modbus_address()
                        if modbus_addr < len(output_bits):
                            old_value = var.value
                            var.value = output_bits[modbus_addr]

                            if old_value != var.value:
                                var.change_time = datetime.now()
                                var.last_value = old_value
                                self.root.after(0, self.update_variable_display, var.name)

                    # 更新状态栏
                    self.root.after(0, lambda: self.status_message.set(
                        f"监控中... 最后更新: {datetime.now().strftime('%H:%M:%S')}"
                    ))
                else:
                    error_msg = ""
                    if input_result.isError():
                        error_msg += f"输入读取错误: {input_result} "
                    if output_result.isError():
                        error_msg += f"输出读取错误: {output_result}"

                    self.log_error(f"读取错误: {error_msg}")
                    print(f"[监控] 读取错误: {error_msg}")
                    error_count += 1

                    if error_count >= max_error_count:
                        self.log_error(f"连续错误次数超过{max_error_count}次，停止监控")
                        print(f"[监控] 连续错误次数超过{max_error_count}次，停止监控")
                        self.root.after(0, self.auto_stop_monitoring)
                        break

            except Exception as e:
                error_msg = str(e)
                self.log_error(f"监控读取失败: {e}")
                print(f"[监控] 监控读取失败: {e}")
                self.root.after(0, lambda: self.status_message.set(f"读取错误: {str(e)}"))
                error_count += 1

                if error_count >= max_error_count:
                    self.log_error(f"连续异常次数超过{max_error_count}次，停止监控")
                    print(f"[监控] 连续异常次数超过{max_error_count}次，停止监控")
                    self.root.after(0, self.auto_stop_monitoring)
                    break

            # 等待指定间隔
            try:
                time.sleep(interval)
            except KeyboardInterrupt:
                break

        print(f"[监控] 监控循环结束，共执行 {cycle_count} 次循环")

    def auto_stop_monitoring(self):
        """自动停止监控（用于异常情况）"""
        print("[监控] 自动停止监控（异常情况）")
        if self.monitoring_active:
            self.log_warning("检测到异常，自动停止监控")
            self.stop_monitoring()
            messagebox.showwarning("监控异常",
                                   "监控过程中检测到异常，已自动停止监控。\n"
                                   "请检查PLC连接状态后重新开始监控。")

    def handle_alarm_indicator(self, alarm_state):
        """处理报警指示灯状态变化"""
        print(f"[报警] 处理报警指示灯状态变化: {alarm_state}")
        if alarm_state:  # 报警触发
            if not self.alarm_triggered:
                self.alarm_triggered = True
                self.alarm_status_var.set("⚠ 故障报警！")
                if self.config.audio_enabled and self.audio_player:
                    self.audio_player.play_sound("alarm_triggered", volume=1.0, loop=True)
                self.log_warning("洗车机故障报警！")
        else:  # 报警清除
            if self.alarm_triggered:
                self.alarm_triggered = False
                self.alarm_status_var.set("状态正常")
                self.log_info("洗车机故障已清除")
                if self.audio_player:
                    self.audio_player.stop_sound("alarm_triggered")

    def update_variable_display(self, var_name):
        """更新单个变量的显示"""
        if var_name in self.variable_widgets:
            widget_info = self.variable_widgets[var_name]
            var = widget_info['var']

            # 更新指示灯
            self.draw_indicator(widget_info['indicator'], var.value)

            # 更新值文本
            value_text = "ON" if var.value else "OFF"
            color = "green" if var.value else "red"
            widget_info['value_label'].config(text=value_text, foreground=color)

            # 如果有变化时间，添加到日志
            if var.change_time:
                change_str = "激活" if var.value else "关闭"
                time_str = var.change_time.strftime('%H:%M:%S')
                self.log_info(f"[{time_str}] {var.name} {change_str}")

    def write_output(self, address, value):
        """写入输出变量值"""
        print(f"[写入] 写入输出变量，地址: {address}, 值: {value}")
        if not self.is_connected:
            messagebox.showwarning("未连接", "请先连接到洗车机")
            return

        try:
            # 写入单个线圈
            result = self.client.write_coil(address, value, slave=self.config.unit_id)

            if result.isError():
                self.log_error(f"写入地址 {address} 失败")
                print(f"[写入] 写入地址 {address} 失败: {result}")
                self.status_message.set(f"写入地址 {address} 失败")
                messagebox.showerror("写入错误", f"写入失败: {result}")
            else:
                # 查找对应的变量名
                var_name = None
                for var in self.config.output_vars:
                    if var.get_modbus_address() == address:
                        var_name = var.name
                        break

                if var_name:
                    action = "激活" if value else "关闭"
                    self.log_info(f"成功{action} {var_name}")
                    print(f"[写入] 成功{action} {var_name}")
                    self.status_message.set(f"{action} {var_name}")
                else:
                    action = "置位" if value else "复位"
                    self.log_info(f"成功{action} 地址 {address}")
                    print(f"[写入] 成功{action} 地址 {address}")
                    self.status_message.set(f"{action} 地址 {address}")

        except Exception as e:
            self.log_error(f"写入过程中发生错误: {e}")
            print(f"[写入] 写入过程中发生错误: {e}")
            self.status_message.set(f"写入错误: {str(e)}")
            messagebox.showerror("写入错误", f"写入失败: {str(e)}")

    def update_status(self, text, color="black"):
        """更新状态显示"""
        self.status_label.config(text=text, foreground=color)

    def log_info(self, message):
        """记录信息日志"""
        self.logger.info(message)
        print(f"[日志] INFO: {message}")

    def log_error(self, message):
        """记录错误日志"""
        self.logger.error(message)
        print(f"[日志] ERROR: {message}")

    def log_warning(self, message):
        """记录警告日志"""
        self.logger.warning(message)
        print(f"[日志] WARNING: {message}")

    def on_closing(self):
        """关闭窗口时的处理"""
        self.log_info("正在关闭程序...")
        print("[系统] 正在关闭程序...")

        # 停止监控
        self.stop_monitoring()

        # 断开连接
        self.disconnect()

        # 停止所有音频
        self.stop_all_audio()

        # 等待一段时间确保资源释放
        time.sleep(0.5)

        self.root.destroy()
        self.log_info("程序已关闭")
        print("[系统] 程序已关闭")

    def open_settings(self):
        """打开设置对话框"""
        print("[设置] 打开设置对话框")

        def on_config_changed(new_config):
            """配置更改回调"""
            # 重新加载配置
            self.config = PLCConfig()

            # 更新界面显示
            self.audio_enabled_var.set(self.config.audio_enabled)

            # 重新初始化音频播放器
            self.stop_all_audio()
            self.init_audio_player()

            # 如果连接了，可能需要重新连接
            if self.is_connected:
                messagebox.showinfo("提示", "配置已更改，建议重新连接PLC")

        # 打开设置对话框
        SettingsDialog(self.root, config.config_manager, on_config_changed)


class TextHandler(logging.Handler):
    """将日志输出到文本框的处理器"""

    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget

    def emit(self, record):
        msg = self.format(record)

        def append():
            self.text_widget.insert(tk.END, msg + '\n')
            self.text_widget.see(tk.END)

            # 限制日志行数
            lines = int(self.text_widget.index('end-1c').split('.')[0])
            if lines > 500:
                self.text_widget.delete(1.0, 2.0)

        # 在主线程中更新GUI
        self.text_widget.after(0, append)


def show_readme_splash():
    """显示README.md启动画面"""
    print("[启动] 正在显示README.md启动画面")

    # 创建启动窗口
    splash_root = tk.Tk()
    splash_root.title("洗车机PLC监控系统 - 说明")
    splash_root.geometry("800x600")

    # 设置窗口为最顶层
    splash_root.attributes('-topmost', True)

    # 尝试设置图标
    try:
        icon_path = get_resource_path('ico/image.jpg')
        if os.path.exists(icon_path):
            splash_root.iconbitmap(icon_path)
            print(f"[启动] 设置启动窗口图标: {icon_path}")
    except Exception as e:
        print(f"[启动] 设置启动窗口图标失败: {e}")

    # 创建主框架
    main_frame = ttk.Frame(splash_root, padding="20")
    main_frame.pack(fill=tk.BOTH, expand=True)

    # 标题
    title_font = font.Font(family='微软雅黑', size=18, weight='bold')
    title_label = tk.Label(main_frame, text="洗车机PLC监控系统", font=title_font, fg='#0066CC')
    title_label.pack(pady=(0, 20))

    # 副标题
    subtitle_label = tk.Label(main_frame, text="使用说明", font=('微软雅黑', 14, 'bold'))
    subtitle_label.pack(pady=(0, 20))

    # 创建滚动文本框
    text_frame = ttk.Frame(main_frame)
    text_frame.pack(fill=tk.BOTH, expand=True)

    text_widget = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD, font=('微软雅黑', 10))
    text_widget.pack(fill=tk.BOTH, expand=True)

    # 尝试读取README.md文件
    readme_content = ""
    readme_path = "README.md"

    if os.path.exists(readme_path):
        try:
            with open(readme_path, 'r', encoding='utf-8') as f:
                readme_content = f.read()
            print(f"[启动] 成功读取README.md文件")
        except Exception as e:
            print(f"[启动] 读取README.md文件失败: {e}")
            readme_content = f"无法读取README.md文件: {str(e)}"
    else:
        print(f"[启动] README.md文件不存在: {readme_path}")
        # 显示默认内容
        readme_content = """# 洗车机PLC监控系统

## 系统说明
本系统用于监控和控制洗车机PLC设备，通过MODBUS TCP协议与PLC通信。

## 主要功能
1. 实时监控PLC输入/输出状态
2. 控制急停开关和复位按钮
3. 音频报警功能
4. 系统日志记录

## 使用步骤
1. 设置PLC连接参数（IP地址、端口等）
2. 点击"连接PLC"按钮建立连接
3. 点击"开始监控"按钮开始监控变量
4. 可通过按钮控制急停开关和复位按钮

## 注意事项
- 确保网络连接正常
- PLC必须启用MODBUS TCP服务器功能
- 音频报警需要安装pygame库

系统将在3秒后自动启动...
"""

    # 显示内容
    text_widget.insert(tk.END, readme_content)
    text_widget.config(state=tk.DISABLED)

    # 倒计时标签
    countdown_var = tk.StringVar(value="3秒后启动...")
    countdown_label = tk.Label(main_frame, textvariable=countdown_var,
                               font=('Arial', 12, 'bold'), fg='red')
    countdown_label.pack(pady=(20, 10))

    # 跳过按钮
    def skip_splash():
        print("[启动] 用户跳过启动画面")
        splash_root.destroy()

    skip_btn = ttk.Button(main_frame, text="跳过", command=skip_splash)
    skip_btn.pack(pady=(0, 10))

    # 居中显示窗口
    splash_root.update_idletasks()
    width = splash_root.winfo_width()
    height = splash_root.winfo_height()
    x = (splash_root.winfo_screenwidth() // 2) - (width // 2)
    y = (splash_root.winfo_screenheight() // 2) - (height // 2)
    splash_root.geometry(f'+{x}+{y}')

    # 倒计时函数
    def countdown(seconds_left):
        if seconds_left > 0:
            countdown_var.set(f"{seconds_left}秒后启动...")
            splash_root.after(1000, countdown, seconds_left - 1)
        else:
            print("[启动] 倒计时结束，关闭启动画面")
            splash_root.destroy()

    # 开始倒计时
    countdown(2)

    # 运行启动窗口
    splash_root.mainloop()


def main():
    """主函数"""
    print("=" * 50)
    print("洗车机PLC监控系统 - 启动")
    print("=" * 50)

    # 先显示README.md启动画面
    show_readme_splash()

    print("[启动] 启动画面关闭，开始主程序")

    try:
        root = tk.Tk()
        app = PLCVariableMonitor(root)

        # 居中显示窗口
        root.update_idletasks()
        width = root.winfo_width()
        height = root.winfo_height()
        x = (root.winfo_screenwidth() // 2) - (width // 2)
        y = (root.winfo_screenheight() // 2) - (height // 2)
        root.geometry(f'+{x}+{y}')

        root.mainloop()
    except Exception as e:
        print(f"[系统] 程序启动失败: {e}")
        import traceback
        traceback.print_exc()
        input("按回车键退出...")


if __name__ == "__main__":
    main()
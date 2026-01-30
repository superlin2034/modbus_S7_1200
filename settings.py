# -*- coding: utf-8 -*-
"""
设置对话框 - 增强版（包含测试功能）
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import sys
import time

# 导入音频测试所需的模块
try:
    import pygame
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False


class SettingsDialog:
    """设置对话框"""

    def __init__(self, parent, config_manager, on_config_changed=None):
        self.parent = parent
        self.config_manager = config_manager
        self.on_config_changed = on_config_changed

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("系统设置")
        self.dialog.geometry("700x750")
        self.dialog.resizable(True, True)

        # 使对话框模态化
        self.dialog.transient(parent)
        self.dialog.grab_set()

        # 创建Notebook选项卡
        self.notebook = ttk.Notebook(self.dialog)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # PLC连接设置选项卡
        self.create_plc_tab()

        # MODBUS映射选项卡
        self.create_modbus_tab()

        # 音频设置选项卡（包含测试功能）
        self.create_audio_tab()

        # 界面设置选项卡
        self.create_ui_tab()

        # 测试功能选项卡
        self.create_test_tab()

        # 按钮框架
        btn_frame = ttk.Frame(self.dialog)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(btn_frame, text="保存", command=self.save_settings).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="取消", command=self.dialog.destroy).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="恢复默认", command=self.reset_to_default).pack(side=tk.LEFT, padx=5)

        # 居中显示
        self.center_dialog()

        # 绑定关闭事件
        self.dialog.protocol("WM_DELETE_WINDOW", self.dialog.destroy)

    def center_dialog(self):
        """居中显示对话框"""
        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f'{width}x{height}+{x}+{y}')

    def create_plc_tab(self):
        """创建PLC连接设置选项卡"""
        plc_frame = ttk.Frame(self.notebook)
        self.notebook.add(plc_frame, text="PLC连接")

        # PLC连接配置
        plc_config = self.config_manager.get('plc_config')

        row = 0
        ttk.Label(plc_frame, text="IP地址:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W, padx=10,
                                                                              pady=10)
        self.ip_var = tk.StringVar(value=plc_config.get('ip_address', '192.168.0.3'))
        ttk.Entry(plc_frame, textvariable=self.ip_var, width=20).grid(row=row, column=1, sticky=tk.W, padx=10, pady=10)

        row += 1
        ttk.Label(plc_frame, text="端口:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W, padx=10,
                                                                            pady=10)
        self.port_var = tk.IntVar(value=plc_config.get('port', 502))
        ttk.Entry(plc_frame, textvariable=self.port_var, width=10).grid(row=row, column=1, sticky=tk.W, padx=10,
                                                                        pady=10)

        row += 1
        ttk.Label(plc_frame, text="Unit ID:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                               padx=10, pady=10)
        self.unit_id_var = tk.IntVar(value=plc_config.get('unit_id', 1))
        ttk.Entry(plc_frame, textvariable=self.unit_id_var, width=10).grid(row=row, column=1, sticky=tk.W, padx=10,
                                                                           pady=10)

        row += 1
        ttk.Label(plc_frame, text="超时时间(秒):", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                                    padx=10, pady=10)
        self.timeout_var = tk.IntVar(value=plc_config.get('timeout', 5))
        ttk.Entry(plc_frame, textvariable=self.timeout_var, width=10).grid(row=row, column=1, sticky=tk.W, padx=10,
                                                                           pady=10)

        row += 1
        ttk.Label(plc_frame, text="重试次数:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                                padx=10, pady=10)
        self.retries_var = tk.IntVar(value=plc_config.get('retries', 3))
        ttk.Entry(plc_frame, textvariable=self.retries_var, width=10).grid(row=row, column=1, sticky=tk.W, padx=10,
                                                                           pady=10)

        # 添加说明
        row += 1
        ttk.Label(plc_frame, text="说明:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W, padx=10,
                                                                            pady=10)
        row += 1
        info_text = """请确保PLC的MODBUS TCP服务器已启用，并且网络配置正确。
IP地址: PLC的IP地址
端口: MODBUS TCP默认端口为502
Unit ID: PLC的站号（通常为1）
超时时间: 连接超时时间（秒）
重试次数: 连接失败时的重试次数"""
        ttk.Label(plc_frame, text=info_text, justify=tk.LEFT).grid(row=row, column=0, columnspan=2, sticky=tk.W,
                                                                   padx=10, pady=5)

    def create_modbus_tab(self):
        """创建MODBUS映射选项卡"""
        modbus_frame = ttk.Frame(self.notebook)
        self.notebook.add(modbus_frame, text="MODBUS映射")

        # MODBUS映射配置
        modbus_config = self.config_manager.get('modbus_mapping')

        row = 0
        ttk.Label(modbus_frame, text="线圈起始地址:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                                       padx=10, pady=10)
        self.coils_start_var = tk.IntVar(value=modbus_config.get('coils_start', 0))
        ttk.Entry(modbus_frame, textvariable=self.coils_start_var, width=10).grid(row=row, column=1, sticky=tk.W,
                                                                                  padx=10, pady=10)

        row += 1
        ttk.Label(modbus_frame, text="离散输入起始地址:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                                           padx=10, pady=10)
        self.inputs_start_var = tk.IntVar(value=modbus_config.get('inputs_start', 0))
        ttk.Entry(modbus_frame, textvariable=self.inputs_start_var, width=10).grid(row=row, column=1, sticky=tk.W,
                                                                                   padx=10, pady=10)

        row += 1
        ttk.Label(modbus_frame, text="线圈数量:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                                   padx=10, pady=10)
        self.coil_count_var = tk.IntVar(value=modbus_config.get('coil_count', 8))
        ttk.Entry(modbus_frame, textvariable=self.coil_count_var, width=10).grid(row=row, column=1, sticky=tk.W,
                                                                                 padx=10, pady=10)

        row += 1
        ttk.Label(modbus_frame, text="离散输入数量:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                                       padx=10, pady=10)
        self.input_count_var = tk.IntVar(value=modbus_config.get('input_count', 49))
        ttk.Entry(modbus_frame, textvariable=self.input_count_var, width=10).grid(row=row, column=1, sticky=tk.W,
                                                                                  padx=10, pady=10)

        # 添加说明
        row += 1
        ttk.Label(modbus_frame, text="说明:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                               padx=10, pady=10)
        row += 1
        info_text = """MODBUS映射配置需要与PLC中的设置一致。
线圈起始地址: Q区的MODBUS起始地址
离散输入起始地址: I区的MODBUS起始地址
线圈数量: Q区的线圈总数
离散输入数量: I区的离散输入总数"""
        ttk.Label(modbus_frame, text=info_text, justify=tk.LEFT).grid(row=row, column=0, columnspan=2, sticky=tk.W,
                                                                      padx=10, pady=5)

    def create_audio_tab(self):
        """创建音频设置选项卡"""
        audio_frame = ttk.Frame(self.notebook)
        self.notebook.add(audio_frame, text="音频设置")

        # 音频配置
        audio_config = self.config_manager.get('audio_config')

        row = 0
        ttk.Label(audio_frame, text="音频文件夹路径:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                                        padx=10, pady=10)
        self.audio_folder_var = tk.StringVar(value=audio_config.get('audio_folder', 'audio'))
        ttk.Entry(audio_frame, textvariable=self.audio_folder_var, width=30).grid(row=row, column=1, sticky=tk.W,
                                                                                  padx=10, pady=10)

        # 浏览按钮
        ttk.Button(audio_frame, text="浏览", command=self.browse_audio_folder, width=8).grid(row=row, column=2,
                                                                                             padx=(5, 10), pady=10)

        row += 1
        ttk.Label(audio_frame, text="启用音频报警:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                                      padx=10, pady=10)
        self.audio_enabled_var = tk.BooleanVar(value=audio_config.get('audio_enabled', True))
        ttk.Checkbutton(audio_frame, variable=self.audio_enabled_var).grid(row=row, column=1, sticky=tk.W, padx=10,
                                                                           pady=10)

        row += 1
        ttk.Label(audio_frame, text="音量:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                              padx=10, pady=10)
        self.volume_var = tk.DoubleVar(value=0.8)
        ttk.Scale(audio_frame, from_=0.0, to=1.0, variable=self.volume_var, orient=tk.HORIZONTAL, length=200).grid(
            row=row, column=1, sticky=tk.W, padx=10, pady=10)

        # 添加说明
        row += 1
        ttk.Label(audio_frame, text="说明:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                              padx=10, pady=10)
        row += 1
        info_text = """音频文件应放置在指定的音频文件夹中。
支持的文件格式: MP3, WAV等。
音频文件命名:
- 连接失败音频: 与洗车机连接失败.mp3
- 报警音频: 洗车机故障.mp3
注意: 测试音频功能需要安装pygame库"""
        ttk.Label(audio_frame, text=info_text, justify=tk.LEFT).grid(row=row, column=0, columnspan=3, sticky=tk.W,
                                                                     padx=10, pady=5)

    def create_ui_tab(self):
        """创建界面设置选项卡"""
        ui_frame = ttk.Frame(self.notebook)
        self.notebook.add(ui_frame, text="界面设置")

        # 界面配置
        ui_config = self.config_manager.get('ui_config')

        row = 0
        ttk.Label(ui_frame, text="窗口尺寸:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                               padx=10, pady=10)
        self.window_size_var = tk.StringVar(value=ui_config.get('window_size', '1000x600'))

        # 窗口尺寸选项
        window_size_options = [
            '800x600',
            '1000x600',
            '1200x700',
            '1366x768',
            '1600x900',
            '1920x1080',
            '自定义...'
        ]

        self.window_size_combo = ttk.Combobox(ui_frame, textvariable=self.window_size_var,
                                              values=window_size_options, width=15, state='readonly')
        self.window_size_combo.grid(row=row, column=1, sticky=tk.W, padx=10, pady=10)

        # 自定义尺寸输入框（初始隐藏）
        self.custom_size_frame = ttk.Frame(ui_frame)
        self.custom_size_frame.grid(row=row + 1, column=0, columnspan=2, sticky=tk.W, padx=10, pady=5)
        self.custom_size_frame.grid_remove()

        ttk.Label(self.custom_size_frame, text="宽度:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.custom_width_var = tk.StringVar(value="1000")
        ttk.Entry(self.custom_size_frame, textvariable=self.custom_width_var, width=8).grid(row=0, column=1,
                                                                                            sticky=tk.W,
                                                                                            padx=(0, 10))

        ttk.Label(self.custom_size_frame, text="高度:").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        self.custom_height_var = tk.StringVar(value="600")
        ttk.Entry(self.custom_size_frame, textvariable=self.custom_height_var, width=8).grid(row=0, column=3,
                                                                                             sticky=tk.W)

        # 绑定事件
        self.window_size_combo.bind('<<ComboboxSelected>>', self.on_window_size_selected)

        # 初始检查
        self.check_custom_size()

        row += 2
        ttk.Label(ui_frame, text="显示地址:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                               padx=10, pady=10)
        self.show_address_var = tk.BooleanVar(value=ui_config.get('show_address', True))
        ttk.Checkbutton(ui_frame, variable=self.show_address_var).grid(row=row, column=1, sticky=tk.W, padx=10,
                                                                       pady=10)

        row += 2
        ttk.Label(ui_frame, text="显示描述:", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                               padx=10, pady=10)
        self.show_description_var = tk.BooleanVar(value=ui_config.get('show_description', True))
        ttk.Checkbutton(ui_frame, variable=self.show_description_var).grid(row=row, column=1, sticky=tk.W, padx=10,
                                                                           pady=10)

        row += 2
        ttk.Label(ui_frame, text="刷新间隔(毫秒):", font=('Arial', 10, 'bold')).grid(row=row, column=0, sticky=tk.W,
                                                                                     padx=10, pady=10)
        self.refresh_interval_var = tk.IntVar(value=ui_config.get('refresh_interval', 500))
        ttk.Entry(ui_frame, textvariable=self.refresh_interval_var, width=10).grid(row=row, column=1, sticky=tk.W,
                                                                                   padx=10, pady=10)

    def create_test_tab(self):
        """创建测试功能选项卡"""
        test_frame = ttk.Frame(self.notebook)
        self.notebook.add(test_frame, text="测试功能")

        # 创建滚动框架
        canvas = tk.Canvas(test_frame)
        scrollbar = ttk.Scrollbar(test_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # 音频测试区域
        audio_test_frame = ttk.LabelFrame(scrollable_frame, text="音频测试", padding="10")
        audio_test_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=10, pady=10)

        # 测试连接失败音频
        ttk.Label(audio_test_frame, text="连接失败音频测试:", font=('Arial', 10, 'bold')).grid(row=0, column=0,
                                                                                              sticky=tk.W, pady=5)
        ttk.Button(audio_test_frame, text="测试播放", command=self.test_connection_audio, width=12).grid(row=0,
                                                                                                        column=1,
                                                                                                        padx=(10, 5),
                                                                                                        pady=5)
        ttk.Button(audio_test_frame, text="停止播放", command=self.stop_connection_audio, width=12).grid(row=0,
                                                                                                        column=2,
                                                                                                        pady=5)

        # 测试报警音频
        ttk.Label(audio_test_frame, text="报警音频测试:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky=tk.W,
                                                                                          pady=5)
        ttk.Button(audio_test_frame, text="测试播放", command=self.test_alarm_audio, width=12).grid(row=1, column=1,
                                                                                                   padx=(10, 5),
                                                                                                   pady=5)
        ttk.Button(audio_test_frame, text="停止播放", command=self.stop_alarm_audio, width=12).grid(row=1, column=2,
                                                                                                   pady=5)

        # 测试报警弹窗
        ttk.Label(audio_test_frame, text="报警弹窗测试:", font=('Arial', 10, 'bold')).grid(row=2, column=0, sticky=tk.W,
                                                                                          pady=5)
        ttk.Button(audio_test_frame, text="显示测试弹窗", command=self.test_alarm_popup, width=15).grid(row=2,
                                                                                                        column=1,
                                                                                                        columnspan=2,
                                                                                                        pady=5)

        # 连接测试区域
        connection_test_frame = ttk.LabelFrame(scrollable_frame, text="连接测试", padding="10")
        connection_test_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), padx=10, pady=10)

        ttk.Label(connection_test_frame, text="测试连接功能:", font=('Arial', 10, 'bold')).grid(row=0, column=0,
                                                                                              sticky=tk.W, pady=5)
        ttk.Button(connection_test_frame, text="测试连接", command=self.test_plc_connection, width=15).grid(row=0,
                                                                                                           column=1,
                                                                                                           pady=5)

        # 变量读写测试区域
        variable_test_frame = ttk.LabelFrame(scrollable_frame, text="变量读写测试", padding="10")
        variable_test_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), padx=10, pady=10)

        ttk.Label(variable_test_frame, text="测试读写功能:", font=('Arial', 10, 'bold')).grid(row=0, column=0,
                                                                                            sticky=tk.W, pady=5)
        ttk.Button(variable_test_frame, text="测试读取变量", command=self.test_read_variables, width=15).grid(row=0,
                                                                                                             column=1,
                                                                                                             pady=5)

        ttk.Label(variable_test_frame, text="测试地址:", font=('Arial', 10)).grid(row=1, column=0, sticky=tk.W, pady=5)
        self.test_address_var = tk.StringVar(value="0")
        ttk.Entry(variable_test_frame, textvariable=self.test_address_var, width=10).grid(row=1, column=1,
                                                                                          sticky=tk.W, pady=5)

        ttk.Label(variable_test_frame, text="测试值:", font=('Arial', 10)).grid(row=2, column=0, sticky=tk.W, pady=5)
        self.test_value_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(variable_test_frame, text="ON", variable=self.test_value_var).grid(row=2, column=1,
                                                                                           sticky=tk.W, pady=5)

        ttk.Button(variable_test_frame, text="写入测试", command=self.test_write_variable, width=15).grid(row=3,
                                                                                                         column=0,
                                                                                                         columnspan=2,
                                                                                                         pady=10)

        # 系统测试区域
        system_test_frame = ttk.LabelFrame(scrollable_frame, text="系统测试", padding="10")
        system_test_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), padx=10, pady=(10, 20))

        ttk.Button(system_test_frame, text="检查音频系统", command=self.check_audio_system, width=15).grid(row=0,
                                                                                                         column=0,
                                                                                                         pady=5)
        ttk.Button(system_test_frame, text="检查配置文件", command=self.check_config_file, width=15).grid(row=0,
                                                                                                         column=1,
                                                                                                         pady=5)
        ttk.Button(system_test_frame, text="生成测试报告", command=self.generate_test_report, width=15).grid(row=1,
                                                                                                           column=0,
                                                                                                           pady=5)
        ttk.Button(system_test_frame, text="清理日志文件", command=self.clean_log_files, width=15).grid(row=1,
                                                                                                       column=1,
                                                                                                       pady=5)

        # 布局滚动区域
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def on_window_size_selected(self, event=None):
        """窗口尺寸选择事件"""
        selected = self.window_size_var.get()
        if selected == '自定义...':
            self.custom_size_frame.grid()
            current_size = self.window_size_var.get()
            if current_size and 'x' in current_size and current_size != '自定义...':
                try:
                    width, height = current_size.split('x')
                    self.custom_width_var.set(width)
                    self.custom_height_var.set(height)
                except:
                    pass
        else:
            self.custom_size_frame.grid_remove()

    def check_custom_size(self):
        """检查当前尺寸是否为自定义"""
        current_size = self.window_size_var.get()
        if current_size and 'x' in current_size:
            if current_size not in self.window_size_combo['values']:
                self.window_size_var.set('自定义...')
                try:
                    width, height = current_size.split('x')
                    self.custom_width_var.set(width)
                    self.custom_height_var.set(height)
                except:
                    pass
                self.custom_size_frame.grid()

    def browse_audio_folder(self):
        """浏览音频文件夹"""
        folder_path = filedialog.askdirectory(title="选择音频文件夹", initialdir=self.audio_folder_var.get())
        if folder_path:
            self.audio_folder_var.set(folder_path)

    def test_connection_audio(self):
        """测试连接失败音频"""
        if not AUDIO_AVAILABLE:
            messagebox.showwarning("音频系统不可用", "pygame库未安装，无法测试音频功能。\n请运行: pip install pygame")
            return

        try:
            # 加载音频
            audio_file = os.path.join(self.audio_folder_var.get(), "与洗车机连接失败.mp3")
            if not os.path.exists(audio_file):
                messagebox.showerror("文件不存在", f"音频文件不存在:\n{audio_file}")
                return

            pygame.mixer.init()
            sound = pygame.mixer.Sound(audio_file)
            sound.set_volume(self.volume_var.get())
            sound.play()

            messagebox.showinfo("测试成功", "正在播放连接失败音频...\n音频将在3秒后自动停止。")

            # 3秒后自动停止
            self.dialog.after(3000, lambda: sound.stop())

        except Exception as e:
            messagebox.showerror("测试失败", f"播放音频失败:\n{str(e)}")

    def stop_connection_audio(self):
        """停止连接失败音频"""
        if AUDIO_AVAILABLE:
            pygame.mixer.stop()

    def test_alarm_audio(self):
        """测试报警音频"""
        if not AUDIO_AVAILABLE:
            messagebox.showwarning("音频系统不可用", "pygame库未安装，无法测试音频功能。\n请运行: pip install pygame")
            return

        try:
            # 加载音频
            audio_file = os.path.join(self.audio_folder_var.get(), "洗车机故障.mp3")
            if not os.path.exists(audio_file):
                messagebox.showerror("文件不存在", f"报警音频文件不存在:\n{audio_file}")
                return

            pygame.mixer.init()
            sound = pygame.mixer.Sound(audio_file)
            sound.set_volume(self.volume_var.get())
            sound.play()

            messagebox.showinfo("测试成功", "正在播放报警音频...\n音频将在3秒后自动停止。")

            # 3秒后自动停止
            self.dialog.after(3000, lambda: sound.stop())

        except Exception as e:
            messagebox.showerror("测试失败", f"播放报警音频失败:\n{str(e)}")

    def stop_alarm_audio(self):
        """停止报警音频"""
        if AUDIO_AVAILABLE:
            pygame.mixer.stop()

    def test_alarm_popup(self):
        """测试报警弹窗"""
        # 创建测试弹窗
        popup = tk.Toplevel(self.dialog)
        popup.title("测试报警弹窗")
        popup.geometry("500x400")
        popup.configure(bg='#FF0000')

        # 添加内容
        content_frame = tk.Frame(popup, bg='white', relief=tk.RAISED, borderwidth=5)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        tk.Label(content_frame, text="⚠", font=('Arial', 48), fg='red', bg='white').pack(pady=(20, 10))
        tk.Label(content_frame, text="测试报警", font=('微软雅黑', 20, 'bold'), fg='red', bg='white').pack(pady=(0, 10))
        tk.Label(content_frame, text="这是报警弹窗测试\n点击确定关闭弹窗", font=('微软雅黑', 12),
                 fg='black', bg='white').pack(pady=(0, 20))

        def on_confirm():
            popup.destroy()

        tk.Button(content_frame, text="确定", font=('微软雅黑', 12), bg='#FF3333', fg='white',
                  command=on_confirm).pack(pady=(0, 20))

        # 居中显示
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (500 // 2)
        y = (popup.winfo_screenheight() // 2) - (300 // 2)
        popup.geometry(f'+{x}+{y}')

    def test_plc_connection(self):
        """测试PLC连接"""
        try:
            from pymodbus.client import ModbusTcpClient
            from pymodbus.exceptions import ModbusException

            ip = self.ip_var.get()
            port = self.port_var.get()
            unit_id = self.unit_id_var.get()
            timeout = self.timeout_var.get()

            messagebox.showinfo("测试开始", f"正在测试连接到:\nIP: {ip}\n端口: {port}\nUnit ID: {unit_id}")

            # 尝试连接
            client = ModbusTcpClient(
                host=ip,
                port=port,
                timeout=timeout
            )

            connection_result = client.connect()

            if connection_result:
                # 测试读取一个寄存器
                result = client.read_discrete_inputs(0, 1, slave=unit_id)

                if not result.isError():
                    client.close()
                    messagebox.showinfo("测试成功", "连接测试成功！\nPLC连接正常，可以读取数据。")
                else:
                    client.close()
                    messagebox.showwarning("测试警告", "连接已建立，但读取数据失败。\n请检查Unit ID和寄存器地址。")
            else:
                messagebox.showerror("测试失败", "连接测试失败！\n请检查：\n1. IP地址和端口是否正确\n2. 网络连接是否正常\n3. PLC是否正常运行")

        except Exception as e:
            messagebox.showerror("测试错误", f"测试过程中发生错误:\n{str(e)}")

    def test_read_variables(self):
        """测试读取变量"""
        messagebox.showinfo("功能说明", "变量读取测试需要在主程序中进行。\n请在主界面连接PLC后点击'开始监控'按钮。")

    def test_write_variable(self):
        """测试写入变量"""
        try:
            address = int(self.test_address_var.get())
            value = self.test_value_var.get()

            messagebox.showinfo("测试信息", f"测试写入:\n地址: {address}\n值: {value}\n\n注意：此测试需要PLC已连接。")
        except ValueError:
            messagebox.showerror("输入错误", "请输入有效的地址数字")

    def check_audio_system(self):
        """检查音频系统"""
        if AUDIO_AVAILABLE:
            info = "音频系统状态:\n"
            info += f"✓ pygame库已安装 (版本: {pygame.version.ver})\n"
            info += f"✓ 音频驱动器: {pygame.mixer.get_init()}\n"

            # 检查音频文件
            audio_folder = self.audio_folder_var.get()
            if os.path.exists(audio_folder):
                info += f"✓ 音频文件夹: {audio_folder}\n"

                audio_files = ["与洗车机连接失败.mp3", "洗车机故障.mp3"]
                for file in audio_files:
                    file_path = os.path.join(audio_folder, file)
                    if os.path.exists(file_path):
                        info += f"✓ {file}\n"
                    else:
                        info += f"✗ {file} (文件缺失)\n"
            else:
                info += f"✗ 音频文件夹不存在: {audio_folder}\n"

            messagebox.showinfo("音频系统检查", info)
        else:
            messagebox.showwarning("音频系统不可用", "pygame库未安装。\n请运行: pip install pygame")

    def check_config_file(self):
        """检查配置文件"""
        config_file = 'config.json'
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)

                info = "配置文件状态:\n"
                info += f"✓ 配置文件存在: {config_file}\n"
                info += f"✓ 文件大小: {os.path.getsize(config_file)} 字节\n"
                info += f"✓ 最后修改: {time.ctime(os.path.getmtime(config_file))}\n"

                # 检查必要字段
                required_sections = ['plc_config', 'modbus_mapping', 'audio_config', 'ui_config']
                for section in required_sections:
                    if section in config_data:
                        info += f"✓ {section}\n"
                    else:
                        info += f"✗ {section} (配置缺失)\n"

                messagebox.showinfo("配置文件检查", info)
            except Exception as e:
                messagebox.showerror("配置文件错误", f"读取配置文件失败:\n{str(e)}")
        else:
            messagebox.showwarning("配置文件缺失", f"配置文件不存在: {config_file}\n请先保存设置以创建配置文件。")

    def generate_test_report(self):
        """生成测试报告"""
        report = "洗车机PLC监控系统测试报告\n"
        report += "=" * 50 + "\n"
        report += f"生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        # 系统信息
        report += "系统信息:\n"
        report += f"Python版本: {sys.version}\n"
        report += f"操作系统: {sys.platform}\n"
        report += f"音频系统可用: {'是' if AUDIO_AVAILABLE else '否'}\n\n"

        # 配置信息
        report += "配置信息:\n"
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                config_data = json.load(f)
                report += f"PLC IP: {config_data['plc_config']['ip_address']}\n"
                report += f"PLC端口: {config_data['plc_config']['port']}\n"
                report += f"音频启用: {'是' if config_data['audio_config']['audio_enabled'] else '否'}\n"
        except:
            report += "配置文件读取失败\n"

        # 保存报告
        report_file = f"test_report_{time.strftime('%Y%m%d_%H%M%S')}.txt"
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report)

            messagebox.showinfo("测试报告", f"测试报告已生成:\n{report_file}\n\n报告内容:\n{report}")
        except Exception as e:
            messagebox.showerror("保存失败", f"保存测试报告失败:\n{str(e)}")

    def clean_log_files(self):
        """清理日志文件"""
        log_files = ['plc_monitor.log']
        cleaned = []

        for log_file in log_files:
            if os.path.exists(log_file):
                try:
                    file_size = os.path.getsize(log_file)
                    os.remove(log_file)
                    cleaned.append(f"{log_file} ({file_size} 字节)")
                except Exception as e:
                    messagebox.showerror("清理失败", f"清理 {log_file} 失败:\n{str(e)}")
                    return

        if cleaned:
            messagebox.showinfo("清理完成", f"已清理以下日志文件:\n" + "\n".join(cleaned))
        else:
            messagebox.showinfo("无需清理", "没有找到需要清理的日志文件。")

    def save_settings(self):
        """保存设置"""
        try:
            # 处理窗口尺寸
            selected_size = self.window_size_var.get()
            if selected_size == '自定义...':
                try:
                    width = int(self.custom_width_var.get())
                    height = int(self.custom_height_var.get())
                    window_size = f"{width}x{height}"
                except ValueError:
                    messagebox.showerror("错误", "请输入有效的宽度和高度数字")
                    return
            else:
                window_size = selected_size

            # 收集所有设置
            new_config = {
                'plc_config': {
                    'ip_address': self.ip_var.get(),
                    'port': self.port_var.get(),
                    'unit_id': self.unit_id_var.get(),
                    'timeout': self.timeout_var.get(),
                    'retries': self.retries_var.get()
                },
                'modbus_mapping': {
                    'coils_start': self.coils_start_var.get(),
                    'inputs_start': self.inputs_start_var.get(),
                    'coil_count': self.coil_count_var.get(),
                    'input_count': self.input_count_var.get()
                },
                'audio_config': {
                    'audio_folder': self.audio_folder_var.get(),
                    'audio_enabled': self.audio_enabled_var.get()
                },
                'ui_config': {
                    'refresh_interval': self.refresh_interval_var.get(),
                    'window_size': window_size,
                    'show_address': self.show_address_var.get(),
                    'show_description': self.show_description_var.get()
                }
            }

            # 更新配置管理器
            self.config_manager.config = new_config

            if self.config_manager.save_config():
                messagebox.showinfo("成功", "配置已保存")

                # 通知主窗口配置已更改
                if self.on_config_changed:
                    self.on_config_changed(new_config)

                self.dialog.destroy()
            else:
                messagebox.showerror("错误", "保存配置失败")
        except Exception as e:
            messagebox.showerror("错误", f"保存设置时发生错误:\n{str(e)}")

    def reset_to_default(self):
        """恢复默认设置"""
        if messagebox.askyesno("确认", "确定要恢复默认设置吗？"):
            self.config_manager.config = self.config_manager.default_config.copy()
            self.dialog.destroy()
            if self.on_config_changed:
                self.on_config_changed(self.config_manager.config)
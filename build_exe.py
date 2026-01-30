# -*- coding: utf-8 -*-
"""
打包脚本
"""

import os
import shutil
import subprocess
import sys
import json


def build_exe():
    """打包为EXE"""

    print("正在打包洗车机PLC监控系统...")

    # 创建build目录
    if os.path.exists('build'):
        shutil.rmtree('build')
    os.makedirs('build', exist_ok=True)

    # 安装依赖
    print("安装依赖...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

    # 创建默认配置文件（如果不存在）
    config_file = 'config.json'
    if not os.path.exists(config_file):
        print("创建默认配置文件...")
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
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(default_config, f, indent=4, ensure_ascii=False)

    # 确保音频文件夹存在
    audio_folder = 'audio'
    if not os.path.exists(audio_folder):
        print("创建音频文件夹...")
        os.makedirs(audio_folder, exist_ok=True)
        # 创建空音频文件（占位）
        audio_files = {
            "与洗车机连接失败.mp3": "连接失败音频文件",
            "洗车机故障.mp3": "报警音频文件"
        }

        for filename, description in audio_files.items():
            filepath = os.path.join(audio_folder, filename)
            # 创建一个空的文本文件作为占位
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"这是一个占位文件，请替换为真正的音频文件: {description}\n")
                f.write(f"请将 {filename} 替换为同名的MP3音频文件\n")

    # 确保ico文件夹存在
    ico_folder = 'ico'
    if not os.path.exists(ico_folder):
        print(f"警告: {ico_folder} 文件夹不存在，请手动创建并添加图标文件")
        print(f"需要的图标文件: warning.ico (警告图标), image.jpg (程序图标)")
    else:
        print(f"发现 {ico_folder} 文件夹")
        # 检查必要图标文件
        required_files = {
            "warning.ico": "警告图标",
            "image.jpg": "程序图标"
        }
        for filename, description in required_files.items():
            filepath = os.path.join(ico_folder, filename)
            if os.path.exists(filepath):
                print(f"✓ 找到 {description}: {filename}")
            else:
                print(f"✗ 缺少 {description}: {filename}")

    # 使用PyInstaller打包
    print("使用PyInstaller打包...")

    # 获取绝对路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    audio_path = os.path.join(current_dir, audio_folder)
    config_path = os.path.join(current_dir, config_file)
    ico_path = os.path.join(current_dir, ico_folder) if os.path.exists(ico_folder) else None

    # 构建PyInstaller命令
    cmd = [
        'pyinstaller',
        '--onefile',
        '--windowed',
        '--name=洗车机PLC监控系统',
        f'--add-data={audio_path}{os.pathsep}audio',
        f'--add-data={config_path}{os.pathsep}.',
    ]

    # 添加图标文件夹（如果存在）
    if ico_path and os.path.exists(ico_path):
        cmd.append(f'--add-data={ico_path}{os.pathsep}ico')
        print(f"✓ 包含图标文件夹: {ico_path}")

    # 设置程序图标（使用image.jpg转换为的.ico文件）
    icon_file = 'image.jpg'
    icon_path = os.path.join(current_dir, ico_folder, icon_file) if ico_path else None
    if icon_path and os.path.exists(icon_path):
        # 检查是否是ico文件，如果不是，使用jpg文件（PyInstaller支持jpg转换为ico）
        cmd.append(f'--icon={icon_path}')
        print(f"✓ 设置程序图标: {icon_path}")
    else:
        print(f"✗ 未找到程序图标文件，将使用默认图标")

    # 添加其他参数
    cmd.extend([
        '--distpath=build',
        '--workpath=build_temp',
        '--specpath=build_temp',
        '--clean',
        'main.py'
    ])

    print(f"执行命令: {' '.join(cmd)}")

    try:
        subprocess.check_call(cmd)
        print("打包成功！")
    except subprocess.CalledProcessError as e:
        print(f"打包失败: {e}")

        # 尝试另一种方法：创建spec文件
        print("尝试使用spec文件打包...")
        try:
            # 创建spec文件
            icon_spec = ''
            if icon_path and os.path.exists(icon_path):
                icon_spec = f"icon='{icon_path}',"

            spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

import sys
import os
from PyInstaller.utils.hooks import collect_data_files

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('{audio_path}', 'audio'),
        ('{config_path}', '.'),
'''

            # 添加图标文件夹
            if ico_path and os.path.exists(ico_path):
                spec_content += f"        ('{ico_path}', 'ico'),\n"

            spec_content += f'''    ],
    hiddenimports=['pymodbus.client', 'pymodbus.exceptions', 'pygame'],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='洗车机PLC监控系统',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    {icon_spec}
)
'''
            spec_file = 'plc_monitor.spec'
            with open(spec_file, 'w', encoding='utf-8') as f:
                f.write(spec_content)

            # 使用spec文件打包
            subprocess.check_call(['pyinstaller', '--clean', spec_file])

            # 移动生成的文件到build目录
            if os.path.exists('dist/洗车机PLC监控系统.exe'):
                shutil.move('dist/洗车机PLC监控系统.exe', 'build/洗车机PLC监控系统.exe')
                shutil.rmtree('dist')
            if os.path.exists('build_temp'):
                shutil.rmtree('build_temp')

            print("使用spec文件打包成功！")
        except Exception as e2:
            print(f"使用spec文件打包也失败: {e2}")
            return False

    # 复制资源文件到build目录
    print("复制资源文件...")

    # 复制配置文件
    if os.path.exists(config_file):
        shutil.copy2(config_file, 'build/config.json')

    # 复制音频文件夹
    if os.path.exists(audio_folder):
        shutil.copytree(audio_folder, 'build/audio', dirs_exist_ok=True)

    # 复制图标文件夹
    if os.path.exists(ico_folder):
        shutil.copytree(ico_folder, 'build/ico', dirs_exist_ok=True)

    # 复制README和说明文档
    for file in ['README.md', 'requirements.txt']:
        if os.path.exists(file):
            shutil.copy2(file, f'build/{file}')

    # 清理临时文件
    for temp_dir in ['build_temp', '__pycache__', 'plc_monitor.spec']:
        if os.path.exists(temp_dir):
            if os.path.isdir(temp_dir):
                shutil.rmtree(temp_dir)
            else:
                os.remove(temp_dir)

    print("\n打包完成！")
    print("请将build目录下的所有文件复制到目标电脑使用。")
    print("主要文件包括：")
    print("  - 洗车机PLC监控系统.exe (主程序)")
    print("  - config.json (配置文件)")
    print("  - audio/ (音频文件目录)")
    print("  - ico/ (图标文件目录)")
    print("\n图标文件说明：")
    print("  - warning.ico: 警告图标，用于报警对话框")
    print("  - image.jpg: 程序主图标，显示在任务栏和窗口标题栏")
    print("\n注意：如果音频文件夹中是占位文件，请替换为真正的MP3音频文件！")

    return True


if __name__ == "__main__":
    build_exe()
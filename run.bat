@echo off
chcp 65001 >nul
echo 洗车机PLC监控系统
echo.

if exist "venv\Scripts\activate" (
    call venv\Scripts\activate
) else (
    echo 正在安装Python依赖...
    pip install -r requirements.txt
)

if not exist "config.json" (
    echo 正在创建配置文件...
    python create_config.py
)

echo 启动监控系统...
python main.py

pause
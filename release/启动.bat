@echo off
chcp 65001 > nul
echo S7-1200 MODBUS TCP 客户端
echo =========================
echo.
echo 1. 运行图形界面客户端
echo 2. 运行简单命令行测试
echo 3. 退出
echo.
choice /c 123 /n /m "请选择 (1-3): "

if errorlevel 3 goto :exit
if errorlevel 2 goto :simple_test
if errorlevel 1 goto :gui

:gui
echo 启动图形界面客户端...
modbus_client.exe
goto :end

:simple_test
echo 启动简单命令行测试...
python simple_test.py
goto :end

:exit
echo 退出程序
goto :end

:end
pause

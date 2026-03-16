@echo off
title Python Project Launcher

echo ===== 检查虚拟环境 =====

if exist venv\Scripts\python.exe (
    echo 虚拟环境已存在
    goto run
)

echo 未检测到虚拟环境
echo 请先安装依赖环境

if exist install_env.bat (
    echo 正在运行 install_env.bat ...
    call install_env.bat
) else (
    echo 未找到 install_env.bat
    echo 请先创建虚拟环境
    pause
    exit /b
)

:run
echo ===== 启动虚拟环境 =====
call venv\Scripts\activate

echo ===== 启动程序 =====
python main.py

echo ===== 程序已退出 =====
pause
@echo off
echo ===== 创建 Python 虚拟环境 =====

python -m venv venv

if not exist venv (
    echo 虚拟环境创建失败
    pause
    exit /b
)

echo ===== 激活虚拟环境 =====
call venv\Scripts\activate

echo ===== 升级 pip =====
python -m pip install --upgrade pip

echo ===== 安装依赖 =====
pip install -r requirements.txt

echo ===== 安装完成 =====

pip list

pause
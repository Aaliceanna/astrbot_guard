import psutil
import subprocess
import time
import smtplib
from email.mime.text import MIMEText
import socket
import os
import subprocess
import yaml
import win32gui
import win32process

with open("config.yaml", "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)
# ============================================================
# 调试开关
# ============================================================
DEBUG = config["debug"]   # True 输出详细日志，False 只输出正常信息
if config["useproxy"]:
    os.environ["HTTP_PROXY"] = "socks5://127.0.0.1:7890"
    os.environ["HTTPS_PROXY"] = "socks5://127.0.0.1:7890"

def now():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())

def debug(msg):
    if DEBUG:
        print(f"[DEBUG] {msg}")

# ============================================================
# AstrBot 配置
# ============================================================
Astrbot_port = config["astrbot"]["port"]
AstrBot_module = config["astrbot"]["modulename"]  
AstrBot_workdir = config["astrbot"]["workdir"]
restart_script = config["astrbot"]["restart"]

# 检测间隔
check_interval = config["check_interval"]

#启动等待
start_wait = config["start_time"]

# ============================================================
# 可选：邮件通知（QQ 邮箱）
# ============================================================
SMTP_SERVER = config["smtp"]["server"]
SMTP_PORT = config["smtp"]["port"]
SMTP_USER = config["smtp"]["user"]
SMTP_PASS = config["smtp"]["token"]
MAIL_TO = config["smtp"]["sender"]

#发送邮件
def send_mail(subject, content):
    try:
        msg = MIMEText(content, "plain", "utf-8")
        msg["From"] = SMTP_USER
        msg["To"] = MAIL_TO
        msg["Subject"] = subject

        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, [MAIL_TO], msg.as_string())

        print("[Mail] 邮件发送成功")
    except smtplib.SMTPAuthenticationError:
        print("[Mail] ❌ 认证失败：请检查 SMTP 用户名或授权码")
    except smtplib.SMTPConnectError:
        print("[Mail] ❌ 无法连接 SMTP 服务器")
    except smtplib.SMTPServerDisconnected:
        print("[Mail] ❌ SMTP 服务器断开连接（可能是授权码或频率限制）")
    except smtplib.SMTPException as e:
        print(f"[Mail] ❌ SMTP 其它错误: {e}")
    except Exception as e:
        print(f"[Mail] ❌ 未知错误: {e}")


# ============================================================
# 窗口检测
# ============================================================
def find_AstrBot_process():
    for p in psutil.process_iter(["name", "cmdline"]):
        try:
            if not p.info["cmdline"]:
                continue

            cmd = " ".join(p.info["cmdline"]).lower()
            debug(f"检查进程: PID={p.pid} CMD={cmd}")

            if "python" in cmd and "-m" in cmd and AstrBot_module in cmd:
                return p

        except Exception as e:
            debug(f"进程检测异常: {e}")
            
    return None

# ============================================================
# 反向ws检测
# ============================================================
def check_ws_alive(port=6199):
    """
    返回:
      tcp_ok  = 是否监听
      ws_ok   = 是否能成功握手（AstrBot 是否真正活着）
    """

    tcp_ok = False
    connect_ok = False

    # ---------------------------------------------------------
    # 1. TCP 检查：AstrBot 是否监听 6199
    # ---------------------------------------------------------
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex(("127.0.0.1", port))
        sock.close()

        if result == 0:
            tcp_ok = True
            print(f"[Port] {port} 可连接（TCP 正常）")
        else:
            print(f"[Port] {port} 不可连接")
            return tcp_ok, connect_ok

    except Exception as e:
        print(f"[Port] 检查异常: {e}")
        return tcp_ok, connect_ok

    # ---------------------------------------------------------
    # 2. ESTABLISHED 检查：AstrBot 是否卡死
    # ---------------------------------------------------------
    try:
        # 查询 netstat 中有关 6199 的记录
        cmd = 'netstat -ano | findstr 6199'
        output = subprocess.check_output(cmd, shell=True).decode(errors="ignore")

        # 查找 ESTABLISHED
        if "ESTABLISHED" in output:
            connect_ok = True
            print("[WS] 存在 ESTABLISHED（AstrBot <-> Napcat 已连接，未卡死）")
        else:
            print("[WS] 无 ESTABLISHED（AstrBot 可能卡死或无连接）")

    except Exception as e:
        print(f"[WS] ESTABLISHED 检查异常: {e}")

    return tcp_ok, connect_ok

# ============================================================
# 执行 restart.bat（你提供的脚本）
# ============================================================
def restart_AstrBot():
    print("[Watchdog] 执行 restart.bat 重启 AstrBot ...")
    script_path = os.path.join(AstrBot_workdir, restart_script)
    try:
        subprocess.Popen(
            script_path,
            cwd=AstrBot_workdir,
            shell=True
        )
        debug(f"执行脚本：{AstrBot_workdir}\\{restart_script}")
    except Exception as e:
        print(f"[Watchdog] 无法执行 restart.bat：{e}")

# ============================================================
# 进程检测
# ============================================================
def find_cmd_window(target_title):
    result = {"found": False}   # 用 dict 保存状态

    def callback(hwnd, _):
        title = win32gui.GetWindowText(hwnd)
        if title == target_title:
            result["found"] = True     # 记录结果
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            result["pid"] = pid
            # 如果想提前终止枚举，可以抛异常
            # raise StopIteration
        return True  # 必须 return True 才能继续枚举（EnumWindows 需要）

    try:
        win32gui.EnumWindows(callback, None)
    except StopIteration:  # 如果你选择用异常提前终止
        pass

    return result["found"],result["pid"]

def main():
    print("===========================================")
    print(" AstrBot Watchdog（反向 WS + Napcat 检测）已启动")
    print("===========================================")
    time.sleep(start_wait)
    while True:
        print(f"\n[{now()}] 检查 AstrBot 状态...")

        proc,pid = find_cmd_window(AstrBot_module)
        online,wsok = check_ws_alive(Astrbot_port)
        print (proc)
        print (online)
        print (wsok)

        if proc and online and wsok:
            print(f"[{now()}] ✓ AstrBot 运行正常（PID={pid}）")
        else:
            print(f"[{now()}] ✗ AstrBot 异常（卡死/掉线/进程异常）")

            restart_AstrBot()
            time.sleep(2)
            reason = ""

            if not proc:
                reason += "• AstrBot 进程不存在（进程已退出或崩溃）\n"

            if not online:
                reason += f"• AstrBot 端口 {} 未监听（TCP 连接失败）\n"

            if online and not wsok:
                reason += "• AstrBot 端口存在，但 WebSocket 握手失败（AstrBot 卡死）\n"

            if reason == "":
                reason = "• 未知原因，监控判定异常"
            if config["smtp"]["enable"]:
                send_mail(
                    "AstrBot Watchdog 自动重启通知",
                    f"检测到 AstrBot 状态异常，已于 {now()} 自动重启。\n\n"
                    f"异常详情：\n{reason}\n"
                    "此邮件为自动通知，请注意查看 AstrBot 运行状态。"
                )

        time.sleep(check_interval)

if __name__ == "__main__":
    main()

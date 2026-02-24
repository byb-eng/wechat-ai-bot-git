"""
bot.py — 主程序（视觉进阶版）
"""

import time
import random
import logging
import threading
from collections import deque
import pyperclip
import pyautogui
from PIL import ImageGrab

from ocr import extract_last_user_message  # 保留它，仅用作触发器！
from ai import get_ai_reply
from db import get_history, save_message, clear_old_history, clear_all_history
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

_seen: dict[str, deque] = {}
_replying: dict[str, bool] = {}


def send_reply(reply: str, cfg: Config):
    # 此处代码未变...
    screen_w, screen_h = pyautogui.size()
    input_x = cfg.INPUT_BOX_X if cfg.INPUT_BOX_X else screen_w // 2
    input_y = cfg.INPUT_BOX_Y if cfg.INPUT_BOX_Y else int(screen_h * 0.92)

    pyautogui.click(input_x, input_y)
    time.sleep(0.4)
    pyautogui.click(input_x, input_y)
    time.sleep(0.3)

    pyperclip.copy(reply)
    time.sleep(0.2)
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(0.4)

    if getattr(cfg, "SEND_WITH_CTRL_ENTER", False):
        pyautogui.hotkey('ctrl', 'enter')
    else:
        pyautogui.press('enter')

    log.info(f"[发送] {reply}")


def handle_new_message(who: str, screenshot, cfg: Config):
    """注意：这里接收的不再是文本，而是 screenshot 对象"""
    _replying[who] = True
    try:
        log.info(f"[处理线程] 正在将 {who} 的截图发给 Vision 模型...")
        history = get_history(who, cfg)

        try:
            # 返回的是 AI 认出的文字 和 它的回复
            real_user_text, reply = get_ai_reply(screenshot, history, who, cfg)
        except Exception as e:
            log.error(f"[Vision AI错误] {e}")
            return

        if not reply:
            return
            
        # 此时才把真正精准的对方发言存入数据库，保证历史记录的准确性！
        save_message(who, "user", real_user_text)

        delay = len(reply) * cfg.TYPING_SPEED + random.uniform(0.5, 2.0)
        delay = min(delay, cfg.MAX_DELAY)
        log.info(f"[延迟] {delay:.1f}s")
        time.sleep(delay)

        send_reply(reply, cfg)
        save_message(who, "assistant", reply)

    finally:
        time.sleep(3)
        _replying[who] = False


def cleanup_loop():
    # 此处代码未变...
    while True:
        time.sleep(6 * 3600)
        clear_old_history()


def main():
    cfg = Config()

    # 👇 新增这一行：每次启动，先强制清除所有记忆！
    clear_all_history()

    if not cfg.LISTEN_LIST:
        print("⚠️  请在 config.py 里填写 LISTEN_LIST")
        return
    # 下面的代码保持不变...

    for who in cfg.LISTEN_LIST:
        _seen[who]     = deque(maxlen=50)
        _replying[who] = False

    log.info("=" * 50)
    log.info("  微信 Vision AI 机器人启动")
    log.info(f"  监听: {cfg.LISTEN_LIST}")
    log.info(f"  截图区域: {cfg.CHAT_REGION}")
    log.info("=" * 50)

    threading.Thread(target=cleanup_loop, daemon=True).start()

    for i in range(5, 0, -1):
        print(f"  {i}秒后开始监听...", end="\r")
        time.sleep(1)
    print("开始监听！          ")

    loop_count = 0
    try:
        while True:
            loop_count += 1

            for who in cfg.LISTEN_LIST:

                if _replying.get(who):
                    continue

                try:
                    screenshot = ImageGrab.grab(bbox=cfg.CHAT_REGION)
                except OSError as e:
                    log.error(f"[截图失败] {e}")
                    time.sleep(1)
                    continue

                # =========================================================
                # 【关键逻辑】依然用你本地的 OCR 提取文字。
                # 哪怕它把"天"识别成"夭"也无所谓，因为我们只用它来判断：
                # "这行错乱的字，我刚才处理过没有？" 
                # =========================================================
                trigger_msg = extract_last_user_message(screenshot)

                if not trigger_msg:
                    continue

                if trigger_msg in _seen[who]:
                    continue

                _seen[who].append(trigger_msg)
                log.info(f"[循环{loop_count}] 📸 画面变动触发 Vision! (触发词: {repr(trigger_msg)})")

                # 注意：传给线程的是 screenshot (图片)！
                threading.Thread(
                    target=handle_new_message,
                    args=(who, screenshot, cfg),
                    daemon=True
                ).start()

            time.sleep(cfg.POLL_INTERVAL)

    except KeyboardInterrupt:
        log.info("退出")


if __name__ == "__main__":
    main()
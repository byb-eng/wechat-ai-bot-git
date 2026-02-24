"""
calibrate.py — 屏幕坐标校准工具
重要：校准前先把 Windows 显示缩放改成 100%
"""

import time
import pyautogui
from PIL import ImageGrab


def main():
    print("=" * 55)
    print("  微信坐标校准工具")
    print("=" * 55)
    print()

    # 检查屏幕缩放警告
    screen_w, screen_h = pyautogui.size()
    print(f"当前屏幕分辨率（pyautogui检测）: {screen_w} x {screen_h}")
    print()
    print("⚠️  重要提示：")
    print("  如果你用的是 2K/4K 高分屏且 Windows 缩放不是 100%，")
    print("  坐标会有偏差！建议先把缩放改成 100% 再校准。")
    print("  右键桌面 → 显示设置 → 缩放 → 改成 100%")
    print()

    input("准备好了按 Enter 开始...")
    print()

    # 校准聊天区域左上角
    print(">>> 把鼠标移到【聊天内容区域左上角】（消息气泡最左上方），按 Enter")
    input()
    x1, y1 = pyautogui.position()
    print(f"    ✅ 左上角: ({x1}, {y1})")

    # 校准聊天区域右下角
    print()
    print(">>> 把鼠标移到【聊天内容区域右下角】（输入框上方），按 Enter")
    input()
    x2, y2 = pyautogui.position()
    print(f"    ✅ 右下角: ({x2}, {y2})")

    # 校准输入框
    print()
    print(">>> 把鼠标移到【输入框正中间】，按 Enter")
    input()
    ix, iy = pyautogui.position()
    print(f"    ✅ 输入框: ({ix}, {iy})")

    # 截图预览
    print()
    print("正在截取聊天区域预览...")
    screenshot = ImageGrab.grab(bbox=(x1, y1, x2, y2))
    screenshot.save("calibrate_preview.png")
    print("已保存预览图: calibrate_preview.png")
    print("请打开这张图确认截的是微信聊天内容区域")
    print()

    region_str = f"({x1}, {y1}, {x2}, {y2})"
    print("校准结果：")
    print(f"  CHAT_REGION  = {region_str}")
    print(f"  INPUT_BOX_X  = {ix}")
    print(f"  INPUT_BOX_Y  = {iy}")
    print()

    confirm = input("自动写入 config.py？(y/N): ").strip().lower()
    if confirm == 'y':
        with open("config.py", "r", encoding="utf-8") as f:
            content = f.read()

        # 替换坐标（支持任意旧值）
        import re
        content = re.sub(
            r'CHAT_REGION\s*=\s*\([\d\s,]+\)',
            f'CHAT_REGION = {region_str}',
            content
        )
        content = re.sub(
            r'INPUT_BOX_X\s*=\s*\S+',
            f'INPUT_BOX_X = {ix}',
            content
        )
        content = re.sub(
            r'INPUT_BOX_Y\s*=\s*\S+',
            f'INPUT_BOX_Y = {iy}',
            content
        )

        with open("config.py", "w", encoding="utf-8") as f:
            f.write(content)

        print("✅ config.py 已更新！")
    else:
        print("请手动把上面的值填入 config.py")


if __name__ == "__main__":
    main()
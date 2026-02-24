"""
ocr.py — 修复标点符号识别问题
"""

import re
import logging
import numpy as np
from PIL import Image

log = logging.getLogger(__name__)
_reader = None

TIME_PATTERN = re.compile(
    r'^\d{1,2}\s*[:：]\s*\d{2}$'          # 纯时间 21:14
    r'|^\d{4}\s*[年/-]'                    # 年份
    r'|^(昨天|今天|星期|上午|下午|早上|晚上|凌晨)\s*\d'
    r'|(拍了拍|撤回了|加入群聊|邀请.*加入|recalled a message)'
)


def _get_reader():
    global _reader
    if _reader is None:
        import easyocr
        log.info("[OCR] 加载模型...")
        _reader = easyocr.Reader(['ch_sim', 'en'], gpu=False, verbose=False)
        log.info("[OCR] 模型加载完成")
    return _reader


def extract_last_user_message(screenshot: Image.Image) -> str | None:
    """
    提取对方最新一条完整消息。
    对方 left_x ≈ 85，分界线取 250（宽松一点，避免标点被误过滤）。
    """
    try:
        reader = _get_reader()
        img_array = np.array(screenshot)
        results = reader.readtext(img_array, detail=1)

        if not results:
            return None

        user_blocks = []

        for (box, text, conf) in results:
            text = text.strip()
            if not text:
                continue

            # 置信度放宽到 0.3，避免带标点的文字被丢掉
            if conf < 0.3:
                continue

            # 过滤时间戳和系统消息
            if TIME_PATTERN.search(text):
                continue

            left_x   = min(p[0] for p in box)
            top_y    = min(p[1] for p in box)
            bottom_y = max(p[1] for p in box)
            right_x  = max(p[0] for p in box)

            # 分界线放宽到 250，兼容标点符号识别偏移
            if left_x > 250:
                continue

            # 过滤掉太短又像噪点的块（单个标点或乱码）
            # 但保留正常带标点的文字
            clean = re.sub(r'[^\w\u4e00-\u9fff]', '', text)
            if len(clean) == 0:
                continue

            user_blocks.append({
                "text":     text,
                "left_x":   left_x,
                "top_y":    top_y,
                "bottom_y": bottom_y,
            })

        if not user_blocks:
            return None

        user_blocks.sort(key=lambda b: b["top_y"])

        # 从最下方往上合并同一气泡
        last = user_blocks[-1]
        bubble = [last]

        for b in reversed(user_blocks[:-1]):
            gap = bubble[0]["top_y"] - b["bottom_y"]
            if gap < 50:
                bubble.insert(0, b)
            else:
                break

        bubble.sort(key=lambda b: b["top_y"])
        message = "".join(b["text"] for b in bubble).strip()

        return message if message else None

    except Exception as e:
        log.error(f"[OCR错误] {e}")
        return None
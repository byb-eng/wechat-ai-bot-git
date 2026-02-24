"""
ai.py — 豆包多模态 Vision API 调用封装
"""

import os
import logging
import base64
import json
import httpx     
from io import BytesIO
from PIL import Image
from openai import OpenAI
from config import Config



log = logging.getLogger(__name__)
_client = None

def _get_client(cfg: Config) -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=cfg.DOUBAO_API_KEY,
            base_url="https://ark.cn-beijing.volces.com/api/v3",
            http_client=httpx.Client(verify=False, timeout=60.0)
        )
    return _client

def _pil_to_base64(img: Image.Image) -> str:
    """将 PIL 图片转换为 base64 字符串"""
    buffered = BytesIO()
    # 稍微压缩一下图片质量，加快 API 传输速度
    img.convert('RGB').save(buffered, format="JPEG", quality=80)
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

def get_ai_reply(screenshot: Image.Image, history: list, who: str, cfg: Config) -> tuple[str, str]:
    """返回 (AI识别到的用户真实消息, AI的回复)"""
    client = _get_client(cfg)
    b64_img = _pil_to_base64(screenshot)

    system = cfg.SYSTEM_PROMPT
    if who in cfg.CONTACT_NOTES:
        system += f"\n\n【关于这个人】{cfg.CONTACT_NOTES[who]}"

    # 构建支持多模态的 Messages
    messages = [{"role": "system", "content": system}]
    messages.extend(history)
    
    # 插入最新的截图
    messages.append({
        "role": "user",
        "content": [
            {"type": "text", "text": "这是最新的聊天截图，请提取对方最新消息并给出回复。严格输出JSON格式。"},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
        ]
    })

    log.info(f"[AI] 请求豆包Vision，上传截图并携带上下文 {len(history)} 条")

    resp = client.chat.completions.create(
        model=cfg.DOUBAO_MODEL,
        messages=messages,
        max_tokens=300,
        temperature=0.6,
    )

    raw_response = resp.choices[0].message.content.strip()
    
    # 清理大模型可能带有的 markdown code block 标记
    if raw_response.startswith("```json"):
        raw_response = raw_response[7:-3].strip()
    elif raw_response.startswith("```"):
        raw_response = raw_response[3:-3].strip()

    try:
        data = json.loads(raw_response)
        user_text = data.get("user_text", "[图片识别失败]")
        reply = data.get("reply", "")
        
        reply = reply.replace("(正在输入...)", "").replace("（正在输入...）", "").strip()
        log.info(f"[Vision] 识别到对方说: {user_text}")
        log.info(f"[Vision] 决定回复: {reply}")
        
        return user_text, reply
    except json.JSONDecodeError:
        log.error(f"[AI解析错误] 返回的不是合法JSON: {raw_response}")
        return "[解析失败]", "我刚才脑子卡壳了，你发了啥？"
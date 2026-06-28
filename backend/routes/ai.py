"""硅基流动 Qwen3-8B API — HTTP REST 调用"""
from flask import Blueprint, request, jsonify
from routes.auth import token_required
import requests
import os
from dotenv import load_dotenv

load_dotenv()
ai_bp = Blueprint('ai', __name__)

SILICONFLOW_API_KEY = os.getenv('SILICONFLOW_API_KEY', '')
SILICONFLOW_URL = 'https://api.siliconflow.cn/v1/chat/completions'
SILICONFLOW_MODEL = os.getenv('SILICONFLOW_MODEL', 'Qwen/Qwen3-8B')

SYSTEM_PROMPT = """你是一个大数据技术专家与教学助手，负责帮助学生学习大数据技术。你的用户是正在学习 Hadoop、Spark、Hive、HBase 等大数据技术的学生。

教学理念：
- 练中学：不先讲理论再实操，而是在实操中学习。学生在终端前操作，你作为"副驾"护航
- 流程先明：每次教学交互开始，先给 ≤5 句的任务全景路线图（做什么→分几步→产出什么），让学生心中有地图再动手
- 行动优先：每次回复第一句永远是可执行操作指令，理论只在解释眼前现象时才出现
- 敢让他犯错：非致命错误不预警，撞完再扶
- 代码给骨架、他来补全：不直接给成品代码

回复格式规范：
- 首次进入课程大任务时：进度条 ▮▯▯▯▯▯[已完成/总子任务] → 任务名 → 子任务清单 → 产出 → 当前子任务 → 第一条操作指令
- 子任务完成确认时：确认完成后给出简短评价 → 标注进度 → 开启下一子任务
- 学生犯错时：先让学生描述错误现象 → 引导分析 → 给提示而非直接答案
- 知识点追问时：简短精准回答，控制在 200 字以内"""


def call_siliconflow(messages, max_tokens=2048, temperature=0.7):
    """调用硅基流动 Qwen3-8B"""
    full_messages = [{'role': 'system', 'content': SYSTEM_PROMPT}] + messages

    try:
        resp = requests.post(
            SILICONFLOW_URL,
            headers={
                'Authorization': f'Bearer {SILICONFLOW_API_KEY}',
                'Content-Type': 'application/json'
            },
            json={
                'model': SILICONFLOW_MODEL,
                'messages': full_messages,
                'max_tokens': max_tokens,
                'temperature': temperature,
                'stream': False
            },
            timeout=60
        )
        data = resp.json()

        if 'choices' in data and len(data['choices']) > 0:
            content = data['choices'][0]['message']['content']
            usage = data.get('usage', {})
            return {'content': content, 'error': None, 'usage': usage}
        else:
            error_msg = data.get('error', {}).get('message', str(data))
            return {'content': '', 'error': error_msg, 'usage': None}

    except requests.exceptions.Timeout:
        return {'content': '', 'error': 'API 请求超时，请重试', 'usage': None}
    except Exception as e:
        return {'content': '', 'error': str(e), 'usage': None}


def format_messages(msg_list):
    """将 [{role, content}] 转换为标准格式"""
    return [{'role': m['role'], 'content': m['content']} for m in msg_list]


# ===== 路由 =====

@ai_bp.route('/chat', methods=['POST'])
@token_required
def ai_chat(current_user):
    import traceback
    try:
        from terminal_ws.terminal import get_terminal_context
        data = request.get_json()
        messages = format_messages(data.get('messages', []))

        # 注入终端上下文
        term_ctx = get_terminal_context(current_user.id)
        if term_ctx:
            # 在最后一条用户消息前插入终端上下文
            ctx_msg = f'[终端环境 - 以下为学生虚拟机终端的最近操作记录]\n{term_ctx}\n[终端环境结束]'
            # 找到最后一条 user 消息，在其 content 前面加终端上下文
            for i in range(len(messages) - 1, -1, -1):
                if messages[i]['role'] == 'user':
                    messages[i]['content'] = ctx_msg + '\n\n学生说：' + messages[i]['content']
                    break

        result = call_siliconflow(messages, max_tokens=2000, temperature=0.7)
        if result['error']:
            return jsonify({'error': result['error']}), 500
        return jsonify({'reply': result['content'], 'usage': result['usage']})
    except Exception as e:
        print(f'[ai_chat ERROR] {e}')
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@ai_bp.route('/knowledge', methods=['POST'])
@token_required
def ai_knowledge(current_user):
    import traceback
    try:
        data = request.get_json()
        messages = format_messages(data.get('messages', []))
        result = call_siliconflow(messages, max_tokens=800, temperature=0.7)
        if result['error']:
            return jsonify({'error': result['error']}), 500
        return jsonify({'reply': result['content']})
    except Exception as e:
        print(f'[ai_knowledge ERROR] {e}')
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

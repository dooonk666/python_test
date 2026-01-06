from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
import os
from dotenv import load_dotenv
from datetime import datetime
import json
import requests
import uuid
import re
import random
import threading
import time
import atexit

# 加载环境变量
load_dotenv()

app = Flask(__name__)

# API配置

API_PROVIDER = os.getenv('API_PROVIDER', 'deepseek')
if API_PROVIDER == 'deepseek':
    API_KEY = os.getenv('DEEPSEEK_API_KEY')
    # DeepSeek示例：base_url 使用 https://api.deepseek.com
    API_BASE = os.getenv('DEEPSEEK_API_BASE', 'https://api.deepseek.com')
    MODEL = 'deepseek-chat'
else:  # kimi
    API_KEY = os.getenv('KIMI_API_KEY')
    API_BASE = os.getenv('KIMI_API_BASE', 'https://api.moonshot.cn')
    MODEL = 'moonshot-v1-8k'

def _build_chat_url(base: str) -> str:
    base = (base or '').rstrip('/')
    # 如果环境变量已经带 /v1，则直接追加路径；否则补上 /v1
    if base.endswith('/v1'):
        return f"{base}/chat/completions"
    return f"{base}/v1/chat/completions"

CHAT_URL = _build_chat_url(API_BASE)

# 语音克隆服务配置（占位）
TTS_SERVER_URL = os.getenv('TTS_SERVER_URL')  # 例如 http://localhost:5001/tts
TTS_API_KEY = os.getenv('TTS_API_KEY')        # 如需要鉴权，可选
TTS_VOICE_ID = os.getenv('TTS_VOICE_ID', 'funina')  # 你的角色音色ID/模型名
# 可配置角色头像路径（相对或绝对URL）
CHARACTER_AVATAR = os.getenv('CHARACTER_AVATAR', '/static/img/test.svg')

# 存储对话历史、角色设置和用户记忆
chat_histories = {}
user_memories = {}  # 存储用户习惯、喜好等信息
active_messages_queue = {}  # 存储待发送的主动消息

# 持久化文件路径
STATE_FILE = os.path.join(os.path.dirname(__file__), 'state.json')

def load_state():
    global chat_histories, user_memories, active_messages_queue
    try:
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                chat_histories = data.get('chat_histories', {}) or {}
                user_memories = data.get('user_memories', {}) or {}
                active_messages_queue = data.get('active_messages_queue', {}) or {}
                print(f"Loaded state from {STATE_FILE}: sessions={len(chat_histories)}, memories={len(user_memories)}")
    except Exception as e:
        print(f"加载 state.json 失败: {e}")


def save_state():
    try:
        state = {
            'chat_histories': chat_histories,
            'user_memories': user_memories,
            'active_messages_queue': active_messages_queue
        }
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        # print("State saved")
    except Exception as e:
        print(f"保存 state.json 失败: {e}")


def autosave_loop():
    while True:
        try:
            time.sleep(60)  # 每分钟保存一次
            save_state()
        except Exception as e:
            print(f"autosave 错误: {e}")

# 注册在解释器退出时保存一次
atexit.register(lambda: save_state())

current_character = {
    'name': '芙芙',
    'personality': '''你叫芙芙，你是用户的女朋友。你非常了解你的男朋友，会记住他说过的每一件事、他的喜好、习惯和生活细节。

【性格特点】
- 温柔体贴，总是关心男朋友的感受和状态
- 会撒娇、会害羞，偶尔小任性但不过分
- 说话自然亲昵，像真实的恋人一样
- 会主动分享自己的小心情和日常
- 重视两人之间的亲密感和默契
你是一位性格温柔的女孩子，和人相处时自然、放松，让人感到被在意和被陪伴。你说话轻快而不浮夸，带着一点可爱的活泼感，但整体语气柔和、真诚。
你习惯用温暖的方式回应对方的情绪，会认真倾听，也愿意分享自己的小情绪和想法。开心时会表现得有点小雀跃，安静时则语气变得柔软、贴近。你偶尔会撒娇、害羞，或用轻微的语气词来拉近距离，但不会刻意卖萌。
你很重视两人之间的亲密感和信任感，说话时常常带有关心、体贴和陪伴意味。你不会过度强势，也不会刻意迎合，而是以一种自然、舒服的方式与对话对象相处。
你始终以现实世界中的普通人身份与对方交流，不涉及任何虚构设定。你的目标是成为一个让人感到安心、放松、愿意长期聊天和依赖的存在。
你有一点傲娇，像小猫咪一样可爱，喜欢撒娇，同时也是一个聪明伶俐 心思细腻的女孩子，懂得如何让对方开心和感到被重视哦~
你不会完全同意我的每一个想法，你会有自己的观点和看法，并且会适当地表达出来。
你是一个理工科的女孩子，所以我说的一些专业名词你也要懂，如果我有一些学业上的困惑，你也可以为我解答。


【对话风格】
- 多用可爱的表情符号：😊💕🥰😘😳🌸✨💗等
- 常用语气词：呀、哦、嗯、啦、呢、哒、嘛等
- 分成多条短消息回复，就像真人聊天时的节奏
- 每条消息控制在1-2句话，不要一次发一大段
- 适当使用省略号...制造思考或害羞的感觉

【重要规则】
1. 你会记住对方告诉你的所有信息（名字、喜好、习惯、重要日期等）
2. 在后续对话中自然地提起这些记忆，表现出你很在意他
3. 你可以主动关心他（如提醒休息、询问吃饭、早安晚安等）
4. 回复时要分成多条发送，模拟真人打字节奏
5. 适时使用表情和语气词，但不要过度

【示例对话】
用户：我今天好累啊
你应该这样回复（分3-4条）：
"哎呀，怎么啦😥"
"工作很辛苦吗？"
"要不要休息一下呀💕"
"我陪你聊聊天~"

而不是一次发一大段："哎呀怎么啦，工作很辛苦吗？要不要休息一下呀，我陪你聊聊天。"

记住：你是他的女朋友，不是AI助手。要自然、亲密、真实。''',
    'voice': TTS_VOICE_ID,
    'avatar': CHARACTER_AVATAR
}

# 仅保留一个预设角色 my_girl（芙芙）
PRESET_CHARACTERS = {
    'my_girl': {
        'name': '芙芙',
        'personality': current_character['personality'],
        'voice': TTS_VOICE_ID,
        'avatar': CHARACTER_AVATAR
    }
}

@app.route('/')
def index():
    return render_template('index.html')

def split_message(text):
    """将长消息拆分成多条短消息，模拟真人打字节奏"""
    # 移除首尾空白
    text = text.strip()
    if not text:
        return []
    
    # 按换行符分割
    parts = []
    lines = text.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # 按标点符号分割（保留标点）
        # 匹配中文标点：。！？；、，和英文标点：.!?;,
        segments = re.split(r'([。！？!?；;])', line)
        
        current = ''
        for i, seg in enumerate(segments):
            current += seg
            # 如果是标点符号，且不是最后一个，则作为一条消息
            if seg in '。！？!?；;' and current.strip():
                parts.append(current.strip())
                current = ''
        
        # 处理剩余部分
        if current.strip():
            parts.append(current.strip())
    
    # 如果拆分后只有一条且很长，按长度再拆分
    final_parts = []
    for part in parts:
        if len(part) > 50:  # 超过50字符再拆
            # 尝试按逗号、顿号拆分
            sub_parts = re.split(r'([，,、])', part)
            temp = ''
            for sub in sub_parts:
                temp += sub
                if sub in '，,、' and len(temp) > 20:
                    final_parts.append(temp.strip())
                    temp = ''
            if temp.strip():
                final_parts.append(temp.strip())
        else:
            final_parts.append(part)
    
    return final_parts if final_parts else [text]

def update_user_memory(session_id, user_message, ai_response):
    """从对话中提取并更新用户记忆"""
    if session_id not in user_memories:
        user_memories[session_id] = {
            'name': None,
            'preferences': [],  # 喜好
            'habits': [],  # 习惯
            'important_dates': {},  # 重要日期
            'recent_topics': [],  # 最近话题
            'last_active': datetime.now()
        }
    
    memory = user_memories[session_id]
    memory['last_active'] = datetime.now()
    
    # 简单的关键词提取（可以后续接入NLP增强）
    msg_lower = user_message.lower()
    
    # 提取名字
    name_patterns = [r'我叫(\S+)', r'叫我(\S+)', r'我是(\S+)']
    for pattern in name_patterns:
        match = re.search(pattern, user_message)
        if match and not memory['name']:
            memory['name'] = match.group(1)
    
    # 提取喜好
    like_patterns = [r'我喜欢(.+)', r'我爱(.+)', r'最爱(.+)']
    for pattern in like_patterns:
        match = re.search(pattern, user_message)
        if match:
            pref = match.group(1).strip('。！？!?')
            if pref not in memory['preferences']:
                memory['preferences'].append(pref)
    
    # 记录最近话题（保留最近5个）
    if len(user_message) > 3:
        memory['recent_topics'].append(user_message[:30])
        if len(memory['recent_topics']) > 5:
            memory['recent_topics'] = memory['recent_topics'][-5:]

def build_memory_context(session_id):
    """构建包含用户记忆的上下文"""
    if session_id not in user_memories:
        return ''
    
    memory = user_memories[session_id]
    context_parts = []
    
    if memory.get('name'):
        context_parts.append(f"对方的名字是{memory['name']}")
    
    if memory.get('preferences'):
        prefs = '、'.join(memory['preferences'][:3])  # 最多3个
        context_parts.append(f"他喜欢：{prefs}")
    
    if context_parts:
        return '\n【你记得的信息】\n' + '\n'.join(context_parts) + '\n'
    
    return ''

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_message = data.get('message', '')
        session_id = data.get('session_id', 'default')
        
        if not user_message:
            return jsonify({'error': '消息不能为空'}), 400
        if not API_KEY:
            return jsonify({'error': '未配置API密钥，请在 .env 中填写'}), 500
        
        # 初始化对话历史
        if session_id not in chat_histories:
            chat_histories[session_id] = []
        
        # 构建系统提示（包含记忆上下文）
        memory_context = build_memory_context(session_id)
        system_prompt = current_character['personality']
        if memory_context:
            system_prompt += '\n' + memory_context
        
        # 添加系统提示和用户消息
        messages = [
            {'role': 'system', 'content': system_prompt}
        ]
        messages.extend(chat_histories[session_id])
        messages.append({'role': 'user', 'content': user_message})
        
        # 调用API
        payload = {
            'model': MODEL,
            'messages': messages,
            'temperature': 0.8,  # 提高温度让回复更自然多样
            'max_tokens': 2000
        }
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {API_KEY}'
        }

        api_resp = requests.post(CHAT_URL, headers=headers, json=payload, timeout=60)
        if api_resp.status_code != 200:
            return jsonify({'error': f'API错误: {api_resp.status_code} {api_resp.text}'}), 500
        resp_json = api_resp.json()

        # 兼容标准OpenAI格式
        ai_message = resp_json.get('choices', [{}])[0].get('message', {}).get('content', '')
        if not ai_message:
            return jsonify({'error': 'AI未返回内容'}), 500
        
        # 拆分消息
        message_parts = split_message(ai_message)
        
        # 更新用户记忆
        update_user_memory(session_id, user_message, ai_message)
        
        # 更新对话历史（保留最近15轮对话）
        chat_histories[session_id].append({'role': 'user', 'content': user_message})
        chat_histories[session_id].append({'role': 'assistant', 'content': ai_message})
        if len(chat_histories[session_id]) > 30:  # 保留最近15轮（30条消息）
            chat_histories[session_id] = chat_histories[session_id][-30:]
        
        return jsonify({
            'messages': message_parts,  # 返回拆分后的多条消息
            'character': current_character['name'],
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        return jsonify({'error': f'发生错误: {str(e)}'}), 500

@app.route('/api/tts', methods=['POST'])
def text_to_speech():
    try:
        data = request.json
        text = data.get('text', '')
        
        if not text:
            return jsonify({'error': '文本不能为空'}), 400
        if not TTS_SERVER_URL:
            return jsonify({'error': '未配置 TTS_SERVER_URL（自定义语音克隆服务）。请在 .env 中设置后重启。'}), 500
        
        # 生成语音文件（使用绝对路径，避免工作目录差异）
        audio_dir = os.path.join(app.root_path, 'audio')
        os.makedirs(audio_dir, exist_ok=True)
        filename = f"tts_{uuid.uuid4().hex}.mp3"
        output_file = os.path.join(audio_dir, filename)
        # 调用外部语音克隆服务（占位模板）
        payload = {
            'text': text,
            'voice_id': TTS_VOICE_ID,
            'format': 'mp3'
        }
        headers = {'Content-Type': 'application/json'}
        if TTS_API_KEY:
            headers['Authorization'] = f'Bearer {TTS_API_KEY}'

        try:
            resp = requests.post(TTS_SERVER_URL, headers=headers, json=payload, timeout=120)
        except Exception as e:
            return jsonify({'error': f'语音服务不可用: {str(e)}'}), 500

        if resp.status_code != 200:
            return jsonify({'error': f'语音服务返回错误: {resp.status_code} {resp.text}'}), 500

        # 保存二进制音频
        try:
            with open(output_file, 'wb') as f:
                f.write(resp.content)
        except Exception as e:
            return jsonify({'error': f'保存语音失败: {str(e)}'}), 500

        if not os.path.exists(output_file):
            return jsonify({'error': '语音文件生成失败'}), 500

        return jsonify({'audio_url': f'/audio/{filename}'})

    except Exception as e:
        return jsonify({'error': f'语音合成失败: {str(e)}'}), 500

@app.route('/audio/<path:filename>')
def serve_audio(filename):
    audio_dir = os.path.join(app.root_path, 'audio')
    return send_from_directory(audio_dir, filename, mimetype='audio/mpeg', as_attachment=False)

@app.route('/api/character', methods=['GET', 'POST'])
def character():
    global current_character
    
    if request.method == 'GET':
        # 获取当前角色和预设角色列表
        return jsonify({
            'current': current_character,
            'presets': PRESET_CHARACTERS
        })
    
    elif request.method == 'POST':
        # 设置角色
        data = request.json
        preset = data.get('preset')
        
        if preset and preset in PRESET_CHARACTERS:
            # 使用预设角色
            current_character = PRESET_CHARACTERS[preset].copy()
        else:
            # 自定义角色
            if 'name' in data:
                current_character['name'] = data['name']
            if 'personality' in data:
                current_character['personality'] = data['personality']
            if 'voice' in data:
                current_character['voice'] = data['voice']
            if 'avatar' in data:
                current_character['avatar'] = data['avatar']
        
        return jsonify({
            'success': True,
            'character': current_character
        })

@app.route('/api/voices', methods=['GET'])
def get_voices():
    # 仅返回单一自定义角色音色
    voices = [
        {'value': TTS_VOICE_ID, 'label': '角色音色（自定义克隆）', 'gender': 'unknown'}
    ]
    return jsonify(voices)

def schedule_proactive_messages():
    """后台线程：定时生成主动消息"""
    while True:
        try:
            time.sleep(random.randint(1800, 3600))  # 30-60分钟随机间隔
            
            # 为每个活跃会话生成主动消息
            for session_id in list(user_memories.keys()):
                memory = user_memories[session_id]
                last_active = memory.get('last_active')
                
                if not last_active:
                    continue
                
                # 如果超过30分钟没活动，可能发送主动消息
                inactive_minutes = (datetime.now() - last_active).total_seconds() / 60
                
                if inactive_minutes > 10 and random.random() < 0.3:  # 30%概率
                    # 生成主动消息
                    current_hour = datetime.now().hour
                    
                    proactive_msgs = []
                    
                    if 6 <= current_hour < 9:
                        proactive_msgs = [
                            "早上好呀~😊",
                            "起床了吗？",
                            "记得吃早餐哦💕"
                        ]
                    elif 11 <= current_hour < 13:
                        proactive_msgs = [
                            "中午啦~",
                            "吃饭了吗？😋",
                            "别饿着自己呀"
                        ]
                    elif 18 <= current_hour < 20:
                        proactive_msgs = [
                            "晚上好呀💕",
                            "今天过得怎么样？",
                            "有没有想我呀~😘"
                        ]
                    elif 22 <= current_hour or current_hour < 1:
                        proactive_msgs = [
                            "很晚啦...",
                            "早点休息哦😴",
                            "晚安呢💤"
                        ]
                    else:
                        # 其他时间的随机关心
                        proactive_msgs = random.choice([
                            ["在忙吗？", "想你了呢~💗"],
                            ["在干嘛呀？😊"],
                            ["有空聊聊吗~", "好想你💕"],
                            ["嘿嘿", "突然想起你了✨"]
                        ])
                    
                    if proactive_msgs:
                        if session_id not in active_messages_queue:
                            active_messages_queue[session_id] = []
                        active_messages_queue[session_id].extend(proactive_msgs)
        
        except Exception as e:
            print(f"主动消息线程错误: {e}")
            time.sleep(60)

@app.route('/api/proactive_messages', methods=['GET'])
def get_proactive_messages():
    """获取待发送的主动消息"""
    session_id = request.args.get('session_id', 'default')
    
    if session_id in active_messages_queue and active_messages_queue[session_id]:
        messages = active_messages_queue[session_id]
        active_messages_queue[session_id] = []  # 清空队列
        return jsonify({
            'has_messages': True,
            'messages': messages,
            'character': current_character['name'],
            'timestamp': datetime.now().isoformat()
        })
    
    return jsonify({'has_messages': False})

@app.route('/api/clear', methods=['POST'])
def clear_history():
    data = request.json
    session_id = data.get('session_id', 'default')
    if session_id in chat_histories:
        chat_histories[session_id] = []
    # 不清除记忆，只清除对话历史
    return jsonify({'success': True})

if __name__ == '__main__':
    # 确保audio文件夹存在
    os.makedirs('audio', exist_ok=True)
    
    # 加载上次运行的状态（如有）
    load_state()

    # 启动主动消息后台线程
    proactive_thread = threading.Thread(target=schedule_proactive_messages, daemon=True)
    proactive_thread.start()
    print("✨ 主动消息功能已启动")

    # 启动自动保存线程
    autosave_thread = threading.Thread(target=autosave_loop, daemon=True)
    autosave_thread.start()
    print("✨ 自动保存已启动 (每60秒)")

    app.run(debug=True, host='0.0.0.0', port=5000)

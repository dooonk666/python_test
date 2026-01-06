// 全局状态
let currentCharacter = null;
let voiceEnabled = true;
let sessionId = 'default';

// DOM元素
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const menuBtn = document.getElementById('menuBtn');
const sidebar = document.getElementById('sidebar');
const closeSidebar = document.getElementById('closeSidebar');
const voiceToggle = document.getElementById('voiceToggle');
const clearChatBtn = document.getElementById('clearChat');
const characterBtns = document.querySelectorAll('.character-btn');
const saveCustomCharacterBtn = document.getElementById('saveCustomCharacter');
const customNameInput = document.getElementById('customName');
const customPersonalityInput = document.getElementById('customPersonality');
const customVoiceSelect = document.getElementById('customVoice');
const customAvatarInput = document.getElementById('customAvatar');
const saveAvatarBtn = document.getElementById('saveAvatar');
const headerAvatar = document.getElementById('headerAvatar');
const headerName = document.getElementById('headerName');
const characterAvatar = document.getElementById('characterAvatar');
const characterName = document.getElementById('characterName');
const loadingOverlay = document.getElementById('loadingOverlay');

// 字符映射：预设角色的emoji
const characterEmojis = {
    'my_girl': '🌸'
};

// 初始化
async function init() {
    // 加载当前角色信息
    await loadCharacterInfo();
    
    // 加载语音列表
    await loadVoices();
    
    // 绑定事件
    bindEvents();
    
    // 启动主动消息轮询（每60秒检查一次）
    startProactiveMessagePolling();
}

// 绑定事件
function bindEvents() {
    // 发送消息
    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    // 侧边栏控制（若存在才绑定，页面已移除侧栏时避免报错）
    if (menuBtn && sidebar) {
        menuBtn.addEventListener('click', () => {
            sidebar.classList.add('active');
        });
    }

    if (closeSidebar && sidebar) {
        closeSidebar.addEventListener('click', () => {
            sidebar.classList.remove('active');
        });
    }
    
    // 语音开关
    voiceToggle.addEventListener('click', () => {
        voiceEnabled = !voiceEnabled;
        voiceToggle.textContent = voiceEnabled ? '🔊' : '🔇';
        voiceToggle.classList.toggle('active');
    });
    
    // 清空对话
    clearChatBtn.addEventListener('click', clearChat);
    
    // 预设角色选择
    characterBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const preset = btn.dataset.preset;
            selectCharacter(preset);
        });
    });
    
    // 保存自定义角色
    saveCustomCharacterBtn.addEventListener('click', saveCustomCharacter);
    // 保存头像
    if (saveAvatarBtn) {
        saveAvatarBtn.addEventListener('click', async () => {
            const avatar = customAvatarInput.value.trim();
            if (!avatar) {
                showNotification('请填写头像路径', 'error');
                return;
            }
            try {
                const resp = await fetch('/api/character', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ avatar })
                });
                const data = await resp.json();
                if (data.success) {
                    currentCharacter = data.character;
                    updateCharacterDisplay();
                    showNotification('头像已保存');
                } else {
                    showNotification('保存失败', 'error');
                }
            } catch (e) {
                console.error('保存头像失败', e);
                showNotification('保存头像失败', 'error');
            }
        });
    }
    
    // 输入框自动调整高度
    messageInput.addEventListener('input', () => {
        messageInput.style.height = 'auto';
        messageInput.style.height = messageInput.scrollHeight + 'px';
    });
}

// 加载角色信息
async function loadCharacterInfo() {
    try {
        const response = await fetch('/api/character');
        const data = await response.json();
        currentCharacter = data.current;
        updateCharacterDisplay();
        if (customAvatarInput && currentCharacter.avatar) {
            customAvatarInput.value = currentCharacter.avatar;
        }
    } catch (error) {
        console.error('加载角色信息失败:', error);
    }
}

// 加载语音列表
async function loadVoices() {
    try {
        const response = await fetch('/api/voices');
        const voices = await response.json();
        
        customVoiceSelect.innerHTML = voices.map(voice => 
            `<option value="${voice.value}">${voice.label}</option>`
        ).join('');
    } catch (error) {
        console.error('加载语音列表失败:', error);
    }
}

// 更新角色显示
function updateCharacterDisplay() {
    if (!currentCharacter) return;
    // 如果有头像路径，显示图片；否则用默认 emoji
    const avatarPath = currentCharacter.avatar || null;
    if (avatarPath) {
        // 同时尝试加载2x版本以提升Retina显示质量（若文件存在）
        const avatar2x = avatarPath.replace(/(\.[a-zA-Z0-9]+)$/, '@2x$1');
        headerAvatar.innerHTML = `<img src="${avatarPath}" srcset="${avatar2x} 2x" alt="${currentCharacter.name}" class="avatar-img"/>`;
        characterAvatar.innerHTML = `<img src="${avatarPath}" srcset="${avatar2x} 2x" alt="${currentCharacter.name}" class="avatar-img small"/>`;
    } else {
        // 使用预设 emoji
        const emoji = characterEmojis[currentCharacter.preset] || '🌸';
        headerAvatar.textContent = emoji;
        characterAvatar.textContent = emoji;
    }
    headerName.textContent = currentCharacter.name;
    characterName.textContent = currentCharacter.name;
}

// 选择预设角色
async function selectCharacter(preset) {
    try {
        const response = await fetch('/api/character', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ preset })
        });
        
        const data = await response.json();
        currentCharacter = data.character;
        updateCharacterDisplay();
        
        // 更新按钮状态
        characterBtns.forEach(btn => {
            btn.classList.remove('active');
            if (btn.dataset.preset === preset) {
                btn.classList.add('active');
            }
        });
        
        showNotification('角色已切换为：' + currentCharacter.name);
    } catch (error) {
        console.error('切换角色失败:', error);
        showNotification('切换角色失败', 'error');
    }
}

// 保存自定义角色
async function saveCustomCharacter() {
    const name = customNameInput.value.trim();
    const personality = customPersonalityInput.value.trim();
    const voice = customVoiceSelect.value;
    
    if (!name || !personality) {
        showNotification('请填写角色名称和性格设定', 'error');
        return;
    }
    
    try {
        const response = await fetch('/api/character', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ name, personality, voice })
        });
        
        const data = await response.json();
        currentCharacter = data.character;
        updateCharacterDisplay();
        
        // 清除预设角色的选中状态
        characterBtns.forEach(btn => btn.classList.remove('active'));
        
        showNotification('自定义角色保存成功！');
    } catch (error) {
        console.error('保存角色失败:', error);
        showNotification('保存角色失败', 'error');
    }
}

// 发送消息
async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message) return;
    
    // 显示用户消息
    appendMessage(message, 'user');
    messageInput.value = '';
    messageInput.style.height = 'auto';
    
    // 禁用发送按钮
    sendBtn.disabled = true;
    
    // 显示输入中提示
    const typingId = showTypingIndicator();
    
    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message,
                session_id: sessionId
            })
        });
        
        const data = await response.json();
        
        // 移除输入中提示
        removeTypingIndicator(typingId);
        
        if (data.error) {
            showNotification(data.error, 'error');
        } else {
            // 分条显示AI消息（模拟打字节奏）
            const messages = data.messages || [data.message]; // 兼容旧格式
            await displayMessagesSequentially(messages, data.timestamp);
        }
    } catch (error) {
        removeTypingIndicator(typingId);
        console.error('发送消息失败:', error);
        showNotification('发送消息失败，请检查网络连接', 'error');
    } finally {
        sendBtn.disabled = false;
        messageInput.focus();
    }
}

// 逐条延迟显示消息（模拟真人打字）
async function displayMessagesSequentially(messages, timestamp) {
    for (let i = 0; i < messages.length; i++) {
        const msg = messages[i];
        
        // 每条消息之间延迟（模拟打字时间）
        if (i > 0) {
            // 根据消息长度计算延迟（0.8-2秒）
            const delay = Math.min(800 + msg.length * 30, 2000);
            
            // 显示输入中提示
            const typingId = showTypingIndicator();
            await new Promise(resolve => setTimeout(resolve, delay));
            removeTypingIndicator(typingId);
        }
        
        // 显示消息
        appendMessage(msg, 'ai', timestamp);
        
        // 如果是最后一条且开启了语音，播放语音
        if (i === messages.length - 1 && voiceEnabled) {
            // 播放合并后的消息
            playVoice(messages.join(' '));
        }
    }
}

// 添加消息到聊天区域
function appendMessage(content, type, timestamp = null) {
    // 移除欢迎消息
    const welcomeMsg = chatMessages.querySelector('.welcome-message');
    if (welcomeMsg) {
        welcomeMsg.remove();
    }
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    if (type === 'user') {
        avatar.textContent = '👤';
    } else {
        // 如果 headerAvatar 中是图片，克隆图片节点
        const img = headerAvatar.querySelector && headerAvatar.querySelector('img');
        if (img) {
            const clone = img.cloneNode(true);
            clone.classList.add('avatar-img-in-msg');
            avatar.appendChild(clone);
        } else {
            avatar.textContent = headerAvatar.textContent || '🤖';
        }
    }
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = content;
    
    const timeDiv = document.createElement('div');
    timeDiv.className = 'message-time';
    timeDiv.textContent = formatTime(timestamp);
    
    contentDiv.appendChild(bubble);
    contentDiv.appendChild(timeDiv);
    
    // 为AI消息添加语音播放按钮
    if (type === 'ai') {
        const actions = document.createElement('div');
        actions.className = 'message-actions';
        
        const voiceBtn = document.createElement('button');
        voiceBtn.className = 'msg-action-btn';
        voiceBtn.textContent = '🔊 播放';
        voiceBtn.onclick = () => playVoice(content);
        
        actions.appendChild(voiceBtn);
        contentDiv.appendChild(actions);
    }
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// 显示输入中提示
function showTypingIndicator() {
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message ai';
    typingDiv.id = 'typing-indicator-' + Date.now();
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    const img = headerAvatar.querySelector && headerAvatar.querySelector('img');
    if (img) {
        const clone = img.cloneNode(true);
        clone.classList.add('avatar-img-in-msg');
        avatar.appendChild(clone);
    } else {
        avatar.textContent = headerAvatar.textContent || '🤖';
    }
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    
    const typingIndicator = document.createElement('div');
    typingIndicator.className = 'typing-indicator';
    typingIndicator.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;
    
    bubble.appendChild(typingIndicator);
    contentDiv.appendChild(bubble);
    typingDiv.appendChild(avatar);
    typingDiv.appendChild(contentDiv);
    
    chatMessages.appendChild(typingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    return typingDiv.id;
}

// 移除输入中提示
function removeTypingIndicator(id) {
    const indicator = document.getElementById(id);
    if (indicator) {
        indicator.remove();
    }
}

// 播放语音
async function playVoice(text) {
    try {
        showLoading();
        
        const response = await fetch('/api/tts', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ text })
        });
        
        const data = await response.json();
        
        if (data.error) {
            showNotification(data.error, 'error');
        } else {
            const audio = new Audio(data.audio_url);
            audio.play();
        }
    } catch (error) {
        console.error('播放语音失败:', error);
        showNotification('语音播放失败', 'error');
    } finally {
        hideLoading();
    }
}

// 清空对话
async function clearChat() {
    if (!confirm('确定要清空对话记录吗？')) {
        return;
    }
    
    try {
        await fetch('/api/clear', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ session_id: sessionId })
        });
        
        // 清空消息显示
        chatMessages.innerHTML = `
            <div class="welcome-message">
                <div class="welcome-icon">👋</div>
                <h2>你好！我是AI助手</h2>
                <p>有什么我可以帮助你的吗？</p>
            </div>
        `;
        
        showNotification('对话已清空');
    } catch (error) {
        console.error('清空对话失败:', error);
        showNotification('清空对话失败', 'error');
    }
}

// 逐条延迟显示消息（模拟真人打字）
async function displayMessagesSequentially(messages, timestamp) {
    for (let i = 0; i < messages.length; i++) {
        const msg = messages[i];
        
        // 每条消息之间延迟（模拟打字时间）
        if (i > 0) {
            // 根据消息长度计算延迟（0.8-2秒）
            const delay = Math.min(800 + msg.length * 30, 2000);
            
            // 显示输入中提示
            const typingId = showTypingIndicator();
            await new Promise(resolve => setTimeout(resolve, delay));
            removeTypingIndicator(typingId);
        }
        
        // 显示消息
        appendMessage(msg, 'ai', timestamp);
        
        // 如果是最后一条且开启了语音，播放语音
        if (i === messages.length - 1 && voiceEnabled) {
            // 播放合并后的消息
            playVoice(messages.join(' '));
        }
    }
}

// 启动主动消息轮询
function startProactiveMessagePolling() {
    // 每60秒检查一次主动消息
    setInterval(async () => {
        try {
            const response = await fetch(`/api/proactive_messages?session_id=${sessionId}`);
            const data = await response.json();
            
            if (data.has_messages && data.messages && data.messages.length > 0) {
                // 逐条显示主动消息
                await displayMessagesSequentially(data.messages, data.timestamp);
            }
        } catch (error) {
            console.error('轮询主动消息失败:', error);
        }
    }, 60000); // 60秒
}

// 格式化时间
function formatTime(timestamp) {
    if (!timestamp) {
        timestamp = new Date().toISOString();
    }
    
    const date = new Date(timestamp);
    const hours = date.getHours().toString().padStart(2, '0');
    const minutes = date.getMinutes().toString().padStart(2, '0');
    return `${hours}:${minutes}`;
}

// 显示通知
function showNotification(message, type = 'success') {
    // 创建通知元素
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === 'error' ? '#f56565' : '#48bb78'};
        color: white;
        padding: 12px 20px;
        border-radius: 8px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        z-index: 1001;
        animation: slideInRight 0.3s ease-out;
    `;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    // 3秒后移除
    setTimeout(() => {
        notification.style.animation = 'slideOutRight 0.3s ease-out';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// 显示加载动画
function showLoading() {
    loadingOverlay.classList.add('show');
}

// 隐藏加载动画
function hideLoading() {
    loadingOverlay.classList.remove('show');
}

// 添加动画CSS
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOutRight {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// 页面加载完成后初始化
window.addEventListener('DOMContentLoaded', init);

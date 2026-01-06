# AI对话网页应用

一个功能完整的AI对话应用，支持角色设置、语音对话等功能。

## 功能特点

1. **智能对话** - 类似微信的聊天界面，支持实时AI回复
2. **角色设置** - 可以自定义AI的性格、角色等
3. **本地部署** - 支持DeepSeek和Kimi API
4. **语音对话** - 支持语音播放，可以模仿角色音频
5. **精美界面** - 简洁大方的现代化UI设计

## 安装步骤

1. 安装依赖：
```bash
pip install -r requirements.txt
# AI对话网页应用

一个本地可部署的 AI 聊天网页，目标是打造“赛博女友”式的陪伴型对话体验。支持：自定义角色性格、对话记忆、分条回复、主动关怀消息、TTS 占位接入点以及友好的前端界面。

## 快速开始

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 配置环境：
   - 复制 `.env.example` 为 `.env`
   - 在 `.env` 中填写 `DEEPSEEK_API_KEY` / `KIMI_API_KEY`（任选其一）和可选的 `TTS_SERVER_URL`、`TTS_API_KEY`、`TTS_VOICE_ID` 等

3. 运行应用：
```bash
python app.py
```

4. 打开浏览器访问： `http://localhost:5000`

## 最近更新（2026-01-06）

- 添加“记忆系统”：会记住用户告诉她的名字、喜好和最近话题，并在后续对话中自然提起。
- 优化系统 Prompt：让角色更像“女朋友”，使用表情、语气词、分条短消息和亲昵风格。
- 实现“分条回复”：后端会将长回复拆分为多条短消息，前端逐条延迟显示，模拟真人打字节奏。
- 添加“主动消息”机制：后端在后台线程生成主动问候/关怀消息，前端轮询获取并显示（如早安/午安/晚安等）。
- 前端 UI 调整：移除侧栏（只保留顶部角色展示），将“清空对话”按钮固定到右下角；改善头像显示（支持 `srcset` @2x、调整 z-index 防止遮挡）。

## 可调参数（与位置）

下面列出你可以直接修改并重启服务的参数，以及它们的作用：

- 后端（文件：`app.py`）
  - `time.sleep(random.randint(1800, 3600))`：主动消息后台线程的等待区间，单位秒（当前 1800~3600，即 30~60 分钟）。用于定期触发主动消息。测试时可改为 `time.sleep(60)`。
  - `inactive_minutes > 30`：判断用户多长时间无活动后才考虑发送主动消息（当前 30 分钟）。
  - `temperature`（构建 payload 时的参数）：默认在 `chat` 的 payload 中为 `0.8`，值越高回复越随机、越“有个性”。你可以降低到 `0.6` 让回复更保守，或提升到 `1.0` 增加趣味性。
  - `split_message()` 函数中的阈值：目前使用 `50` 字符作为长句拆分阈值（超过 50 会再按逗号拆分）。如需更短的分段，可以将该值改小。函数在 `app.py` 中定义并可直接编辑。

- 前端（文件：`static/js/app.js`）
  - `60000`（轮询间隔）：`startProactiveMessagePolling()` 中的轮询间隔（当前 60 秒）。可改为更短或更长以调整主动消息到达的实时性。
  - `Math.min(800 + msg.length * 30, 2000)`：控制每条分段消息间的延迟（模拟打字）。`800` 为默认基础延迟，`30` 为每字符增加的延迟，`2000` 为最大限制。你可以调小基础值或降低每字符系数以加快回复节奏。

- 头像显示（文件：`static/js/app.js` 与 `static/css/style.css`）
  - `srcset` 支持：前端会尝试加载 `your.jpg` 的 `your@2x.jpg`（Retina 2x）版本以提升清晰度。生成 `@2x` 的方法：在 `static/img/` 中放入 `your.jpg`，然后用 ImageMagick 生成 `your@2x.jpg`：
```powershell
magick convert your.jpg -resize 200% your@2x.jpg
```
  - 头像尺寸：如果你需要调整显示尺寸，请编辑 `static/css/style.css` 中的选择器：
    - `.header-avatar .avatar-img`：控制顶部头像尺寸（width/height）
    - `.character-avatar .avatar-img.small`：控制侧边（现在顶部）小头像尺寸
    - `.message-avatar .avatar-img-in-msg`：控制消息内头像尺寸

## 使用与测试建议

1. 测试“记忆”功能：
   - 发送：`我叫小明` 或 `叫我小明`，再发送其它消息，看她是否用“小明”称呼你。
   - 发送：`我喜欢玩游戏`，后续观察是否自然提到“你喜欢玩游戏”。

2. 测试分条回复：
   - 发送一条需要安慰或叙述的长消息（如“今天工作好累，遇到很多事”），观察回复是否分为多条短消息并逐条显示。

3. 测试主动消息：
   - 打开页面并保持不活跃，等待后台触发（默认 30 分钟无活动并在 30~60 分钟间随机触发）。
   - 若想快速测试，请在 `app.py` 中把 `time.sleep(random.randint(1800, 3600))` 改为 `time.sleep(10)` 来加速触发（仅为测试用）。

4. 调整回复风格：
   - 在 `app.py` 中编辑 `current_character['personality']`，可直接修改女友的人设文本，添加或删除表情、语气词、禁忌话题等。

## 文件位置参考

- 后端主程序： [app.py](app.py)
- 前端脚本： [static/js/app.js](static/js/app.js)
- 样式文件： [static/css/style.css](static/css/style.css)
- 模板文件： [templates/index.html](templates/index.html)

## 注意事项

- 目前“语音克隆”仅为占位接入点：需要你训练并部署本地或远程的语音克隆推理服务，然后在 `.env` 中填写 `TTS_SERVER_URL` 和 `TTS_VOICE_ID`。
- 主动消息线程在开发服务器上以守护线程运行，生产环境请使用更稳健的任务队列或调度器（如 Celery / APScheduler / systemd timer）。

---

如果你希望我把某些参数（例如主动消息间隔、延迟计算、分条阈值）暴露到 Web 界面供你实时调整，我可以继续实现一个“设置面板”。要我继续吗？

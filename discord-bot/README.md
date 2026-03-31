# Discord RSS通知机器人设置指南

## 📋 前置要求

在启动机器人之前，你需要：

### 1. 创建Discord机器人

1. 访问 [Discord Developer Portal](https://discord.com/developers/applications)
2. 点击 "New Application" 创建新应用
3. 在左侧菜单选择 "Bot"
4. 点击 "Add Bot"
5. 在 "TOKEN" 部分点击 "Reset Token" 并复制token（**只会显示一次，请妥善保存**）
6. 向下滚动，启用以下权限：
   - MESSAGE CONTENT INTENT（如果要读取消息内容）
   - 在 OAuth2 → URL Generator 中选择 `bot` scope
   - Bot Permissions 选择：
     - Send Messages
     - Embed Links
     - Attach Files
     - Read Message History
7. 复制生成的URL并在浏览器中打开，将机器人添加到你的服务器

### 2. 获取Discord频道ID

1. 在Discord中，打开 **用户设置** → **高级** → 开启 **开发者模式**
2. 右键点击要接收通知的频道
3. 选择 "复制频道ID"

### 3. 获取B站UP主的用户ID

- 访问UP主的主页，URL格式为 `https://space.bilibili.com/用户ID`
- 例如：`https://space.bilibili.com/450446764` 中的 `450446764` 就是用户ID

## ⚙️ 配置步骤

### 1. 创建配置文件

```bash
cd /root/rsshub/discord-bot
cp config.example.yml config.yml
nano config.yml
```

### 2. 编辑配置文件

修改 `config.yml` 中的以下内容：

```yaml
discord:
  bot_token: "你的Discord机器人Token"

check_interval: 120  # 检查间隔（秒）

feeds:
  - url: "http://rsshub:1200/bilibili/user/video/450446764?key=7aL62GERrZ-uQ7P"
    channel_id: "你的Discord频道ID"
    up_name: "UP主名称"
```

**多个RSS源示例：**
```yaml
feeds:
  - url: "http://rsshub:1200/bilibili/user/video/450446764?key=7aL62GERrZ-uQ7P"
    channel_id: "123456789012345678"
    up_name: "UP主A"
  
  - url: "http://rsshub:1200/bilibili/user/video/987654321?key=7aL62GERrZ-uQ7P"
    channel_id: "876543210987654321"
    up_name: "UP主B"
```

### 3. 启动服务

```bash
cd /root/rsshub
docker compose up -d discord-bot
```

### 4. 查看日志

```bash
docker compose logs -f discord-bot
```

你应该看到类似的输出：
```
discord-bot-1  | 2026-02-07 00:45:00 - discord-rss-bot - INFO - 配置文件加载成功: /app/config.yml
discord-bot-1  | 2026-02-07 00:45:01 - discord-rss-bot - INFO - 数据库初始化完成: /app/data/seen_entries.db
discord-bot-1  | 2026-02-07 00:45:02 - discord-rss-bot - INFO - 登录成功: YourBot#1234
discord-bot-1  | 2026-02-07 00:45:02 - discord-rss-bot - INFO - 监控 1 个RSS源
```

## 🔧 常见问题

### 机器人无法登录
- 检查bot_token是否正确
- 确认token没有多余的空格或引号

### 找不到频道
- 确认频道ID正确
- 确认机器人已被添加到服务器且有权限访问该频道

### RSS源无法访问
- 检查RSSHub服务是否正常运行：`docker compose ps`
- 测试RSS URL：`curl http://localhost:1200/bilibili/user/video/450446764?key=7aL62GERrZ-uQ7P`

### 首次启动推送了大量历史视频
- 这是正常的，如果想避免，在config.yml中设置 `skip_existing_on_start: true`

## 📝 配置说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `check_interval` | RSS检查间隔（秒） | 120 |
| `skip_existing_on_start` | 首次启动时跳过现有条目 | true |
| `feeds[].url` | RSS源URL | 必填 |
| `feeds[].channel_id` | Discord频道ID | 必填 |
| `feeds[].up_name` | UP主名称（可选） | 选填 |

## 🎯 测试机器人

1. 手动删除数据库以重新推送最新视频：
```bash
docker compose exec discord-bot rm /app/data/seen_entries.db
docker compose restart discord-bot
```

2. 或等待UP主发布新视频，机器人会自动推送到Discord频道

## 🛑 停止服务

```bash
cd /root/rsshub
docker compose stop discord-bot
```

## 🗑️ 完全移除

```bash
cd /root/rsshub
docker compose down discord-bot
docker volume rm rsshub_discord-bot-data
```

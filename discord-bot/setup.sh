#!/bin/bash
# Discord RSS Bot 快速配置脚本

echo "==================================="
echo "Discord RSS Bot 配置向导"
echo "==================================="
echo ""

CONFIG_FILE="/root/rsshub/discord-bot/config.yml"

# 检查是否已存在配置文件
if [ -f "$CONFIG_FILE" ]; then
    echo "⚠️  配置文件已存在: $CONFIG_FILE"
    read -p "是否要覆盖现有配置？(y/N): " overwrite
    if [[ ! $overwrite =~ ^[Yy]$ ]]; then
        echo "配置已取消"
        exit 0
    fi
fi

echo ""
echo "📝 请提供以下信息："
echo ""

# 获取Discord Bot Token
read -p "Discord Bot Token: " bot_token
if [ -z "$bot_token" ]; then
    echo "❌ Bot Token不能为空"
    exit 1
fi

# 获取频道ID
read -p "Discord 频道ID: " channel_id
if [ -z "$channel_id" ]; then
    echo "❌ 频道ID不能为空"
    exit 1
fi

# 获取UP主名称（可选）
read -p "UP主名称 (可选): " up_name
if [ -z "$up_name" ]; then
    up_name="B站UP主"
fi

# 获取检查间隔
read -p "检查间隔（秒，默认120）: " interval
if [ -z "$interval" ]; then
    interval=120
fi

# 创建配置文件
cat > "$CONFIG_FILE" << EOF
# Discord RSS Bot 配置文件
# 自动生成于: $(date)

discord:
  bot_token: "$bot_token"

# 检查间隔（秒）
check_interval: $interval

# 首次启动时是否跳过现有条目（避免推送历史内容）
skip_existing_on_start: true

# RSS源列表
feeds:
  - url: "http://rsshub:1200/bilibili/user/video/450446764?key=7aL62GERrZ-uQ7P"
    channel_id: "$channel_id"
    up_name: "$up_name"
EOF

echo ""
echo "✅ 配置文件已创建: $CONFIG_FILE"
echo ""
echo "下一步："
echo "1. 如需添加更多RSS源，请编辑配置文件: nano $CONFIG_FILE"
echo "2. 启动服务: cd /root/rsshub && docker compose up -d discord-bot"
echo "3. 查看日志: docker compose logs -f discord-bot"
echo ""

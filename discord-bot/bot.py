#!/usr/bin/env python3
"""
Discord Bilibili Bot - 监控B站关注列表动态并推送更新到Discord (User Auth Version)
"""
import asyncio
import os
import sqlite3
import logging
from datetime import datetime
from typing import List, Dict, Set
import discord
from discord.ext import tasks
import yaml
import hashlib
import re
from bili_agent import BiliAgent

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('discord-rss-bot')

class RSSMonitor:
    def __init__(self, config_path: str = '/app/config.yml'):
        self.config = self.load_config(config_path)
        self.db_path = '/app/data/seen_entries.db'
        self.init_database()
        
        # 初始化 Bilibili Agent
        self.bili = BiliAgent(data_dir='/app/data')
        self.is_bili_logged_in = False
        
        # 配置Discord客户端
        intents = discord.Intents.default()
        self.client = discord.Client(intents=intents)
        
        # 注册事件
        @self.client.event
        async def on_ready():
            logger.info(f'登录成功: {self.client.user}')
            
            # 启动 Bilibili 登录检查任务
            asyncio.create_task(self.check_bili_login_status())
            
            if not self.check_feeds.is_running():
                self.check_feeds.start()
        
    def load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            return self._substitute_env_vars(config)
        except Exception as e:
            logger.error(f'无法加载配置文件: {e}')
            raise
    
    def _substitute_env_vars(self, obj):
        if isinstance(obj, dict):
            return {k: self._substitute_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._substitute_env_vars(item) for item in obj]
        elif isinstance(obj, str):
            pattern = r'\$\{([^}]+)\}'
            def replacer(match):
                var_name = match.group(1)
                return os.environ.get(var_name, match.group(0))
            return re.sub(pattern, replacer, obj)
        else:
            return obj
    
    def init_database(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS seen_entries (
                entry_id TEXT PRIMARY KEY,
                feed_url TEXT,
                title TEXT,
                published_at TEXT,
                seen_at TEXT
            )
        ''')
        conn.commit()
        conn.close()
    
    def generate_entry_id(self, item: Dict) -> str:
        return item.get('id_str')
    
    def is_entry_seen(self, entry_id: str) -> bool:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT 1 FROM seen_entries WHERE entry_id = ?', (entry_id,))
        result = cursor.fetchone()
        conn.close()
        return result is not None
    
    def mark_entry_seen(self, entry_id: str, feed_url: str, title: str, published_at: str):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR IGNORE INTO seen_entries (entry_id, feed_url, title, published_at, seen_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (entry_id, feed_url, title, published_at, datetime.now().isoformat()))
        conn.commit()
        conn.close()

    async def check_bili_login_status(self):
        logger.info("检查 Bilibili 登录状态...")
        if self.bili.load_cookies():
             if self.bili.check_login():
                 logger.info("Bilibili Cookie 有效，登录成功！")
                 self.is_bili_logged_in = True
                 return

        logger.warning("Bilibili 未登录或 Cookie 失效")
        qr_key = self.bili.get_qr_code()
        if not qr_key: return

        logger.info("等待扫码登录...")
        while not self.is_bili_logged_in:
            status = self.bili.check_qr_status()
            if status == 0:
                logger.info("扫码通过，登录成功！")
                self.bili.save_cookies()
                self.is_bili_logged_in = True
                return
            elif status == 86038: 
                logger.warning("二维码已失效，重新获取...")
                qr_key = self.bili.get_qr_code()
                if not qr_key: return 
            await asyncio.sleep(3)

    def parse_dynamic_item(self, item: Dict):
        # Helper to safely get from potentially-None dict
        def g(d, *keys, default=''):
            for k in keys:
                if not isinstance(d, dict):
                    return default
                d = d.get(k)
                if d is None:
                    return default
            return d if d is not None else default

        try:
            modules = item.get('modules') or {}
            module_author = modules.get('module_author') or {}
            module_dynamic = modules.get('module_dynamic') or {}
            
            author_name = g(module_author, 'name') or 'Unknown'
            pub_time_str = g(module_author, 'pub_time')
            desc_text = g(module_dynamic, 'desc', 'text')
            
            major = module_dynamic.get('major') or {}
            major_type = major.get('type')
            
            title = ""
            link = ""
            thumbnail = ""
            is_video = False
            content = ""
            
            if major_type == 'MAJOR_TYPE_ARCHIVE': # 视频
                is_video = True
                archive = major.get('archive') or {}
                title = g(archive, 'title')
                desc = g(archive, 'desc')
                bvid = g(archive, 'bvid')
                thumbnail = g(archive, 'cover')
                link = f"https://www.bilibili.com/video/{bvid}"
                content = f"{desc_text}\n\n{desc}".strip() if desc_text else desc
                title = f"📺 {title}"

            elif major_type == 'MAJOR_TYPE_OPUS': # 图文
                opus = major.get('opus') or {}
                title = g(opus, 'title') or "图文动态"
                summary = g(opus, 'summary', 'text')
                pics = opus.get('pics') or []
                if pics:
                    first_pic = pics[0]
                    if isinstance(first_pic, dict):
                        thumbnail = first_pic.get('url', '')
                link = f"https://t.bilibili.com/{item.get('id_str', '')}"
                content = summary if summary else desc_text

            else: # 纯文字动态
                title = "动态更新"
                content = desc_text
                link = f"https://t.bilibili.com/{item.get('id_str', '')}"
            
            return {
                'id': item.get('id_str'),
                'author': author_name,
                'pub_time': pub_time_str,
                'title': title,
                'content': content,
                'link': link,
                'thumbnail': thumbnail,
                'is_video': is_video
            }
        except Exception as e:
            logger.error(f"解析动态失败: {e}", exc_info=True)
            logger.error(f"Failed item: {item}")
            return None

    def create_embed(self, parsed_item: Dict) -> discord.Embed:
        embed = discord.Embed(
            title=parsed_item['title'],
            url=parsed_item['link'],
            description=parsed_item['content'][:400] + '...' if len(parsed_item['content']) > 400 else parsed_item['content'],
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        embed.set_author(name=parsed_item['author'])
        if parsed_item['thumbnail']: embed.set_thumbnail(url=parsed_item['thumbnail'])
        if parsed_item['pub_time']: embed.add_field(name='发布时间', value=parsed_item['pub_time'], inline=False)
        embed.set_footer(text='B站动态通知')
        return embed
    
    @tasks.loop(seconds=120)
    async def check_feeds(self):
        if not self.is_bili_logged_in: return

        logger.info('开始检查关注列表动态...')
        try:
            # 获取所有关注动态
            items = await asyncio.to_thread(self.bili.get_following_dynamics)
            if not items: return
            
            # 使用配置文件中第一个有效的频道ID作为发送目标
            # 这里假设用户想要把所有动态发到一个频道
            target_channel_id = None
            if self.config.get('feeds'):
                target_channel_id = self.config['feeds'][0].get('channel_id')
                
            if not target_channel_id:
                logger.error("未配置频道ID")
                return

            channel = self.client.get_channel(int(target_channel_id))
            if not channel:
                logger.error(f'找不到频道: {target_channel_id}')
                return
            
            for item in reversed(items):
                entry_id = self.generate_entry_id(item)
                if not entry_id: continue

                if self.is_entry_seen(entry_id): continue
                    
                parsed = self.parse_dynamic_item(item)
                if not parsed: continue
                
                logger.info(f"发现新动态: {parsed['title']} - {parsed['author']}")
                
                embed = self.create_embed(parsed)
                await channel.send(embed=embed)
                
                self.mark_entry_seen(entry_id, "following_timeline", parsed['title'], parsed['pub_time'])
                await asyncio.sleep(2)
                
        except Exception as e:
            logger.error(f"检查动态失败: {e}", exc_info=True)
    
    @check_feeds.before_loop
    async def before_check_feeds(self):
        await self.client.wait_until_ready()

    def run(self):
        token = self.config['discord']['bot_token']
        if 'check_interval' in self.config:
            self.check_feeds.change_interval(seconds=self.config['check_interval'])
        self.client.run(token)

if __name__ == '__main__':
    monitor = RSSMonitor()
    monitor.run()

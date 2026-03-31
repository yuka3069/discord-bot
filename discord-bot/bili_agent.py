# bili_agent.py
import requests
import qrcode
import time
import os
import json
import logging

logger = logging.getLogger('discord-rss-bot.bili-agent')

#请求动态接口
DYMATIC_URL = "https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/all"

class BiliAgent:
    def __init__(self, data_dir='/app/data'):
        self.session = requests.Session() #Session 会自动保存这些 Cookie
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.bilibili.com/"
        }
        self.qrcode_key = None
        self.data_dir = data_dir
        self.cookie_file = os.path.join(self.data_dir, "cookies.json")
        
        # 确保数据目录存在
        os.makedirs(self.data_dir, exist_ok=True)

    def check_login(self):
        """验证当前 Session 是否已登录"""
        url = "https://api.bilibili.com/x/web-interface/nav"
        try:
            resp = self.session.get(url, headers=self.headers, timeout=5).json()
            return resp['code'] == 0
        except:
            return False
    
    def save_cookies(self):
        cookies_dict = requests.utils.dict_from_cookiejar(self.session.cookies)
        with open(self.cookie_file, "w") as f:
            json.dump(cookies_dict, f)
        logger.info(f"Cookie 已保存到 {self.cookie_file}")
    
    def load_cookies(self):
        if os.path.exists(self.cookie_file):
            try:
                with open(self.cookie_file, "r") as f:
                    cookies_dict = json.load(f)
                    self.session.cookies.update(cookies_dict)
                logger.info(f"Cookie 已从 {self.cookie_file} 加载")
                return True
            except Exception as e:
                logger.error(f"加载Cookie失败: {e}")
                return False
        return False

    def get_qr_code(self):
        """获取二维码链接并打印到控制台"""
        url = "https://passport.bilibili.com/x/passport-login/web/qrcode/generate"
        try:
            resp = self.session.get(url, headers=self.headers).json()
            
            data = resp['data']
            self.qrcode_key = data['qrcode_key']
            
            # 打印二维码到日志
            qr = qrcode.QRCode()
            qr.add_data(data['url'])
            
            # 使用 String IO 捕获输出
            import io
            f = io.StringIO()
            qr.print_ascii(out=f, invert=True)
            f.seek(0)
            qr_str = f.read()
            
            logger.info("请扫描下方二维码登录 Bilibili:")
            print("\n" + qr_str + "\n") # Force print to stdout for docker logs visibility
            return self.qrcode_key
        except Exception as e:
            logger.error(f"获取二维码失败: {e}")
            return None

    def check_qr_status(self):
        """检查扫码状态 (用于轮询)"""
        if not self.qrcode_key:
            return None
            
        poll_url = "https://passport.bilibili.com/x/passport-login/web/qrcode/poll"
        params = {"qrcode_key": self.qrcode_key}

        try:
            resp = self.session.get(poll_url, params=params, headers=self.headers).json()
            return resp['data']['code']
        except Exception as e:
            logger.error(f"检查扫码状态失败: {e}")
            return None

    def get_user_info(self):
        """获取当前登录用户信息"""
        url = "https://api.bilibili.com/x/web-interface/nav"
        try:
            resp = self.session.get(url, headers=self.headers).json()
            return resp.get('data') if resp['code'] == 0 else None
        except Exception as e:
            logger.error(f"获取用户信息失败: {e}")
            return None

    def get_user_dynamics(self, host_mid):
        """获取指定用户的动态"""
        url = DYMATIC_URL
        params = {
            "host_mid": host_mid,
            "timezone_offset": "-480",
            "type": "all"
        }
        
        try:
            resp = self.session.get(url, params=params, headers=self.headers).json()
            if resp['code'] == 0:
                return resp['data']['items']
            else:
                logger.warning(f"获取动态失败 (mid={host_mid}): {resp.get('message')}")
                return []
        except Exception as e:
            logger.error(f"请求动态出错 (mid={host_mid}): {e}")
            return []

    def get_following_dynamics(self):
        """获取关注人的最近动态"""
        url = DYMATIC_URL
        params = {
            "timezone_offset": "-480",
            "type": "all",
            "page": 1
        }
        
        try:
            resp = self.session.get(url, params=params, headers=self.headers).json()
            if resp['code'] == 0:
                return resp['data']['items']
            else:
                logger.warning(f"获取关注动态失败: {resp.get('message')}")
                return []
        except Exception as e:
            logger.error(f"请求关注动态出错: {e}")
            return []

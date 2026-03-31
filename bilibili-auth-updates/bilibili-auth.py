# bili_auth.py
import requests
import qrcode
import time
import os
import json

#请求动态接口
DYMATIC_URL = "https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/all"

class BiliLogin:
    def __init__(self):
        self.session = requests.Session() #Session 会自动保存这些 Cookie
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.bilibili.com/"
        }
        self.qrcode_key = None
        self.cookie_file = "cookies.json"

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
        print(f"Cookie 已保存到 {self.cookie_file}")
    
    def load_cookies(self):
        if os.path.exists(self.cookie_file):
            with open(self.cookie_file, "r") as f:
                cookies_dict = json.load(f)
                self.session.cookies.update(cookies_dict)
            print(f"Cookie 已从 {self.cookie_file} 加载")
            return True
        return False

    def get_qr_code(self):
        """获取二维码链接并打印到控制台"""
        url = "https://passport.bilibili.com/x/passport-login/web/qrcode/generate"
        resp = self.session.get(url, headers=self.headers).json()
        
        data = resp['data']
        self.qrcode_key = data['qrcode_key']#qrcode_key： 它是这次登录请求的“唯一身份证”。服务器得知道你现在扫的是哪一个二维码，后续轮询（wait_for_login）时必须带着它去问：“这个 key 对应的码被扫了吗？”
        
        # 打印二维码
        qr = qrcode.QRCode()
        qr.add_data(data['url'])
        print("请扫描下方二维码登录：")
        qr.print_ascii(invert=True)
        return self.qrcode_key

    def wait_for_login(self):
        """轮询检查登录状态"""
        poll_url = "https://passport.bilibili.com/x/passport-login/web/qrcode/poll"
        params = {"qrcode_key": self.qrcode_key}

        while True:
            resp = self.session.get(poll_url, params=params, headers=self.headers).json()
            code = resp['data']['code']
            
            if code == 0:
                print("\n登录成功！")
                self.save_cookies()
                return True
            elif code == 86101:
                print("等待扫码...", end="\r")
            elif code == 86090:
                print("已扫码，请确认...", end="\r")
            elif code == 86038:
                print("\n二维码已失效！")
                return False
            
            time.sleep(2)

    def get_user_info(self):
        """获取当前登录用户信息"""
        url = "https://api.bilibili.com/x/web-interface/nav"
        resp = self.session.get(url, headers=self.headers).json()
        return resp.get('data') if resp['code'] == 0 else None
    def get_my_dynamics(self):
        """获取自己的最近动态"""
        # 1. 先获取自己的 UID (mid)
        user_info = self.get_user_info()
        if not user_info:
            print("获取用户信息失败，无法获取动态")
            return None
        
        mid = user_info['mid']
        
        url = DYMATIC_URL
        params = {
            "host_mid": mid,  # 目标用户的 UID
            "timezone_offset": "-480",
            "type": "all"     # 获取所有类型的动态
        }
        
        resp = self.session.get(url, params=params, headers=self.headers).json()
        
        if resp['code'] == 0:
            #print(resp['data']['items'])
            return resp['data']['items']
        else:
            print(f"动态获取失败: {resp['message']}")
            return []

    def get_following_dynamics(self):
        """获取关注人的最近动态"""
        url = DYMATIC_URL
        params = {
            "timezone_offset": "-480",
            "type": "all",
            "page": 1  # 默认取第一页
        }
        
        try:
            resp = self.session.get(url, params=params, headers=self.headers).json()
            if resp['code'] == 0:
                items = resp['data']['items']
                return items
            else:
                print(f"动态获取失败: {resp['message']}")
                return []
        except Exception as e:
            print(f"请求动态出错: {e}")
            return []

class BiliActions:
    def print_dynamics(self, dynamics, title):
        print(f"\n--- 动态：{title} ---")
        
        for item in dynamics:
            try:
                author = item['modules']['module_author']['name']
                pub_time = item['modules']['module_author']['pub_time']
                desc = item['modules']['module_dynamic']['desc']
                text = desc['text'] if desc else str(item['modules']['module_dynamic']['major']['archive']['title']) + "\n" + str(item['modules']['module_dynamic']['major']['archive']['desc'])
                #print(item['modules']['module_dynamic'])

                print(f"[{pub_time}] {author}: {text}")
            except KeyError:
                continue
    def init_print(self, user_data):
        if user_data:
            print(f"--- 欢迎回来，{user_data['uname']} ---")
            print(f"硬币数量：{user_data['money']}")
            print(f"大会员状态：{'是' if user_data['vipStatus'] else '否'}")
        else:
            print("获取用户信息失败。")
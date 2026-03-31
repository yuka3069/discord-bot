# main.py
from bili_auth import BiliLogin, BiliActions  # 从 bili_auth.py 导入类

def run_task():
    # 1. 实例化登录对象
    bili = BiliLogin()
    actions = BiliActions()

    # 1. 尝试从本地加载 Cookie
    if bili.load_cookies():
        print("正在尝试通过本地 Cookie 登录...")
        
        if bili.check_login():
            print("Cookie 有效，免扫码登录成功！")
        else:
            print("Cookie 已过期，需要重新扫码。")
            bili.get_qr_code()
            bili.wait_for_login()
    else:
        bili.get_qr_code()
        bili.wait_for_login()
    
    user_data = bili.get_user_info()
    actions.init_print(user_data)
    
    dynamics = bili.get_my_dynamics()
    actions.print_dynamics(dynamics, "我的动态")
        
    following_dynamics = bili.get_following_dynamics()
    actions.print_dynamics(following_dynamics, "关注人的动态")
    

if __name__ == "__main__":
    run_task()
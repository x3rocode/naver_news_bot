import win32con
import win32api
import win32gui
import time
import os
import sys
import html
import re
from dotenv import load_dotenv


# cx_Freeze/pyinstaller를 위한 경로 설정
if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

# .env 파일 로드
dotenv_path = os.path.join(application_path, '.env')
load_dotenv(dotenv_path=dotenv_path)

from naver import get_new_naver_news


def loginCheckHnd(whnd):
    if (whnd == 0):
        raise ValueError(1, "카카오톡에 로그인이 안되어있나봐요ㅠㅠ")

def chatroomCheckHnd(chatroom):
    whndMain = win32gui.FindWindow(None, chatroom)
    if not whndMain:
        raise ValueError(2, "채팅방이 없는디요.. 채팅방 이름 확인해주세용")

def FindChatroom(chatroom):
    whnd = win32gui.FindWindow(None, "카카오톡")
    loginCheckHnd(whnd)
    whnd_OnlineMainView = win32gui.FindWindowEx(whnd, None, "EVA_ChildWindow", None)
    whnd_ContactListView = win32gui.FindWindowEx(whnd_OnlineMainView, None, "EVA_Window", None)
    whnd_ChatRoomListView = win32gui.FindWindowEx(whnd_OnlineMainView, whnd_ContactListView, "EVA_Window", None)
    whnd_MessageBox = win32gui.FindWindowEx( whnd_ChatRoomListView, None, "Edit", None)
    
    win32api.SendMessage(whnd_MessageBox, win32con.WM_SETTEXT, 0, chatroom)
    time.sleep(1)
    win32api.PostMessage(whnd_MessageBox, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)
    time.sleep(0.5)
    win32api.PostMessage(whnd_MessageBox, win32con.WM_KEYUP, win32con.VK_RETURN, 0)
    time.sleep(1)
    
    chatroomCheckHnd(chatroom)

def SendMessage(chatroom, text):
    if not isinstance(text, str): text = str(text)
    whndMain = win32gui.FindWindow(None, chatroom)

    if not whndMain:
        raise ValueError(2, "그런 채팅방이 없는디요.. 채팅방 이름 확인해주세용")

    loginCheckHnd(whndMain)
    whndChild = win32gui.FindWindowEx(whndMain, None, "RICHEDIT50W", None)

    win32gui.SendMessage(whndChild, win32con.EM_REPLACESEL, True, text)
    time.sleep(0.1)
    
    win32api.PostMessage(whndChild, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)
    time.sleep(0.5)
    win32api.PostMessage(whndChild, win32con.WM_KEYUP, win32con.VK_RETURN, 0)
    
def clean_html(raw_html):
    decoded = html.unescape(raw_html)
    clean_text = re.sub(r'<[^>]+>', '', decoded)
    return clean_text

def startNewsbot(event, error_callback):
    try:
        load_dotenv(override=True)
        chatroom = os.getenv("CHATROOM")
        interval = int(os.getenv("INTERVAL"))
        FindChatroom(chatroom)
        SendMessage(chatroom, "안녕하세요! 뉴스봇을 시작합니다.")
        print(f"뉴스 봇을 시작합니다. {interval}초마다 새로운 뉴스를 확인합니다.")

        while event.is_set():
            print(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} - 새로운 뉴스를 확인합니다...")
            try:
                print("------------------------------------------------")
                new_links = get_new_naver_news()

                if new_links:
                    print(f"{len(new_links)}개의 새로운 뉴스를 발견했습니다. 카카오톡으로 전송합니다...")
                    # FindChatroom(chatroom)
                    for news in new_links:
                        keyword = news.get("keyword", "")
                        title = news.get("title", "")
                        desc = news.get("desc", "")
                        link = news.get("link", "")
                        news_txt = f"[{keyword}]\n<<{clean_html(title)}>>\n{clean_html(desc)}\n{link}"
                        SendMessage(chatroom, news_txt)
                        time.sleep(1)
                    print("모든 새로운 뉴스 링크를 전송했습니다.")
                else:
                    print("새로운 뉴스가 없습니다.")
            
            except Exception as e:
                print(f"뉴스 확인 또는 전송 중 오류 발생: {e}")

            print(f"다음 확인까지 {interval}초 대기합니다...")
            time.sleep(interval)

    except ValueError as e:
        error_code, message = e.args
        error_callback(error_code, message)
        event.clear()
    except Exception as e:
        error_callback(99, f"알 수 없는 오류 발생:\n{e}")
        event.clear()
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from threading import Thread
import threading
import tkinter as tk
from tkinter import Label, PhotoImage, messagebox
import json
import os
import sys
from dotenv import load_dotenv
from kakao import startNewsbot

# class LoggerWriter:
#     def __init__(self, level):
#         self.level = level
#     def write(self, message):
#         if message != '\n':
#             self.level(message)
#     def flush(self):
#   	    self.level(sys.stderr)
      
# # Create Logger if doesn't exist
# Path("log").mkdir(parents=True, exist_ok=True)
# formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
# handler = TimedRotatingFileHandler('log/error.log', when="midnight", 
# interval=1, encoding='utf8')
# handler.suffix = "%Y-%m-%d"
# handler.setFormatter(formatter)
# logger = logging.getLogger()
# logger.setLevel(logging.ERROR)
# logger.addHandler(handler)
# sys.stdout = LoggerWriter(logging.debug)
# sys.stderr = LoggerWriter(logging.warning)


# cx_Freeze/pyinstaller를 위한 경로 설정
if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

JSON_FILE = "keywords.json"
power_on = False  # 전원 상태
power_on_event = threading.Event()
gif_animation_id = None



def load_keywords():
    if not os.path.exists(JSON_FILE):
        return []
    with open(JSON_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        return data.get("keywords", [])

def save_keywords(keywords):
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump({"keywords": keywords}, f, ensure_ascii=False, indent=4)

def refresh_keywords():
    keywords = load_keywords()
    for item in keywords:
        item["pubdate"] = ""
        item["title"] = ""
    save_keywords(keywords)
    messagebox.showinfo("새로고침 성공", "역시 삐꾸날땐 새로고침이 최고죠")

def update_listbox():
    keyword_listbox.delete(0, tk.END)
    keywords = load_keywords()
    for item in keywords:
        keyword_listbox.insert(tk.END, item["keyword"])

def clear_entry(event):
    widget = event.widget
    widget.delete(0, tk.END)
    widget.unbind("<FocusIn>")

def update_setting():
    load_dotenv()
    default_chatroom = os.getenv("CHATROOM", "")
    default_interval = os.getenv("INTERVAL", "")

    chatroom_entry.insert(0, default_chatroom)
    interval_entry.insert(0, default_interval)
    
    chatroom_entry.bind("<FocusIn>", clear_entry)
    interval_entry.bind("<FocusIn>", clear_entry)

def add_keyword():
    if power_on:
        messagebox.showwarning("경고", "전원이 켜져있을 때는 키워드를 수정할 수 없습니다.")
        return

    new_keyword = keyword_entry.get().strip()
    if not new_keyword:
        messagebox.showwarning("경고", "키워드를 입력해주세요.")
        return
    keywords = load_keywords()
    if any(item["keyword"] == new_keyword for item in keywords):
        messagebox.showwarning("중복", "이미 존재하는 키워드입니다.")
        return
    keywords.append({
        "keyword": new_keyword,
        "pubdate": "",
        "title": ""
    })
    save_keywords(keywords)
    update_listbox()
    keyword_entry.delete(0, tk.END)

def delete_selected():
    if power_on:
        messagebox.showwarning("경고", "전원이 켜져있을 때는 키워드를 수정할 수 없습니다.")
        return

    if keyword_listbox.size() <= 1:
        messagebox.showwarning("경고", "키워드 다지워버리면 안되ㅣㅣㅣ..")
        return
    
    selected = keyword_listbox.curselection()
    if not selected:
        return
    index = selected[0]
    keywords = load_keywords()
    del keywords[index]
    save_keywords(keywords)
    messagebox.showinfo("삭제 성공", "선택한 키워드가 삭제되었어요.")

def handle_bot_error(error_code, message):
    """백그라운드 스레드에서 발생한 에러를 처리하고 GUI를 업데이트합니다."""
    global power_on
    
    error_title = "뉴스봇 오류"
    full_message = f"오류 코드: {error_code}\n\n{message}"
    
    root.after(0, lambda: messagebox.showerror(error_title, full_message))
    
    power_on = False
    power_on_event.clear()
    root.after(0, update_widget_states)
    print("뉴스봇 옾!")

def update_widget_states():
    """전원 상태(power_on)에 따라 위젯의 활성화/비활성화 상태를 업데이트합니다."""
    global gif_animation_id
    state = "disabled" if power_on else "normal"
    
    if power_on:
        power_button.config(text="뉴스봇 끄기", bg="green")
        if gif_animation_id is None:
            animate_gif(0)
    else:
        power_button.config(text="뉴스봇 켜기", bg="red")
        if gif_animation_id is not None:
            root.after_cancel(gif_animation_id)
            gif_animation_id = None

    keyword_entry.config(state=state)
    add_btn.config(state=state)
    delete_btn.config(state=state)
    chatroom_entry.config(state=state)
    chatroom_btn.config(state=state)
    interval_entry.config(state=state)
    interval_btn.config(state=state)

def toggle_power():
    global power_on
    
    if not power_on:
        power_on = True
        power_on_event.set()
        print("뉴스봇 온!")
        thread = threading.Thread(target=startNewsbot, args=(power_on_event, handle_bot_error), daemon=True)
        thread.start()
        
    else:
        power_on = False
        power_on_event.clear()
        print("뉴스봇 옾!")
    update_widget_states()

def change_chatroom():
    room_name = chatroom_entry.get().strip()
    if not room_name:
        messagebox.showwarning("입력 오류", "채팅방 이름을 입력해주세요.")
        return

    env_path = ".env"
    env_vars = {}

    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                if "=" in line:
                    k, v = line.strip().split("=", 1)
                    env_vars[k] = v

    env_vars["CHATROOM"] = room_name

    with open(env_path, "w", encoding="utf-8") as f:
        for k, v in env_vars.items():
            f.write(f"{k}={v}\n")

    messagebox.showinfo("채팅방 변경 성공", "뉴스 보낼 채팅방을 변경했어요.")

def change_interval():
    interval_str = interval_entry.get().strip()
    if not interval_str.isdigit():
        messagebox.showwarning("입력 오류", "숫자(초)를 입력해주세요.")
        return

    env_path = ".env"
    env_vars = {}

    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                if "=" in line:
                    k, v = line.strip().split("=", 1)
                    env_vars[k] = v

    env_vars["INTERVAL"] = interval_str

    with open(env_path, "w", encoding="utf-8") as f:
        for k, v in env_vars.items():
            f.write(f"{k}={v}\n")
    
    messagebox.showinfo("갱신 간격 변경 성공", f"이제 뉴스를 {interval_str}초 마다 갱신할게요.")

def animate_gif(frame_index):
    global gif_animation_id
    try:
        frame = gif_frames[frame_index]
        gif_label.config(image=frame)
        frame_index = (frame_index + 1) % len(gif_frames)
        gif_animation_id = root.after(100, animate_gif, frame_index) # 100ms 마다 프레임 변경
    except IndexError:
        pass # 리스트가 비어있는 경우 무시

# --- UI 셋업 ---

root = tk.Tk()
root.title("네이버 뉴스를 카톡으로 보내주는 친구")
root.iconbitmap(bitmap='icon.ico')
root.geometry("530x380")
root.resizable(False, False)

top_frame = tk.Frame(root)
top_frame.grid(row=0, column=0, columnspan=2, pady=20, sticky='w')

power_button = tk.Button(top_frame, text="뉴스봇 켜기", bg="red", fg="white", width=10, command=toggle_power)
power_button.grid(row=0, column=0, padx=20)

refresh_btn = tk.Button(top_frame, text="봇 새로고침", width=10, command=refresh_keywords)
refresh_btn.grid(row=0, column=1)

left_frame = tk.Frame(root)
left_frame.grid(row=1, column=0, padx=(20, 10), sticky='n')

label_list = tk.Label(left_frame, text="키워드 목록", font=("Arial", 10, "bold"), anchor='w')
label_list.pack(anchor='w')

keyword_listbox = tk.Listbox(left_frame, width=20, height=15)
keyword_listbox.pack(pady=5)

center_frame = tk.Frame(root)
center_frame.grid(row=1, column=1, padx=(10), sticky='n')

label_add = tk.Label(center_frame, text="키워드 편집", font=("Arial", 10, "bold"), anchor='w')
label_add.pack(anchor='w')

keyword_entry = tk.Entry(center_frame, width=20)
keyword_entry.pack(pady=5)

add_btn = tk.Button(center_frame, text="키워드 추가", width=20, command=add_keyword)
add_btn.pack(pady=5)

delete_btn = tk.Button(center_frame, text="선택 키워드 삭제", width=20, command=delete_selected)
delete_btn.pack(pady=5)

# GIF 로드 및 프레임 추출
gif_frames = []
try:
    gif = PhotoImage(file=os.path.join(application_path, 'bongocat.gif'))
    i = 0
    while True:
        frame = PhotoImage(file=os.path.join(application_path, 'bongocat.gif'), format=f"gif -index {i}")
        # subsample을 사용하여 이미지 크기 조정
        resized_frame = frame.subsample(2, 2) 
        gif_frames.append(resized_frame)
        i += 1
except tk.TclError:
    pass # 모든 프레임을 읽으면 TclError 발생

gif_label = Label(center_frame, width=150)
if gif_frames:
    gif_label.config(image=gif_frames[0])
gif_label.pack(side='bottom', pady=(70,0))

right_frame = tk.Frame(root)
right_frame.grid(row=1, column=2, padx=(10), sticky='n')

label_list = tk.Label(right_frame, text="설정", font=("Arial", 10, "bold"), anchor='w')
label_list.pack(anchor='w', pady=(0,10))

label_list = tk.Label(right_frame, text="뉴스 보낼 카톡방 이름", anchor='w')
label_list.pack(anchor='w')

chatroom_entry = tk.Entry(right_frame, width=20)
chatroom_entry.pack(pady=(5))

chatroom_btn = tk.Button(right_frame, text="카톡방 변경", width=20, command=change_chatroom)
chatroom_btn.pack(pady=(5,20))

label_list = tk.Label(right_frame, text="뉴스 갱신 간격", anchor='w')
label_list.pack(anchor='w')

interval_frame = tk.Frame(right_frame)
interval_frame.pack(pady=(5), anchor='w')

interval_entry = tk.Entry(interval_frame, width=6)
interval_entry.pack(side='left', padx=5)

interval_unit_label = tk.Label(interval_frame, text="초 마다 갱신")
interval_unit_label.pack(side='left')

interval_btn = tk.Button(right_frame, text="갱신 간격 변경", width=20, command=change_interval)
interval_btn.pack(pady=(5))

update_listbox()
update_setting()
update_widget_states() # 초기 위젯 상태 설정

root.mainloop()

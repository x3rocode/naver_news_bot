from dotenv import load_dotenv
import requests
import warnings
import json
import xml.etree.ElementTree as ET
from datetime import datetime
import os
import sys
import time
from email.utils import parsedate_to_datetime, format_datetime

from requests.packages.urllib3.exceptions import InsecureRequestWarning # type: ignore

# cx_Freeze/pyinstaller를 위한 경로 설정
if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

# .env 파일 로드
dotenv_path = os.path.join(application_path, '.env')
load_dotenv(dotenv_path=dotenv_path)

# ---- 설정 상수 ----
KEYWORDS_FILE = os.path.join(application_path, "keywords.json")
naver_api_url = os.getenv("NAVER_API_URL")
naver_client_id = os.getenv("NAVER_CLIENT_ID")
naver_client_secret = os.getenv("NAVER_CLIENT_SECRET")
news_per_keyword = int(os.getenv("NEWS_PER_KEYWORD"))

# ---- 경고 무시 ----
warnings.simplefilter('ignore', InsecureRequestWarning)

# ---- 유틸 함수 ----
def load_keywords():
    try:
        with open(KEYWORDS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f).get("keywords", [])
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"[ERROR] keywords.json 로드 실패: {e}")
        return []

def save_keywords(keywords):
    try:
        with open(KEYWORDS_FILE, 'w', encoding='utf-8') as f:
            json.dump({"keywords": keywords}, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"[ERROR] keywords.json 저장 실패: {e}")

def is_new_article(item_pubdate, item_title, last_pubdate, last_title):
    if not last_pubdate:
        return True
    if item_pubdate > last_pubdate:
        return True
    if item_pubdate == last_pubdate and item_title != last_title:
        return True
    return False

def fetch_news_for_keyword(keyword):
    headers = {
        "X-Naver-Client-Id": naver_client_id,
        "X-Naver-Client-Secret": naver_client_secret,
    }

    params = {
        "query": keyword,
        "display": news_per_keyword,
        "start": 1,
        "sort": "date"
    }

    try:
        print(news_per_keyword)
        response = requests.get(naver_api_url, headers=headers, params=params, verify=False)
        response.raise_for_status()
        root = ET.fromstring(response.text)
        return root.findall('.//item')
    except Exception as e:
        print(f"[ERROR] '{keyword}' 뉴스 요청 실패: {e}")
        return []
    


# ---- 메인 함수 ----
def get_new_naver_news():
    keywords = load_keywords()
    print("dfdf")
    try:
        if not keywords:
            print("[INFO] 키워드가 없습니다.")
            return []

        new_links = []
        updated = False

        for item in keywords:
            my_keyword = item.get("keyword")
            my_pubdate = item.get("pubdate")
            my_title = item.get("title")

            articles = fetch_news_for_keyword(my_keyword)
            while len(articles) != news_per_keyword:
                time.sleep(1)
                articles = fetch_news_for_keyword(my_keyword)
            new_news_for_keyword = []
            print('titles:', [article.find('title').text for article in articles])

            last_pubdate = None
            if my_pubdate:
                try:
                    last_pubdate = datetime.strptime(my_pubdate, "%a, %d %b %Y %H:%M:%S %z")
                except ValueError:
                    print(f"[WARNING] 날짜 형식 오류: {my_pubdate}")
            for article in articles:
                pubdate_str = article.find('pubDate').text
                link = article.find('link').text
                title = article.find('title').text
                desc = article.find('description').text

                try:
                    pubdate = datetime.strptime(pubdate_str, "%a, %d %b %Y %H:%M:%S %z")
                    print(f"\n\n{title}\n{my_title}")
                    if is_new_article(pubdate, title, last_pubdate, my_title):
                        print("T")
                        news_dict = {
                            "keyword": my_keyword,
                            "title": title,
                            "desc": desc,
                            "link": link
                        }
                        new_news_for_keyword.append(news_dict)
                    else:
                        print("F")
                        break  # 더 이상 새로운 기사가 없으므로 중단
                except (ValueError, TypeError):
                    print(f"[WARNING] 날짜 형식 오류 또는 날짜 없음: {pubdate_str}")
                    news_dict = {
                        "keyword": my_keyword,
                        "title": title,
                        "desc": desc,
                        "link": link
                    }
                    new_news_for_keyword.append(link) # 날짜 파싱 실패 시 일단 추가

            if new_news_for_keyword:
                newest = articles[0]
                item["pubdate"] = newest.find('pubDate').text
                item["title"] = newest.find('title').text
                new_links.extend(new_news_for_keyword)
                updated = True
    except (TypeError):      
        updated = False

    # 중간에 오류나면 키워드 갱신 안함    
    if updated:
        save_keywords(keywords)

    # 중복 링크를 제거하고 가장 오래된 뉴스가 먼저 오도록 순서를 뒤집습니다.
    # 링크 기준 중복 제거
    seen_links = set()
    unique_news = []
    for news in new_links:
        link = news.get("link")
        if link and link not in seen_links:
            seen_links.add(link)
            unique_news.append(news)

    unique_news.reverse()

    # print('new_links : ', unique_news)
    return unique_news

# ---- 실행 ----
if __name__ == '__main__':
    links = get_new_naver_news()
    if links:
        print("🔗 새로운 뉴스 링크:")
        for link in links:
            print(link)
    else:
        print("📭 새로운 뉴스가 없습니다.")

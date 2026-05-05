import os, requests, feedparser
from datetime import datetime, timedelta
from google import genai

RSS_FEEDS = [
    ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("VentureBeat AI", "https://venturebeat.com/category/ai/feed/"),
    ("MIT Tech Review", "https://www.technologyreview.com/feed/"),
    ("전자신문 AI", "https://rss.etnews.com/Section902.xml"),
    ("ZDNet Korea", "https://zdnet.co.kr/rss/"),
    ("한국경제IT", "https://www.hankyung.com/feed/it"),
]

def fetch_news():
    yesterday = datetime.now() - timedelta(days=1)
    articles = []
    for source, url in RSS_FEEDS:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:10]:
                published = datetime(*entry.published_parsed[:6]) if hasattr(entry, 'published_parsed') and entry.published_parsed else datetime.now()
                if published > yesterday:
                    articles.append({
                        "source": source,
                        "title": entry.title,
                        "link": entry.link,
                        "summary": getattr(entry, 'summary', '')[:200]
                    })
        except Exception as e:
            print(f"{source} 수집 오류: {e}")
    return articles

def summarize_with_gemini(articles):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    articles_text = "\n".join([
        f"[{a['source']}] {a['title']}\n{a['summary']}\n링크: {a['link']}"
        for a in articles
    ])
    prompt = f"""다음은 어제 하루 동안의 AI 관련 뉴스입니다. 핵심 내용을 카테고리별로 한국어로 정리해주세요.

{articles_text}

형식:
🤖 AI 모델 & 연구
- 뉴스 요약 (출처) - 링크

🛠️ AI 툴 & 에이전트
- 뉴스 요약 (출처) - 링크

🏢 AI 비즈니스 & 산업
- 뉴스 요약 (출처) - 링크

🇰🇷 국내 AI 동향
- 뉴스 요약 (출처) - 링크

각 카테고리 3개 이내로, 해외 뉴스는 한국어로 번역해서 한 줄 요약으로 작성해주세요."""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text

def get_kakao_token():
    resp = requests.post("https://kauth.kakao.com/oauth/token", data={
        "grant_type": "refresh_token",
        "client_id": os.environ["KAKAO_REST_API_KEY"],
        "refresh_token": os.environ["KAKAO_REFRESH_TOKEN"],
    })
    return resp.json()["access_token"]

def send_kakao(message):
    token = get_kakao_token()
    today = datetime.now().strftime("%m/%d")
    import json
    template = {
        "object_type": "text",
        "text": f"🤖 [{today}] AI 동향 브리핑\n\n{message}",
        "link": {}
    }
    resp = requests.post(
        "https://kapi.kakao.com/v2/api/talk/memo/default/send",
        headers={"Authorization": f"Bearer {token}"},
        data={"template_object": json.dumps(template)}
    )
    print("카카오 전송 결과:", resp.status_code, resp.text)

if __name__ == "__main__":
    print("AI 뉴스 수집 중...")
    articles = fetch_news()
    print(f"{len(articles)}개 기사 수집 완료")
    if not articles:
        print("수집된 기사가 없습니다.")
    else:
        print("Gemini로 요약 중...")
        summary = summarize_with_gemini(articles)
        print("카카오톡 전송 중...")
        send_kakao(summary)
        print("완료!")

import os
import json
import requests
import google.generativeai as genai
from gtts import gTTS
from moviepy.editor import ImageClip, AudioFileClip, TextClip, CompositeVideoClip

# ==========================================
# 1. API 키 및 설정 (환경 변수 권장)
# ==========================================
NAVER_CLIENT_ID = "본인의_네이버_클라이언트_ID"
NAVER_CLIENT_SECRET = "본인의_네이버_클라이언트_SECRET"
GEMINI_API_KEY = "본인의_제미나이_API_KEY"

genai.configure(api_key=GEMINI_API_KEY)

# ==========================================
# 2. 네이버 뉴스 API에서 최신 홍삼 뉴스 가져오기
# ==========================================
def get_latest_hongsam_news():
    url = "https://openapi.naver.com/v1/search/news.json"
    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET
    }
    params = {
        "query": "건강기능식품 홍삼",
        "display": 1,
        "sort": "date" # 최신순
    }
    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        items = response.json().get('items', [])
        if items:
            return items[0]['title'], items[0]['description']
    return None, None

# ==========================================
# 3. 제미나이 API로 틱톡 대본 및 SEO 최적화 (JSON 출력)
# ==========================================
def generate_tiktok_content(title, desc):
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    prompt = f"""
    당신은 전환율 상위 1%의 숏폼 마케터입니다.
    다음 최신 뉴스를 바탕으로 중장년층을 타겟으로 한 틱톡 영상 기획안을 작성하세요.
    자연스럽게 '하루밀도'라는 브랜드를 연상시키도록 구성하세요.
    
    뉴스 제목: {title}
    뉴스 내용: {desc}
    
    반드시 아래의 JSON 형식으로만 답변하세요:
    {{
        "hook_text": "영상 한가운데 띄울 15자 내외의 아주 자극적인 후킹 텍스트 (예: 홍삼 먹고 효과 못 본 이유?)",
        "voice_script": "TTS로 읽을 20초 분량의 빠르고 몰입감 있는 나레이션 스크립트",
        "seo_caption": "틱톡 본문에 들어갈 시청자 공감 멘트와 SEO 최적화 해시태그 (#하루밀도 포함)"
    }}
    """
    
    response = model.generate_content(prompt)
    
    # JSON 텍스트 파싱
    try:
        # 마크다운 블록 제거
        result_text = response.text.replace('```json', '').replace('```', '').strip()
        content_data = json.loads(result_text)
        return content_data
    except Exception as e:
        print("JSON 파싱 에러:", e)
        return None

# ==========================================
# 4. 텍스트를 음성(TTS)으로 변환
# ==========================================
def text_to_speech(text, filename="voice.mp3"):
    tts = gTTS(text=text, lang='ko')
    tts.save(filename)
    return filename

# ==========================================
# 5. 영상 합성 (배경 이미지 + 화면 텍스트 + 오디오)
# ==========================================
def create_tiktok_video(hook_text, audio_file, output_file="tiktok_video.mp4"):
    # 배경 이미지 (세로형 9:16 비율 미리 준비 필요)
    # bg.jpg 파일이 없으면 단색 배경 생성 가능
    bg_path = "bg.jpg" 
    
    # 오디오 클립 로드
    audio_clip = AudioFileClip(audio_file)
    video_duration = audio_clip.duration
    
    if os.path.exists(bg_path):
        bg_clip = ImageClip(bg_path).set_duration(video_duration)
        # 틱톡 비율 강제 조정
        bg_clip = bg_clip.resize(height=1920, width=1080) 
    else:
        # 이미지가 없으면 검은색 배경 생성 (1080x1920)
        from moviepy.editor import ColorClip
        bg_clip = ColorClip(size=(1080, 1920), color=(0,0,0)).set_duration(video_duration)

    # 화면 중앙에 띄울 후킹 텍스트 생성 (한글 폰트 경로 지정 필수)
    # 윈도우 예: 'C:/Windows/Fonts/malgun.ttf', 맥 예: 'AppleGothic'
    font_path = "C:/Windows/Fonts/malgun.ttf" 
    
    txt_clip = TextClip(hook_text, font=font_path, fontsize=80, color='white', 
                        bg_color='black', method='caption', size=(900, None))
    txt_clip = txt_clip.set_pos('center').set_duration(video_duration)
    
    # 비디오 합성
    final_video = CompositeVideoClip([bg_clip, txt_clip])
    final_video = final_video.set_audio(audio_clip)
    
    # 영상 렌더링 (초당 프레임 24)
    final_video.write_videofile(output_file, fps=24, codec="libx264", audio_codec="aac")

# ==========================================
# 6. 메인 실행 프로세스
# ==========================================
if __name__ == "__main__":
    print("1. 뉴스 검색 중...")
    news_title, news_desc = get_latest_hongsam_news()
    
    if news_title:
        print(f"뉴스 찾음: {news_title}")
        print("2. 틱톡 대본 및 SEO 생성 중...")
        content_data = generate_tiktok_content(news_title, news_desc)
        
        if content_data:
            print(f"후킹 텍스트: {content_data['hook_text']}")
            
            # 틱톡 본문 내용(SEO 캡션) 저장
            with open("tiktok_caption.txt", "w", encoding="utf-8") as f:
                f.write(content_data['seo_caption'])
            print("SEO 캡션이 'tiktok_caption.txt'에 저장되었습니다.")
            
            print("3. TTS 오디오 생성 중...")
            audio_path = text_to_speech(content_data['voice_script'], "voice.mp3")
            
            print("4. 비디오 렌더링 시작...")
            create_tiktok_video(content_data['hook_text'], audio_path, "final_tiktok_hongsam.mp4")
            
            print("🎉 모든 작업 완료! 'final_tiktok_hongsam.mp4'를 확인하세요.")
    else:
        print("뉴스를 가져오지 못했습니다.")
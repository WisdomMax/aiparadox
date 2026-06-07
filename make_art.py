#!/usr/bin/env python3
import os
import sys
import subprocess
import shutil
import json
import urllib.request
import datetime

# 설정 변수
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(BASE_DIR, "input")
BACKUP_DIR = os.path.join(INPUT_DIR, "backup")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
TEMP_DIR = os.path.join(BASE_DIR, "temp_frames")
MANIFEST_PATH = os.path.join(BASE_DIR, "art_manifest.json")

SUPPORTED_EXTENSIONS = ('.mp4', '.mov', '.avi', '.mkv', '.webm')

# ========================================================
# 폰트 및 디자인 설정 (사용자가 직접 변경 가능)
# ========================================================
SELECTED_FONT = "dot"
BAR_HEIGHT_RATIO = 0.08
BRAND_NAME = "AI PARADOX"
# ========================================================

def load_env():
    env = {}
    env_path = os.path.join(BASE_DIR, ".env")
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    env[key.strip()] = val.strip()
    return env

def get_font_path():
    if SELECTED_FONT == "dot":
        return os.path.join(BASE_DIR, "art_font_dot.ttf")
    elif SELECTED_FONT == "pixel":
        return os.path.join(BASE_DIR, "art_font_pixel.ttf")
    elif SELECTED_FONT == "modern":
        return os.path.join(BASE_DIR, "art_font_modern.ttf")
    elif SELECTED_FONT == "hand":
        return os.path.join(BASE_DIR, "art_font_hand.ttf")
    else:
        return os.path.join(BASE_DIR, "art_font.ttf")

def setup_directories():
    for folder in [INPUT_DIR, BACKUP_DIR, OUTPUT_DIR, TEMP_DIR]:
        if not os.path.exists(folder):
            os.makedirs(folder)

def check_dependencies():
    if not shutil.which("ffmpeg"):
        print("[에러] ffmpeg이 설치되어 있지 않습니다.")
        sys.exit(1)
    if not shutil.which("ffprobe"):
        print("[에러] ffprobe이 설치되어 있지 않습니다.")
        sys.exit(1)
    font_path = get_font_path()
    if not os.path.exists(font_path):
        print(f"[경고] 설정된 폰트 파일이 없습니다: {font_path}")

def get_video_dimensions(file_path):
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "json",
        file_path
    ]
    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        data = json.loads(result.stdout)
        width = int(data['streams'][0]['width'])
        height = int(data['streams'][0]['height'])
        return width, height
    except Exception as e:
        print(f"[경고] 해상도 구하기 실패, 기본값 720x1280 적용: {e}")
        return 720, 1280

def calculate_due_date(days_ahead):
    """오늘로부터 days_ahead 일 뒤의 한국 시간 오후 6시를 UTC 표준시(Z 포맷)로 반환합니다.
    한국 표준시(KST, +09:00) 18:00은 UTC 기준 09:00 (오전 9시) 입니다.
    """
    now = datetime.datetime.now()
    target_date = now + datetime.timedelta(days=days_ahead)
    # 한국 18시는 UTC 9시로 고정
    due_datetime_utc = datetime.datetime(target_date.year, target_date.month, target_date.day, 9, 0, 0)
    return due_datetime_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

def extract_frames():
    setup_directories()
    check_dependencies()
    
    video_files = sorted([
        f for f in os.listdir(INPUT_DIR) 
        if os.path.isfile(os.path.join(INPUT_DIR, f)) and f.lower().endswith(SUPPORTED_EXTENSIONS)
    ])
    
    if not video_files:
        print("[안내] 'input' 폴더에 신규 동영상이 없습니다.")
        return
        
    manifest = []
    existing_data = {}
    if os.path.exists(MANIFEST_PATH):
        try:
            with open(MANIFEST_PATH, 'r', encoding='utf-8') as f:
                for item in json.load(f):
                    existing_data[item['original_filename']] = item
        except Exception:
            pass
            
    print(f"총 {len(video_files)}개의 비디오 분석 및 프레임 추출을 시작합니다...")
    
    for i, video in enumerate(video_files, 1):
        art_num = f"No. {i:03d}"
        full_path = os.path.join(INPUT_DIR, video)
        frame_filename = f"frame_{i:03d}.jpg"
        frame_path = os.path.join(TEMP_DIR, frame_filename)
        
        print(f"[{art_num}] 프레임 추출 중: {video}")
        cmd = [
            "ffmpeg", "-y",
            "-ss", "00:00:01",
            "-i", full_path,
            "-vframes", "1",
            "-f", "image2",
            frame_path
        ]
        
        try:
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        except subprocess.CalledProcessError:
            cmd_fallback = [
                "ffmpeg", "-y",
                "-i", full_path,
                "-vframes", "1",
                "-f", "image2",
                frame_path
            ]
            try:
                subprocess.run(cmd_fallback, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            except Exception:
                frame_path = ""
                
        existing_title = existing_data.get(video, {}).get("title", "")
        
        manifest.append({
            "art_num": art_num,
            "original_filename": video,
            "video_path": full_path,
            "frame_path": frame_path,
            "title": existing_title
        })
        
    with open(MANIFEST_PATH, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        
    print("\n========================================================")
    print(f"[1단계 완료] 프레임 추출 및 매니페스트 생성이 끝났습니다.")
    print("========================================================\n")

def upload_to_r2(local_file_path, filename, env):
    account_id = env.get("CLOUDFLARE_ACCOUNT_ID")
    api_token = env.get("CLOUDFLARE_API_TOKEN")
    bucket_name = env.get("CLOUDFLARE_BUCKET_NAME")
    public_domain = env.get("CLOUDFLARE_PUBLIC_URL")
    
    if not all([account_id, api_token, bucket_name, public_domain]) or "your_" in api_token:
        print("[R2 경고] R2 자격 증명이 비어있거나 올바르지 않습니다. 업로드를 생략합니다.")
        return None
        
    s3_key = f"videos/{filename}"
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/r2/buckets/{bucket_name}/objects/{s3_key}"
    print(f"[R2] Cloudflare API 직접 업로드 중: {filename}...")
    
    try:
        with open(local_file_path, "rb") as f:
            file_data = f.read()
            
        req = urllib.request.Request(
            url,
            data=file_data,
            headers={
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "video/mp4"
            },
            method="PUT"
        )
        
        with urllib.request.urlopen(req) as response:
            res_body = json.loads(response.read().decode("utf-8"))
            if res_body.get("success"):
                public_url = f"{public_domain}/{s3_key}"
                print(f"[R2] 직접 업로드 성공! 주소: {public_url}")
                return public_url
            else:
                print(f"[R2 에러] 업로드 응답 실패: {res_body.get('errors')}")
                return None
    except urllib.error.HTTPError as e:
        print(f"[R2 에러] HTTP {e.code} - {e.reason}", file=sys.stderr)
        try:
            print(f"상세 에러: {e.read().decode('utf-8')}", file=sys.stderr)
        except Exception:
            pass
        return None
    except Exception as e:
        print(f"[R2 에러] 업로드 예외 발생: {e}")
        return None

def publish_to_buffer(video_url, title, display_num, due_at, env, description=""):
    """Buffer.com GraphQL API를 이용해 지정된 예약 시간에 비디오를 대기열로 보냅니다."""
    token = env.get("BUFFER_ACCESS_TOKEN")
    if not token:
        print("[Buffer 경고] BUFFER_ACCESS_TOKEN이 누락되었습니다.")
        return
        
    channels = {
        "instagram": env.get("BUFFER_PROFILE_ID_INSTAGRAM"),
        "youtube": env.get("BUFFER_PROFILE_ID_YOUTUBE_SHORTS"),
        "tiktok": env.get("BUFFER_PROFILE_ID_TIKTOK")
    }
    
    hashtag_str = "#AIArt #Surrealism #LoopVideo #AIParadox #Shorts #AIアート #超現實主義"
    if description:
        post_text = f"[{display_num}]   {title}   ::   {BRAND_NAME}\n\n\"{description}\"\n\n{hashtag_str}"
    else:
        post_text = f"[{display_num}]   {title}   ::   {BRAND_NAME}\n\n{hashtag_str}"
    
    success_channels = []
    
    for service, chan_id in channels.items():
        if not chan_id or "your_" in chan_id or chan_id == "":
            continue
            
        print(f"[Buffer] {service.upper()} 예약 요청 ({due_at}) 전송 중...")
        
        # Buffer GraphQL Schema 변수
        # input 타입은 PostInput이 아니라 CreatePostInput입니다.
        mutation = """
        mutation CreatePost($input: CreatePostInput!) {
          createPost(input: $input) {
            ... on PostActionSuccess {
              post {
                id
                dueAt
              }
            }
            ... on MutationError {
              message
            }
          }
        }
        """
        
        post_input = {
            "channelId": chan_id,
            "text": post_text,
            "schedulingType": "automatic",
            "mode": "customScheduled",
            "dueAt": due_at,
            "assets": [
                {
                    "video": {
                        "url": video_url,
                        "metadata": {
                            "title": title or "Artwork Video"
                        }
                    }
                }
            ]
        }
        
        # 플랫폼별 맞춤형 메타데이터 주입
        metadata = {}
        svc = service.lower()
        
        if "instagram" in svc:
            metadata["instagram"] = {
                "type": "reel",
                "shouldShareToFeed": True
            }
        elif "youtube" in svc:
            metadata["youtube"] = {
                "title": title[:100] if title else "Shorts Video", # 유튜브 제목 최대 100자 한도
                "privacy": "public",
                "categoryId": "24" # Entertainment 카테고리 ID
            }
        elif "tiktok" in svc:
            metadata["tiktok"] = {
                "title": post_text[:150] # 틱톡 제목 최대 150자 한도
            }

        if metadata:
            post_input["metadata"] = metadata
            
        payload = {"query": mutation, "variables": {"input": post_input}}
        data = json.dumps(payload).encode("utf-8")
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}"
        }
        
        req = urllib.request.Request("https://api.buffer.com", data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req) as response:
                res = json.loads(response.read().decode("utf-8"))
                if "errors" in res:
                    print(f" - [{service.upper()} 실패] API 오류: {res['errors']}")
                else:
                    create_res = res.get("data", {}).get("createPost", {})
                    if "message" in create_res:
                        print(f" - [{service.upper()} 실패] 검증 메시지: {create_res['message']}")
                    else:
                        scheduled_time = create_res.get("post", {}).get("dueAt", "")
                        print(f" - [{service.upper()} 성공] 예약 완료! (예약시간: {scheduled_time})")
                        success_channels.append(service)
        except urllib.error.HTTPError as e:
            print(f" - [{service.upper()} 실패] 전송 오류: HTTP Error {e.code}: {e.reason}")
            try:
                # 400 Bad Request의 상세 사유 출력
                error_body = e.read().decode('utf-8')
                print(f"   [상세 에러 내용] {error_body}")
            except Exception:
                pass
        except Exception as e:
            print(f" - [{service.upper()} 실패] 예외 오류: {e}")
            
    return success_channels

    return success_channels

def generate_archive_files(processed_artworks):
    html_path = os.path.join(BASE_DIR, "gallery.html")
    md_path = os.path.join(BASE_DIR, "artworks.md")
    
    if not processed_artworks:
        return
        
    # 가장 최근에 변환 완료된 작품을 히어로 전시작으로 선정
    hero_item = processed_artworks[-1]
    hero_num = hero_item["num"]
    hero_title = hero_item["title"]
    hero_filename = hero_item["filename"]
    hero_desc = hero_item.get("description", "A breathtaking digital reality crafted by autonomous vision.")
    hero_rel_path = f"output/{hero_filename}"
    
    html_cards = ""
    for item in processed_artworks:
        num = item["num"]
        title = item["title"]
        filename = item["filename"]
        desc = item.get("description", "A breathtaking digital reality crafted by autonomous vision.")
        rel_path = f"output/{filename}"
        
        html_cards += f"""
        <div class="card" data-num="{num}" data-title="{title}" data-desc="{desc.replace('"', '&quot;')}" data-src="{rel_path}" onclick="openSpotlight(this)" onmouseenter="this.querySelector('video').play()" onmouseleave="this.querySelector('video').pause(); this.querySelector('video').currentTime = 0;">
            <div class="video-container">
                <video src="{rel_path}" loop muted playsinline></video>
                <div class="play-hint">HOVER TO PLAY</div>
            </div>
            <div class="info">
                <div class="num">[{num}]</div>
                <div class="title">"{title}"</div>
                <div class="brand">{BRAND_NAME}</div>
            </div>
        </div>
        """
        
    html_content = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{BRAND_NAME} - Virtual Art Museum</title>
    <link href="https://fonts.googleapis.com/css2?family=VT323&family=Inter:wght@300;400;500;600&family=Cinzel:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #050608;
            --surface-color: rgba(255, 255, 255, 0.02);
            --border-color: rgba(255, 255, 255, 0.05);
            --accent-glow: rgba(0, 242, 254, 0.15);
            --accent-glow-strong: rgba(0, 242, 254, 0.4);
            --text-primary: #ffffff;
            --text-secondary: #a0a5b5;
            --neon-blue: #00f2fe;
            --neon-purple: #4facfe;
        }}
        
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ background-color: var(--bg-color); color: var(--text-primary); font-family: 'Inter', sans-serif; min-height: 100vh; padding: 0; overflow-x: hidden; }}
        
        /* 스크롤바 디자인 */
        ::-webkit-scrollbar {{ width: 8px; }}
        ::-webkit-scrollbar-track {{ background: #050608; }}
        ::-webkit-scrollbar-thumb {{ background: #1a1c23; border-radius: 4px; }}
        ::-webkit-scrollbar-thumb:hover {{ background: #2d313f; }}

        /* 갤러리 메인 컨테이너 */
        .museum-wrapper {{ max-width: 1400px; margin: 0 auto; padding: 40px 20px; }}

        /* 럭셔리 전시관 헤더 */
        header {{ text-align: center; margin-bottom: 60px; position: relative; }}
        header h1 {{ font-family: 'Cinzel', serif; font-size: 3.5rem; font-weight: 600; letter-spacing: 12px; text-transform: uppercase; margin-bottom: 15px; background: linear-gradient(135deg, #fff 30%, #a0a5b5 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
        header p {{ font-family: 'VT323', monospace; font-size: 1.5rem; color: var(--neon-blue); letter-spacing: 3px; text-shadow: 0 0 10px rgba(0, 242, 254, 0.3); }}

        /* 히어로 스포트라이트 관 (최신 전시관) */
        .spotlight-hero {{ display: flex; background: linear-gradient(180deg, rgba(255,255,255,0.01) 0%, rgba(255,255,255,0.03) 100%); border: 1px solid var(--border-color); border-radius: 24px; padding: 40px; margin-bottom: 80px; gap: 40px; align-items: center; backdrop-filter: blur(20px); box-shadow: 0 30px 60px rgba(0,0,0,0.5), inset 0 1px 0 rgba(255,255,255,0.05); position: relative; overflow: hidden; }}
        .spotlight-hero::before {{ content: ''; position: absolute; top: -50%; left: -50%; width: 200%; height: 200%; background: radial-gradient(circle, var(--accent-glow) 0%, transparent 60%); pointer-events: none; }}
        
        .hero-player {{ flex: 1.2; aspect-ratio: 16/9; background: #000; border-radius: 16px; overflow: hidden; border: 1px solid rgba(255,255,255,0.08); box-shadow: 0 20px 40px rgba(0,0,0,0.6); position: relative; }}
        .hero-player video {{ width: 100%; height: 100%; object-fit: cover; }}
        
        .hero-meta {{ flex: 1; display: flex; flex-direction: column; gap: 20px; z-index: 1; }}
        .hero-badge {{ font-family: 'VT323', monospace; font-size: 1.3rem; color: var(--neon-blue); letter-spacing: 2px; text-transform: uppercase; }}
        .hero-title {{ font-family: 'Cinzel', serif; font-size: 2.8rem; font-weight: 600; line-height: 1.2; text-shadow: 0 2px 10px rgba(0,0,0,0.5); }}
        .hero-desc {{ font-size: 1.15rem; line-height: 1.8; color: var(--text-secondary); font-weight: 300; border-left: 3px solid var(--neon-blue); padding-left: 20px; margin: 10px 0; }}
        .hero-brand {{ font-family: 'VT323', monospace; font-size: 1.4rem; color: var(--text-secondary); opacity: 0.6; }}

        /* 전시실 섹션 타이틀 */
        .section-title {{ font-family: 'Cinzel', serif; font-size: 1.8rem; letter-spacing: 4px; margin-bottom: 30px; text-transform: uppercase; border-bottom: 1px solid var(--border-color); padding-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }}
        .section-title span {{ font-size: 0.9rem; font-family: 'VT323', monospace; color: var(--neon-purple); letter-spacing: 2px; }}

        /* 아카이브 전시실 그리드 */
        .gallery-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 40px; width: 100%; padding-bottom: 60px; }}
        
        .card {{ background: var(--surface-color); border: 1px solid var(--border-color); border-radius: 16px; overflow: hidden; backdrop-filter: blur(10px); transition: all 0.5s cubic-bezier(0.165, 0.84, 0.44, 1); cursor: pointer; position: relative; box-shadow: 0 10px 30px rgba(0,0,0,0.3); }}
        .card::after {{ content: ''; position: absolute; inset: 0; border-radius: 16px; border: 1px solid transparent; background: linear-gradient(135deg, var(--neon-blue), var(--neon-purple)) border-box; -webkit-mask: linear-gradient(#fff 0 0) padding-box, linear-gradient(#fff 0 0); -webkit-mask-composite: destination-out; mask-composite: exclude; opacity: 0; transition: opacity 0.5s ease; }}
        
        .card:hover {{ transform: translateY(-12px); border-color: transparent; box-shadow: 0 20px 45px rgba(0, 0, 0, 0.6), 0 0 30px var(--accent-glow); }}
        .card:hover::after {{ opacity: 0.6; }}
        
        .video-container {{ width: 100%; aspect-ratio: 9/16; background: #000000; position: relative; overflow: hidden; }}
        video {{ width: 100%; height: 100%; object-fit: cover; transition: transform 0.6s cubic-bezier(0.165, 0.84, 0.44, 1); }}
        .card:hover video {{ transform: scale(1.04); }}
        
        .play-hint {{ position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); background: rgba(0, 0, 0, 0.75); border: 1px solid rgba(255, 255, 255, 0.15); padding: 10px 20px; border-radius: 30px; font-size: 0.75rem; letter-spacing: 2px; font-weight: 500; pointer-events: none; opacity: 0.8; transition: all 0.3s ease; backdrop-filter: blur(5px); }}
        .card:hover .play-hint {{ opacity: 0; transform: translate(-50%, -50%) scale(0.9); }}
        
        .info {{ padding: 24px; text-align: center; font-family: 'VT323', monospace; background: rgba(0, 0, 0, 0.4); border-top: 1px solid var(--border-color); position: relative; z-index: 1; }}
        .info .num {{ font-size: 1.5rem; color: var(--neon-blue); margin-bottom: 6px; text-shadow: 0 0 10px rgba(0, 242, 254, 0.2); }}
        .info .title {{ font-size: 1.35rem; color: var(--text-primary); margin-bottom: 8px; font-weight: 400; }}
        .info .brand {{ font-size: 1rem; color: var(--text-secondary); letter-spacing: 1.5px; opacity: 0.6; }}

        /* 푸터 */
        footer {{ text-align: center; padding: 60px 0 20px 0; border-top: 1px solid var(--border-color); font-size: 0.8rem; color: var(--text-secondary); letter-spacing: 1.5px; opacity: 0.4; }}

        /* ======================================================== */
        /* 스포트라이트 모달 뷰어 (Virtual Spotlight Room) */
        /* ======================================================== */
        .spotlight-modal {{ position: fixed; inset: 0; z-index: 1000; background: rgba(3, 4, 6, 0.98); backdrop-filter: blur(30px); display: flex; align-items: center; justify-content: center; opacity: 0; pointer-events: none; transition: opacity 0.5s cubic-bezier(0.165, 0.84, 0.44, 1); padding: 40px; }}
        .spotlight-modal.active {{ opacity: 1; pointer-events: auto; }}
        
        .modal-content {{ display: flex; max-width: 1100px; width: 100%; background: rgba(255, 255, 255, 0.01); border: 1px solid rgba(255, 255, 255, 0.07); border-radius: 28px; overflow: hidden; box-shadow: 0 50px 100px rgba(0,0,0,0.8), 0 0 80px rgba(0, 242, 254, 0.08); transform: scale(0.95); transition: transform 0.5s cubic-bezier(0.165, 0.84, 0.44, 1); position: relative; }}
        .spotlight-modal.active .modal-content {{ transform: scale(1); }}
        
        .modal-player-side {{ flex: 1; aspect-ratio: 9/16; background: #000; max-height: 80vh; overflow: hidden; display: flex; align-items: center; }}
        .modal-player-side video {{ width: 100%; height: 100%; object-fit: cover; }}
        
        .modal-info-side {{ flex: 1.2; padding: 60px; display: flex; flex-direction: column; justify-content: center; gap: 30px; position: relative; }}
        .modal-info-side::before {{ content: ''; position: absolute; top: 0; right: 0; width: 100%; height: 100%; background: radial-gradient(circle at 80% 20%, rgba(79, 172, 254, 0.08) 0%, transparent 60%); pointer-events: none; }}
        
        .modal-close {{ position: absolute; top: 30px; right: 30px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); width: 48px; height: 48px; border-radius: 50%; color: white; font-size: 1.5rem; display: flex; align-items: center; justify-content: center; cursor: pointer; transition: all 0.3s ease; z-index: 10; }}
        .modal-close:hover {{ background: rgba(255,255,255,0.1); border-color: var(--neon-blue); color: var(--neon-blue); box-shadow: 0 0 15px rgba(0, 242, 254, 0.3); transform: rotate(90deg); }}
        
        .modal-num {{ font-family: 'VT323', monospace; font-size: 1.6rem; color: var(--neon-blue); letter-spacing: 2px; }}
        .modal-title {{ font-family: 'Cinzel', serif; font-size: 3.2rem; font-weight: 600; line-height: 1.2; color: #ffffff; text-shadow: 0 2px 10px rgba(0,0,0,0.5); }}
        .modal-desc {{ font-size: 1.25rem; line-height: 1.9; color: var(--text-secondary); font-weight: 300; border-left: 4px solid var(--neon-blue); padding-left: 24px; margin: 10px 0; font-style: italic; }}
        .modal-brand {{ font-family: 'VT323', monospace; font-size: 1.5rem; color: var(--text-secondary); opacity: 0.5; }}
        
        @media (max-width: 900px) {{
            .spotlight-hero {{ flex-direction: column; padding: 20px; }}
            .modal-content {{ flex-direction: column; max-height: 90vh; overflow-y: auto; }}
            .modal-player-side {{ max-height: 50vh; }}
            .modal-info-side {{ padding: 30px; }}
            .modal-title {{ font-size: 2.2rem; }}
        }}
    </style>
</head>
<body>
    <div class="museum-wrapper">
        <header>
            <h1>{BRAND_NAME}</h1>
            <p>VIRTUAL ART MUSEUM</p>
        </header>
        
        <!-- 히어로 스포트라이트 관 -->
        <div class="section-title">
            SPOTLIGHT EXHIBITION <span>NEW ARRIVAL</span>
        </div>
        <div class="spotlight-hero">
            <div class="hero-player">
                <video src="{hero_rel_path}" loop autoplay muted playsinline></video>
            </div>
            <div class="hero-meta">
                <div class="hero-badge">No. {hero_num} Spotlight</div>
                <h2 class="hero-title">{hero_title}</h2>
                <p class="hero-desc">"{hero_desc}"</p>
                <div class="hero-brand">Exhibited by {BRAND_NAME}</div>
            </div>
        </div>
        
        <!-- 아카이브 전시실 목록 -->
        <div class="section-title">
            ARCHIVE HALL <span>ALL ARTWORKS</span>
        </div>
        <div class="gallery-grid">
            {html_cards}
        </div>
        
        <footer>
            &copy; 2026 {BRAND_NAME} Virtual Exhibition. Created & Curated by Artificial Intelligence.
        </footer>
    </div>

    <!-- 스포트라이트 모달 극장 뷰어 -->
    <div id="spotlightModal" class="spotlight-modal" onclick="closeSpotlightOnOverlay(event)">
        <div class="modal-content">
            <button class="modal-close" onclick="closeSpotlight()">&times;</button>
            <div class="modal-player-side">
                <video id="modalVideo" loop playsinline></video>
            </div>
            <div class="modal-info-side">
                <div id="modalNum" class="modal-num"></div>
                <h2 id="modalTitle" class="modal-title"></h2>
                <p id="modalDesc" class="modal-desc"></p>
                <div class="modal-brand">Curated by {BRAND_NAME}</div>
            </div>
        </div>
    </div>

    <script>
        const modal = document.getElementById('spotlightModal');
        const modalVideo = document.getElementById('modalVideo');
        const modalNum = document.getElementById('modalNum');
        const modalTitle = document.getElementById('modalTitle');
        const modalDesc = document.getElementById('modalDesc');

        function openSpotlight(card) {{
            const num = card.getAttribute('data-num');
            const title = card.getAttribute('data-title');
            const desc = card.getAttribute('data-desc');
            const src = card.getAttribute('data-src');

            modalNum.innerText = `[No. ${{num}}]`;
            modalTitle.innerText = title;
            modalDesc.innerText = `"${{desc}}"`;
            modalVideo.src = src;
            
            // 모달 안에서 상세 관람할 때는 음소거를 해제하여 오디오 재생
            modalVideo.muted = false;

            modal.classList.add('active');
            modalVideo.play().catch(err => console.log("Play failed: ", err));
        }}

        function closeSpotlight() {{
            modal.classList.remove('active');
            modalVideo.pause();
            modalVideo.src = "";
            modalVideo.muted = true; // 안전하게 음소거 원복
        }}

        function closeSpotlightOnOverlay(event) {{
            if (event.target === modal) {{
                closeSpotlight();
            }}
        }}
    </script>
</body>
</html>
"""
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"[아카이브] 갤러리 HTML 업데이트 완료: {html_path}")

    md_rows = ""
    for item in processed_artworks:
        md_rows += f"| {item['num']} | \"{item['title']}\" | [{item['filename']}](file://{os.path.join(OUTPUT_DIR, item['filename'])}) |\n"
        
    md_content = f"""# {BRAND_NAME} - 예술 작품 도서관 (Artworks Archive)

인공지능 초현실주의 채널 **{BRAND_NAME}**의 예술 작품 목록입니다. 새로운 비디오를 변환할 때마다 목록이 실시간으로 자동 갱신됩니다.

## 🎬 작품 목록 (Catalog)

| 작품 번호 | 작품 제목 (Artwork Title) | 완성본 비디오 파일 링크 |
| :--- | :--- | :--- |
{md_rows}
---
### 📂 주요 폴더 바로가기
* 💾 **[완성 비디오 저장 폴더 (output)](file://{OUTPUT_DIR})**
* 📁 **[감시 입력 폴더 (input)](file://{INPUT_DIR})**
* 📦 **[원본 백업 폴더 (backup)](file://{BACKUP_DIR})**
* 🌐 **[비주얼 웹 갤러리 열기 (gallery.html)](file://{html_path})**
"""
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md_content)
    print(f"[아카이브] 마크다운 카탈로그 업데이트 완료: {md_path}")

def apply_art():
    check_dependencies()
    
    if not os.path.exists(MANIFEST_PATH):
        print(f"[에러] 매니페스트 파일이 존재하지 않습니다: {MANIFEST_PATH}")
        return
        
    with open(MANIFEST_PATH, 'r', encoding='utf-8') as f:
        manifest = json.load(f)
        
    print(f"총 {len(manifest)}개의 비디오 변환 작업을 시작합니다...")
    
    env = load_env()
    auto_upload = env.get("AUTO_UPLOAD_TO_BUFFER", "False").lower() == "true"
    
    success_count = 0
    temp_text_path = os.path.join(BASE_DIR, "temp_text.txt")
    font_path = get_font_path()
    
    processed_artworks = []
    
    for i, item in enumerate(manifest, 1):
        art_num = item["art_num"]
        video = item["original_filename"]
        title = item["title"]
        video_path = item["video_path"]
        description = item.get("description", "")
        
        if not title:
            title = os.path.splitext(video)[0]
            
        print(f"\n[{art_num}] 변환 중...")
        print(f"제목: \"{title}\"")
        
        video_w, video_h = get_video_dimensions(video_path)
        display_num = art_num.replace("No. ", "")
        
        # 도트 스타일 텍스트 형식
        if SELECTED_FONT in ["dot", "pixel"]:
            text_content = f"[{display_num}]   {title}   ::   {BRAND_NAME}"
        elif SELECTED_FONT == "hand":
            text_content = f"{display_num}  •  {title}  •  {BRAND_NAME}"
        else:
            text_content = f"{display_num}   •   \"{title}\"   •   {BRAND_NAME}"
        
        with open(temp_text_path, 'w', encoding='utf-8') as tf:
            tf.write(text_content)
            
        char_count = len(text_content)
        
        if SELECTED_FONT == "dot":
            char_width_ratio = 0.40
            font_ratio = 0.035
        elif SELECTED_FONT == "pixel":
            char_width_ratio = 0.55
            font_ratio = 0.024
        elif SELECTED_FONT == "hand":
            char_width_ratio = 0.70
            font_ratio = 0.025
        else:
            char_width_ratio = 0.60
            font_ratio = 0.020
            
        max_font_size_by_width = int((video_w * 0.85) / (char_count * char_width_ratio))
        base_font_size_by_height = int(video_h * font_ratio)
        
        font_size = min(base_font_size_by_height, max_font_size_by_width)
        if font_size < 12:
            font_size = 12
            
        box_y = video_h - int(video_h * BAR_HEIGHT_RATIO)
        box_height = int(video_h * BAR_HEIGHT_RATIO)
        text_y_center = video_h - int(video_h * (BAR_HEIGHT_RATIO / 2))
        
        clean_title = "".join([c if c.isalnum() or c in (' ', '_', '-') else '' for c in title])
        clean_title = clean_title.replace(' ', '_')
        output_filename = f"Art_{display_num}_{clean_title}.mp4"
        output_path = os.path.join(OUTPUT_DIR, output_filename)
        
        filter_str = (
            f"drawbox=x=0:y={box_y}:w=iw:h={box_height}:color=black:t=fill,"
            f"drawtext=fontfile='{font_path}':textfile='{temp_text_path}':fontcolor=white:"
            f"fontsize={font_size}:x=(w-tw)/2:y={text_y_center}-(th/2)"
        )
        
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vf", filter_str,
            "-c:v", "libx264",
            "-crf", "23",
            "-c:a", "copy",
            output_path
        ]
        
        try:
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
            print(f"[완료] 저장됨: {output_path}")
            
            # 아카이빙용 데이터 추가
            processed_artworks.append({
                "num": display_num,
                "title": title,
                "filename": output_filename,
                "description": description
            })
            
            # Buffer 자동 업로드 연동 로직
            if auto_upload:
                due_at = calculate_due_date(i)
                print(f"[{art_num}] Buffer 자동 예약 활성화 (배정 예약시간: {due_at})...")
                
                public_url = upload_to_r2(output_path, output_filename, env)
                if public_url:
                    published = publish_to_buffer(public_url, title, display_num, due_at, env, description)
                    if published:
                        print(f"[{art_num}] 최종 Buffer 예약 등록 성공 채널: {published}")
                    else:
                        print(f"[{art_num}] Buffer 예약 포스팅 생성에 실패하였습니다.")
                else:
                    print(f"[{art_num}] Cloudflare R2 업로드 실패로 포스팅 예약을 생략합니다.")
            
            # 원본 백업
            backup_path = os.path.join(BACKUP_DIR, video)
            if os.path.exists(backup_path):
                base, ext = os.path.splitext(video)
                backup_path = os.path.join(BACKUP_DIR, f"{base}_{display_num}{ext}")
            
            shutil.move(video_path, backup_path)
            success_count += 1
        except subprocess.CalledProcessError as e:
            print(f"[오류 발생] {video} 변환 실패!")
            print(e.stderr)
            
    if os.path.exists(temp_text_path):
        os.remove(temp_text_path)
        
    if os.path.exists(TEMP_DIR):
        shutil.rmtree(TEMP_DIR)
        
    if os.path.exists(MANIFEST_PATH):
        os.remove(MANIFEST_PATH)
        
    # 성공한 파일들이 있을 경우 아카이브(HTML, MD) 파일을 자동 생성합니다.
    if processed_artworks:
        generate_archive_files(processed_artworks)
        
    print(f"\n========================================================")
    print(f"[2단계 완료] 변환 작업이 종료되었습니다.")
    print(f"성공: {success_count} / 전체: {len(manifest)}")
    print(f"출력 폴더: {OUTPUT_DIR}")
    print("========================================================\n")

def main():
    if len(sys.argv) < 2:
        print("사용법:")
        print("  python3 make_art.py extract")
        print("  python3 make_art.py apply")
        return
        
    cmd = sys.argv[1].lower()
    if cmd == "extract":
        extract_frames()
    elif cmd == "apply":
        apply_art()

if __name__ == "__main__":
    main()

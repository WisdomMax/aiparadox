#!/usr/bin/env python3
import os
import sys
import time
import subprocess
import shutil

# ==========================================
# 기본 설정 변수 (사용자가 여기서 조정 가능)
# ==========================================
# 가리기 모드 선택: 
# "bar"  -> 하단 전체를 검은색 띠로 가리기 (추천: 해상도가 달라도 안정적임)
# "box"  -> 우측 하단의 글씨 영역만 검은색 박스로 가리기
# "crop" -> 하단 글씨 영역을 잘라내고 비율을 유지하도록 크롭 (화면이 조금 잘림)
DEFAULT_MODE = "bar"

# 1. 하단 전체 가리기 (bar) 설정
# 하단 몇 %를 가릴지 결정 (0.08 = 하단 8%)
BAR_HEIGHT_RATIO = 0.08  

# 2. 우측 하단 글씨만 가리기 (box) 설정
# 글자가 있는 영역의 가로/세로 비율 좌표 (0~1 범위)
BOX_X_START = 0.62     # 왼쪽에서 가로 크기의 62% 지점부터 시작
BOX_WIDTH = 0.33       # 가로 크기의 33% 너비만큼 가림
BOX_Y_START = 0.90     # 위에서 세로 크기의 90% 지점부터 시작
BOX_HEIGHT = 0.06      # 세로 크기의 6% 높이만큼 가림

# 3. 크롭 (crop) 설정
# 하단 몇 %를 잘라낼지 결정 (0.08 = 하단 8%를 잘라냄)
CROP_HEIGHT_RATIO = 0.08

# 폴더 설정
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(BASE_DIR, "input")
BACKUP_DIR = os.path.join(INPUT_DIR, "backup")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

SUPPORTED_EXTENSIONS = ('.mp4', '.mov', '.avi', '.mkv', '.webm')

def setup_directories():
    """입력, 출력 및 백업 디렉토리를 생성합니다."""
    for folder in [INPUT_DIR, BACKUP_DIR, OUTPUT_DIR]:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"[알림] 폴더를 생성했습니다: {folder}")

def check_ffmpeg():
    """ffmpeg 설치 여부를 확인합니다."""
    if not shutil.which("ffmpeg"):
        print("[에러] ffmpeg이 설치되어 있지 않거나 PATH에 설정되어 있지 않습니다.")
        print("macOS 터미널에서 'brew install ffmpeg'을 실행하여 먼저 설치해 주세요.")
        sys.exit(1)

def get_ffmpeg_filter(mode):
    """지정된 모드에 맞는 ffmpeg 필터 옵션을 생성합니다."""
    if mode == "bar":
        return f"drawbox=x=0:y=ih-ih*{BAR_HEIGHT_RATIO}:w=iw:h=ih*{BAR_HEIGHT_RATIO}:color=black:t=fill"
    elif mode == "box":
        return f"drawbox=x=iw*{BOX_X_START}:y=ih*{BOX_Y_START}:w=iw*{BOX_WIDTH}:h=ih*{BOX_HEIGHT}:color=black:t=fill"
    elif mode == "crop":
        return f"crop=iw:ih-ih*{CROP_HEIGHT_RATIO}:0:0"
    else:
        print(f"[에러] 지원하지 않는 모드입니다: {mode}")
        sys.exit(1)

def is_file_copying(file_path, wait_interval=1.0):
    """파일이 복사 중이어서 크기가 계속 늘어나는 중인지 확인합니다."""
    try:
        initial_size = os.path.getsize(file_path)
        time.sleep(wait_interval)
        current_size = os.path.getsize(file_path)
        return initial_size != current_size
    except OSError:
        return True

def process_video(file_path, mode):
    """비디오에 워터마크 마스킹을 적용합니다."""
    file_name = os.path.basename(file_path)
    output_path = os.path.join(OUTPUT_DIR, file_name)
    
    print(f"\n[작업 시작] 파일명: {file_name}")
    print(f"[모드] {mode.upper()} 가리기 적용 중...")
    
    filter_str = get_ffmpeg_filter(mode)
    
    # FFmpeg 명령어 정의
    cmd = [
        "ffmpeg", "-y",
        "-i", file_path,
        "-vf", filter_str,
        "-c:v", "libx264",
        "-crf", "23",
        "-c:a", "copy",
        output_path
    ]
    
    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        print(f"[완료] 결과 파일 저장됨: {output_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[실패] {file_name} 처리 중 오류 발생!")
        print(f"[오류 메시지] {e.stderr}")
        return False

def scan_and_process(mode):
    """input 폴더를 스캔하여 동영상을 일괄 처리합니다."""
    # input 폴더 바로 하위의 비디오 파일만 탐색 (backup 폴더 제외)
    video_files = [
        f for f in os.listdir(INPUT_DIR) 
        if os.path.isfile(os.path.join(INPUT_DIR, f)) and f.lower().endswith(SUPPORTED_EXTENSIONS)
    ]
    
    if not video_files:
        return 0
        
    print(f"\n총 {len(video_files)}개의 비디오를 발견했습니다. 처리를 시작합니다...")
    
    success_count = 0
    for video in video_files:
        full_path = os.path.join(INPUT_DIR, video)
        
        # 파일이 복사 중인지 체크
        print(f"[체크] {video} 파일이 완전히 생성되었는지 확인 중...")
        while is_file_copying(full_path):
            print(f"[대기] {video} 파일 복사 중... 완료될 때까지 기다립니다.")
            time.sleep(2)
            
        if process_video(full_path, mode):
            # 성공 시 원본 파일을 backup 폴더로 이동 (중복 처리 방지)
            backup_path = os.path.join(BACKUP_DIR, video)
            # 만약 백업 폴더에 이미 동일한 이름의 파일이 있으면 덮어씌우거나 이름을 변경
            if os.path.exists(backup_path):
                base, ext = os.path.splitext(video)
                backup_path = os.path.join(BACKUP_DIR, f"{base}_{int(time.time())}{ext}")
            
            try:
                shutil.move(full_path, backup_path)
                print(f"[백업] 원본 파일이 백업 폴더로 이동되었습니다: {backup_path}")
                success_count += 1
            except Exception as e:
                print(f"[에러] 원본 백업 실패: {e}")
        else:
            # 실패 시 에러 폴더로 이동하여 무한 루프에서 계속 시도하지 않도록 방지
            error_dir = os.path.join(INPUT_DIR, "error")
            if not os.path.exists(error_dir):
                os.makedirs(error_dir)
            try:
                shutil.move(full_path, os.path.join(error_dir, video))
                print(f"[경고] 처리에 실패하여 에러 폴더로 원본을 격리했습니다: {error_dir}")
            except Exception as e:
                print(f"[에러] 실패 파일 격리 실패: {e}")
                
    return success_count

def main():
    setup_directories()
    check_ffmpeg()
    
    # 파라미터 파싱
    mode = DEFAULT_MODE
    watch_mode = False
    
    # 아규먼트 확인
    args = sys.argv[1:]
    if "watch" in [a.lower() for a in args]:
        watch_mode = True
        # watch가 파라미터에 있으면 제외하고 모드 설정
        args = [a for a in args if a.lower() != "watch"]
        
    if args:
        arg_mode = args[0].lower()
        if arg_mode in ["bar", "box", "crop"]:
            mode = arg_mode
            
    if watch_mode:
        print("\n========================================================")
        print(f"[실시간 감시 모드 시작]")
        print(f"가리기 모드: {mode.upper()}")
        print(f"감시 대상 폴더: {INPUT_DIR}")
        print("동영상을 이 폴더에 넣어두면 자동으로 인식하여 처리합니다.")
        print("종료하려면 터미널 창에서 [Ctrl + C]를 누르세요.")
        print("========================================================\n")
        
        try:
            while True:
                scan_and_process(mode)
                time.sleep(2)  # 2초마다 input 폴더 감시
        except KeyboardInterrupt:
            print("\n[감시 모드 종료] 프로그램이 수동 종료되었습니다.")
    else:
        # 단회성 일괄 처리 실행
        success = scan_and_process(mode)
        if success == 0:
            print("\n========================================================")
            print(f"[안내] 'input' 폴더에 처리할 신규 동영상 파일이 없습니다.")
            print(f"동영상을 다음 경로에 넣어주세요: {INPUT_DIR}")
            print("지원 확장자: .mp4, .mov, .avi, .mkv, .webm")
            print("--------------------------------------------------------")
            print("실시간으로 폴더를 감시하여 자동 처리하고 싶다면:")
            print("python3 mask_videos.py watch  명령어로 실행하세요.")
            print("========================================================\n")

if __name__ == "__main__":
    main()

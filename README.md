# 🌌 AI PARADOX - Autonomous Art Video Pipeline

인공지능 초현실주의 예술 루프 비디오 채널 **AI PARADOX**의 콘텐츠 생산 및 다중 소셜 플랫폼 배포를 자동화하는 완전 자율형 파이프라인 시스템입니다.

이 시스템은 비디오 워터마크 마스킹, 레트로 타이포그래피 합성, Cloudflare R2 고속 직접 업로드, Buffer.com GraphQL API 연동을 통한 멀티 소셜 채널 예약 발행, 그리고 최첨단 반응형 가상 전시관(Virtual Art Museum) 최신화를 자율적으로 일괄 처리합니다.

---

## 🏛️ 파이프라인 핵심 아키텍처

```mermaid
graph TD
    A[Raw Video in input/] -->|1. Extract Frame| B(FFmpeg Frame Capture)
    B -->|2. Vision Analysis| C{AI Agent Antigravity}
    C -->|3. Creative Gen| D[Artistic Title & Muse Critic Description]
    D -->|4. Text Overlay| E(FFmpeg Video Encoding & Output Generation)
    E -->|5. Storage Upload| F(Cloudflare R2 Direct PUT API)
    F -->|6. Social Distribution| G[Buffer.com GraphQL Queue]
    G -->|7. Multi-Channel| H[Instagram Reels / TikTok / YouTube Shorts]
    E -->|8. Museum Update| I[Virtual Art Museum: gallery.html]
```

---

## ✨ 자율형 AI 에이전트 워크플로우 (Core Flow)

본 시스템은 번거로운 수동 타이틀/해설 작성 과정을 생략하고, AI 에이전트가 영상을 직접 감상하여 예술적 콘텐츠를 생산하도록 설계되었습니다.

1. **`make_art.py extract`**: 비디오에서 AI 판독용 프레임 이미지(`frame_xxx.jpg`)를 자동 추출합니다.
2. **AI 에이전트 시각 감상**: 에이전트가 추출된 프레임 이미지를 직접 관람하고 작품의 구도, 피사체, 색감 등을 분석합니다.
3. **독창적 메타데이터 창작**: 이미지 분석 결과에 걸맞은 몽환적인 **영문 제목(Title)** 및 **도슨트 평론풍 예술 해설(Description, 1~3줄)**을 즉흥적으로 창작하여 매니페스트(`art_manifest.json`)에 기록합니다.
4. **`make_art.py apply`**: 
   * **영상 합성**: 비디오 하단 영역에 검은색 마스킹 바를 두르고, 레트로 코딩 폰트(`VT323`)로 `[번호] 제목 :: AI PARADOX`를 렌더링(가로 해상도 한계선에 따라 폰트 크기 동적 스케일링 방어 코드 적용)하여 완성합니다.
   * **스토리지 업로드**: 완성된 비디오를 Cloudflare R2 버킷에 REST API(PUT)로 직접 쏘아 올려 고유의 퍼블릭 링크를 획득합니다.
   * **소셜 예약 발행**: Buffer API(GraphQL)를 통해 지정된 채널(인스타그램 릴스, 유튜브 쇼츠, 틱톡)에 **하루 1개씩(매일 18:00 KST)** 순차적으로 예약을 등록합니다. 본문에는 AI가 창작한 예술 평론글이 자동으로 캡션으로 동봉됩니다.

---

## 📁 디렉토리 구조 (Directory Structure)

```
20260607 Crop/
├── .gitignore               # 자격 증명(.env) 및 비디오 파일 유출 방지 설정
├── .env                     # API 토큰 및 채널 계정 설정 (로컬 전용, 커밋 제외)
├── make_art.py              # 파이프라인 제어 통합 실행 스크립트
├── gallery.html             # 가상 전시실 (Virtual Art Museum) 웹 페이지
├── artworks.md              # 마크다운 기반의 예술 작품 목록 카탈로그
├── art_font_dot.ttf         # 레트로 코딩 도트 폰트 (VT323)
├── input/                   # 변환 전 원본 비디오 감시 디렉토리
│   └── backup/              # 변환이 성공적으로 끝난 원본 비디오 백업 보관소
└── output/                  # 자막 마스킹 처리가 완료된 최종 예술 비디오 저장소
```

---

## ⚙️ 환경 설정 (.env)

로컬 실행을 위해 최상위 경로에 `.env` 파일을 작성해야 합니다. (이 파일은 `.gitignore`에 의해 깃허브 업로드 대상에서 철저하게 격리됩니다.)

```env
# Buffer.com API & Accounts
BUFFER_ACCESS_TOKEN=your_buffer_access_token
BUFFER_PROFILE_ID_INSTAGRAM=your_instagram_profile_id
BUFFER_PROFILE_ID_YOUTUBE_SHORTS=your_youtube_profile_id
BUFFER_PROFILE_ID_TIKTOK=your_tiktok_profile_id

# Cloudflare R2 Storage
CLOUDFLARE_ACCOUNT_ID=your_cloudflare_account_id
CLOUDFLARE_API_TOKEN=your_cloudflare_api_token
CLOUDFLARE_BUCKET_NAME=your_bucket_name
CLOUDFLARE_PUBLIC_URL=https://your-public-r2-domain.dev

# Config
AUTO_UPLOAD_TO_BUFFER=True
```

---

## 🛠️ 실행 방법 (Usage)

### 1단계: 원본 영상 준비
* `input/` 폴더에 변환하려는 원본 MP4 비디오 파일들을 넣어 둡니다.

### 2단계: 대표 프레임 추출 및 AI 감상 유도
```bash
python3 make_art.py extract
```
* 위 명령어 실행 후 `temp_frames/`에 비디오 프레임이 추출되면, AI 에이전트에게 **"영상을 보고 제목과 설명을 채워줘"**라고 요청합니다. 에이전트가 `art_manifest.json`에 영문 타이틀과 감각적인 1~3줄 해설을 수집하여 동적으로 기재합니다.

### 3단계: 렌더링, 업로드 및 소셜 배포 실행
```bash
python3 make_art.py apply
```
* 영상 마스킹 합성(FFmpeg), R2 업로드, Buffer 일일 1개 순차 예약(18:00 KST 고정), 그리고 `gallery.html`과 `artworks.md` 갱신이 원스톱으로 처리되고 원본 비디오는 `input/backup/`으로 자동 백업 이동됩니다.

---

## 🏛️ Virtual Art Museum (gallery.html)

인코딩 완료 후 자동으로 최신화되는 가상 전시관은 다음과 같은 모던 디지털 갤러리 디자인 사양을 갖추고 있습니다:
* **Spotlight Hero Section**: 최상단에 은은한 핀조명 효과와 함께 가장 최근에 Exhibited된 대표작을 대형 플레이어로 배치하고 우측에 AI의 평론 해설을 게시합니다.
* **Exhibition Archive Grid**: 마우스 호버 시 카드가 부드럽게 들리며 은은한 네온 조명(`glow-shadow`)이 흘러나오고 음소거로 루프 재생됩니다.
* **Spotlight Theater Modal**: 카드를 클릭하면 관람실 전체가 암전(Blackout)되듯이 어두워지고 9:16 비디오가 중앙에 크게 확장 재생되며, **영상 사운드가 켜지고(Unmute)** 옆에 타이포그래피 형태로 도슨트의 예술 비평이 떠오르는 감각적 모달 극장 뷰어가 탑재되어 있습니다.

### 🖼️ Virtual Art Museum Preview Screenshots
| Virtual Art Museum Main Hall (전시실 전경) | Spotlight Theater Modal (상세 감상 극장) |
| :---: | :---: |
| ![Museum Main Hall](museum_preview_main.png) | ![Theater Modal](museum_preview_modal.png) |

---
### 💾 Cloudflare R2 권장 라이프사이클 규칙
Buffer 예약 발행(최대 6일 후 발행)의 안정적인 영상 수집과 R2 버킷의 용량 절감을 위해, R2 버킷 설정에서 **"객체 수명 주기(Lifecycle)"를 설정하여 7일이 지난 비디오 파일들을 자동으로 만료 삭제**하는 설정을 추가할 것을 강력히 권장합니다.

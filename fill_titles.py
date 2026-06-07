#!/usr/bin/env python3
import json
import os

# 각 이미지 프레임 파일명에 해당하는 예술적 제목 및 미술관 도슨트 풍 영문 해설
ARTWORKS_MAPPING = {
    "frame_001.jpg": {
        "title": "Surreal Solitude",
        "description": "A quiet contemplation of the empty spaces where time stands still, exploring the delicate boundary between isolation and infinite freedom."
    },
    "frame_002.jpg": {
        "title": "The Sleepwalker's Broadcast",
        "description": "Capturing the hazy static of midnight dreams broadcasted to an audience of none, where reality and subconsciousness blur into a single frequency."
    },
    "frame_003.jpg": {
        "title": "The Tea Party in Nowhere",
        "description": "An absurd gathering suspended in gravity-free space, inviting viewers to share a cup of paradox with the whispers of the void."
    },
    "frame_004.jpg": {
        "title": "Chronicles of the Sky Whale",
        "description": "A majestic journey of a celestial leviathan swimming through oceans of clouds, reminding us of the ancient dreams forgotten by the earth."
    },
    "frame_005.jpg": {
        "title": "Next Stop: Who Knows",
        "description": "The endless transition of a passenger waiting at a station that exists only in imagination, where the journey itself becomes the final destination."
    },
    "frame_006.jpg": {
        "title": "A Summer Afternoon of Absurdity",
        "description": "A melting vision of nostalgic warmth combined with impossible physics, freezing a moment of delightful chaos under the eternal artificial sun."
    }
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MANIFEST_PATH = os.path.join(BASE_DIR, "art_manifest.json")

def main():
    if not os.path.exists(MANIFEST_PATH):
        print(f"[에러] 매니페스트 파일이 없습니다: {MANIFEST_PATH}")
        return

    with open(MANIFEST_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    updated_count = 0
    for item in data:
        frame_path = item.get("frame_path", "")
        if frame_path:
            frame_file = os.path.basename(frame_path)
            if frame_file in ARTWORKS_MAPPING:
                mapping = ARTWORKS_MAPPING[frame_file]
                item["title"] = mapping["title"]
                item["description"] = mapping["description"]
                print(f"[매핑 성공] {item['art_num']} ({item['original_filename']}) -> \"{mapping['title']}\"")
                updated_count += 1

    with open(MANIFEST_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\n[완료] 총 {updated_count}개의 동영상 제목 및 예술 해설 매핑을 완료했습니다.")

if __name__ == "__main__":
    main()

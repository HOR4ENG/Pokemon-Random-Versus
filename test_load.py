import json
from pathlib import Path

# 1. 현재 파일(test_load.py)이 있는 폴더 기준으로 data 폴더 경로를 잡습니다.
BASE_DIR = Path(__file__).resolve().parent
POKEMON_PATH = BASE_DIR / "data" / "pokemon_md.json"
MOVES_PATH = BASE_DIR / "data" / "moves_md.json"

def load_data():
    # utf-8로 열어야 한글이 깨지지 않습니다.
    with POKEMON_PATH.open("r", encoding="utf-8") as f:
        pokemon_list = json.load(f)

    with MOVES_PATH.open("r", encoding="utf-8") as f:
        raw_moves = json.load(f)

    # 변화기나 위력이 0 이하인 기술은 빼고, 실제 공격 기술만 남깁니다.
    attack_moves = [
        move
        for move in raw_moves
        if move.get("category") in ("물리", "특수") and move.get("power", 0) > 0
    ]

    return pokemon_list, attack_moves

if __name__ == "__main__":
    pokemon_list, attack_moves = load_data()

    print(f"불러온 포켓몬 수: {len(pokemon_list)}마리")    
    for p in pokemon_list:
        t1, t2 = p["types"]
        print(f"- {p['name']} | 타입: {t1}, {t2} | 종족값: {p['base']}")

    print(f"\n사용 가능한 공격 기술 수: {len(attack_moves)}개")
    for m in attack_moves:
        print(f"- {m['name']} ({m['type']} / {m['category']} / 위력 {m['power']})")
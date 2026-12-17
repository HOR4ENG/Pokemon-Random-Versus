import json  # API 응답 파싱 및 JSON 파일 저장에 사용합니다.
from pathlib import Path  # 파일 경로를 안전하게 다루기 위해 사용합니다.
import time # API 요청 간격을 두기 위해 사용합니다.
from urllib.request import Request, urlopen  # 외부 라이브러리 없이 표준 모듈로 HTTP GET 요청을 보냅니다.

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) pokemon-calc-student/1.0",
    "Accept": "application/json",
}

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MOVE_CACHE_PATH = DATA_DIR / "move_cache.json"

# 싱글 사용률 1~5위: (한글 이름, PokéAPI 영문 이름)
TOP5_POKEMON = [
    ("누리레느", "primarina"),
    ("한카리아스", "garchomp"),
    ("갑주무사", "golisopod"),
    ("히드런", "heatran"),
    ("보만다", "salamence"),
]

# 영문 타입·분류 이름을 계산기에서 쓰는 한글 표기로 바꿉니다.
TYPE_KO = {
    "normal": "노말",
    "fire": "불꽃",
    "water": "물",
    "grass": "풀",
    "electric": "전기",
    "ice": "얼음",
    "fighting": "격투",
    "poison": "독",
    "ground": "땅",
    "flying": "비행",
    "psychic": "에스퍼",
    "bug": "벌레",
    "rock": "바위",
    "ghost": "고스트",
    "dragon": "드래곤",
    "dark": "악",
    "steel": "강철",
    "fairy": "페어리",
}

CATEGORY_KO = {
    "physical": "물리",
    "special": "특수",
    "status": "변화",
}

STAT_ORDER = [
    "hp",
    "attack",
    "defense",
    "special-attack",
    "special-defense",
    "speed",
]


def load_move_cache() -> dict[str, dict]:
    """이미 내려받은 기술 상세 JSON 캐시를 불러옵니다."""
    if MOVE_CACHE_PATH.exists():
        with MOVE_CACHE_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_move_cache(cache: dict[str, dict]) -> None:
    """기술 상세 캐시를 로컬 JSON 파일로 저장합니다."""
    with MOVE_CACHE_PATH.open("w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def fetch_json(url: str) -> dict:
    """지정한 URL에서 JSON 데이터를 내려받아 파이썬 dict로 반환합니다."""
    req = Request(url, headers=HEADERS)  # 일반 요청처럼 보이도록 헤더를 붙입니다.
    with urlopen(req, timeout=15) as resp:
        time.sleep(0.15)
        return json.loads(resp.read().decode("utf-8"))


# def build_pokemon_entry(ko_name: str, api_name: str) -> tuple[dict, list[str]]:
#     """포켓몬 1마리의 종족값·타입과 배울 수 있는 기술 URL 목록을 추출합니다."""
#     data = fetch_json(f"https://pokeapi.co/api/v2/pokemon/{api_name}")

#     # stat 이름 -> base_stat 값 딕셔너리를 만든 뒤 [HP, 공, 방, 특공, 특방, 스핏] 순서로 정렬합니다.
#     stat_map = {item["stat"]["name"]: item["base_stat"] for item in data["stats"]}
#     base_stats = [stat_map[s] for s in STAT_ORDER]

#     # slot 순서대로 타입을 정렬하고, 단일 타입이면 두 번째 값을 None으로 채웁니다.
#     sorted_types = sorted(data["types"], key=lambda x: x["slot"])
#     ko_types = [TYPE_KO.get(t["type"]["name"], t["type"]["name"]) for t in sorted_types[:2]]
#     if len(ko_types) == 1:
#         ko_types.append(None)

#     move_urls = [m["move"]["url"] for m in data["moves"]]
#     pokemon_entry = {
#         "name": ko_name,
#         "types": ko_types,
#         "base": base_stats,
#     }
#     return pokemon_entry, move_urls

def extract_learnset(pokemon_data: dict, slug_to_ko_move: dict[str, str]) -> list[str]:
    """API 포켓몬 응답의 moves에서 우리 moves_md.json에 있는 공격 기술명만 추출합니다."""
    learnset: list[str] = []
    seen: set[str] = set()

    for item in pokemon_data.get("moves", []):
        slug = item["move"]["name"]
        ko_move_name = slug_to_ko_move.get(slug)

        # 등록된 공격 기술명이고 아직 담지 않은 이름일 때만 추가합니다.
        if ko_move_name and ko_move_name not in seen:
            seen.add(ko_move_name)
            learnset.append(ko_move_name)

    return learnset


# def build_move_entry(move_url: str) -> tuple[str, dict] | None:
#     """기술 상세 URL에서 공격 기술(물리/특수, 위력 > 0)만 골라 사전에 맞는 dict로 만듭니다."""
    
#     m_data = fetch_json(move_url)
#     category = CATEGORY_KO.get(m_data["damage_class"]["name"], "변화")
#     power = m_data["power"] or 0

#     # 변화기이거나 위력이 0 이하인 기술은 제외합니다.
#     if category not in ("물리", "특수") or power <= 0:
#         return None

#     # 한국어 기술명이 있으면 우선 사용하고, 없으면 API 슬러그 이름을 씁니다.
#     slug = m_data["name"]
#     ko_name = next(
#         (n["name"] for n in m_data.get("names", []) if n["language"]["name"] == "ko"),
#         # m_data["name"],
#         slug,
#     )
#     move_type = TYPE_KO.get(m_data["type"]["name"], m_data["type"]["name"])

#     move_dict = {
#         "name": ko_name,
#         "type": move_type,
#         "category": category,
#         "power": int(power),
#     }

#     return slug, move_dict

def build_move_entry(move_url: str, move_cache: dict[str, dict]) -> tuple[str, dict] | None:
    """캐시 또는 API에서 기술 상세를 읽어 공격 기술만 (슬러그, 기술 dict)로 반환합니다."""
    if move_url in move_cache:
        m_data = move_cache[move_url]
    else:
        m_data = fetch_json(move_url)
        move_cache[move_url] = m_data

    category = CATEGORY_KO.get(m_data["damage_class"]["name"], "변화")
    power = m_data["power"] or 0

    if category not in ("물리", "특수") or power <= 0:
        return None

    slug = m_data["name"]
    ko_name = next(
        (n["name"] for n in m_data.get("names", []) if n["language"]["name"] == "ko"),
        slug,
    )
    move_type = TYPE_KO.get(m_data["type"]["name"], m_data["type"]["name"])

    return slug, {
        "name": ko_name,
        "type": move_type,
        "category": category,
        "power": int(power),
    }

def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # pokemon_list = []
    # candidate_move_urls = []

    # for ko_name, api_name in TOP5_POKEMON:
    #     entry, urls = build_pokemon_entry(ko_name, api_name)
    #     pokemon_list.append(entry)
    #     # 상위 5마리 기술 풀을 빠르게 검증하기 위해 포켓몬당 기술 URL 일부만 수집합니다.
    #     candidate_move_urls.extend(urls[:15])
    #     print(f"포켓몬 수집 완료: {ko_name} ({entry['types']})")

    # # 중복 기술 URL 제거
    # unique_move_urls = list(dict.fromkeys(candidate_move_urls))
    # attack_moves = []
    # seen_move_names = set()

    # for url in unique_move_urls:
    #     move_entry = build_move_entry(url)
    #     if move_entry and move_entry["name"] not in seen_move_names:
    #         seen_move_names.add(move_entry["name"])
    #         attack_moves.append(move_entry)

    fetched_pokemon: list[tuple[str, dict]] = []  # (한글이름, API 포켓몬 원본 dict)
    candidate_move_urls: list[str] = []

    # 1단계: 포켓몬 기본 정보와 기술 상세 URL 후보를 먼저 모읍니다.
    for ko_name, api_name in TOP5_POKEMON:
        data = fetch_json(f"https://pokeapi.co/api/v2/pokemon/{api_name}")
        fetched_pokemon.append((ko_name, data))
        # 기존: 테스트용으로 앞 15개만 자름
        # candidate_move_urls.extend(m["move"]["url"] for m in data.get("moves", [])[:15])

        # 수정: 해당 포켓몬의 moves 목록 전체를 대상으로 수집
        candidate_move_urls.extend(m["move"]["url"] for m in data.get("moves", []))
        print(f"포켓몬 기본 데이터 수집: {ko_name}")

    # 2단계: 기술 상세를 먼저 조회해 공격 기술 목록과 슬러그->한글명 매핑을 만듭니다.
    unique_move_urls = list(dict.fromkeys(candidate_move_urls))
    move_cache = load_move_cache()
    attack_moves: list[dict] = []
    slug_to_ko_move: dict[str, str] = {}
    seen_move_names: set[str] = set()
    total = len(unique_move_urls)
    
    for idx, url in enumerate(unique_move_urls, start=1):
        # if idx % 20 == 0 or idx == total:
            # print(f"기술 데이터 처리 중: {idx}/{total}")
        
        # \r로 줄 맨 앞으로 돌아가 기존 줄을 덮어쓰고, flush=True로 즉시 화면에 출력합니다.
        print(f"\r기술 데이터 처리 중: {idx}/{total}", end="", flush=True)
        built = build_move_entry(url, move_cache)
        if not built:
            continue
        slug, move_entry = built
        slug_to_ko_move[slug] = move_entry["name"]
        if move_entry["name"] not in seen_move_names:
            seen_move_names.add(move_entry["name"])
            attack_moves.append(move_entry)

    # 3단계: 각 포켓몬의 종족값·타입과 함께 자동 추출한 learnset을 담아 완성합니다.
    pokemon_list: list[dict] = []
    for ko_name, data in fetched_pokemon:
        stat_map = {item["stat"]["name"]: item["base_stat"] for item in data["stats"]}
        base_stats = [stat_map[s] for s in STAT_ORDER]

        sorted_types = sorted(data["types"], key=lambda x: x["slot"])
        ko_types = [TYPE_KO.get(t["type"]["name"], t["type"]["name"]) for t in sorted_types[:2]]
        if len(ko_types) == 1:
            ko_types.append(None)

        learnset = extract_learnset(data, slug_to_ko_move)
        pokemon_list.append({
            "name": ko_name,
            "types": ko_types,
            "base": base_stats,
            "learnset": learnset,
        })

    # 4단계: 최종 JSON 파일과 기술 캐시를 저장합니다.
    with (DATA_DIR / "pokemon_md.json").open("w", encoding="utf-8") as f:
        json.dump(pokemon_list, f, ensure_ascii=False, indent=2)

    with (DATA_DIR / "moves_md.json").open("w", encoding="utf-8") as f:
        json.dump(attack_moves, f, ensure_ascii=False, indent=2)

    save_move_cache(move_cache)
    print(f"\n저장 완료: 포켓몬 {len(pokemon_list)}마리, 공격 기술 {len(attack_moves)}개")

if __name__ == "__main__":
    main()
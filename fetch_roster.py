import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Apple Mac OS X) pokemon-calc-student/1.0",
    "Accept": "application/json",
}

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ROSTER_PATH = DATA_DIR / "reg_md_roster.json"
OVERRIDES_PATH = DATA_DIR / "md_overrides.json"
MOVE_CACHE_PATH = DATA_DIR / "move_cache.json"

# 기본 로스터 파일이 없을 때 사용할 초기 예시 목록입니다.
DEFAULT_ROSTER = [
    {"ko": "누리레느", "api": "primarina"},
    {"ko": "한카리아스", "api": "garchomp"},
    {"ko": "히드런", "api": "heatran"},
    {"ko": "라티아스", "api": "latias"},
    {"ko": "라티오스", "api": "latios"},
    {"ko": "레지에레키", "api": "regieleki"},
    {"ko": "레지드래고", "api": "regidrago"},
    {"ko": "폴리곤Z", "api": "porygon-z"},
    {"ko": "어써러셔", "api": "dondozo"},
]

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


def load_json_or_default(path: Path, default):
    """JSON 파일이 있으면 읽고, 없으면 기본값을 반환합니다."""
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path: Path, payload) -> None:
    """한글이 깨지지 않도록 JSON 파일을 저장합니다."""
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def fetch_json(url: str) -> dict | None:
    """헤더를 담아 JSON을 가져오고, 실패 시 None을 반환합니다."""
    req = Request(url, headers=HEADERS)
    try:
        with urlopen(req, timeout=15) as resp:
            time.sleep(0.15)  # 연속 요청으로 인한 차단을 줄이기 위해 잠시 대기합니다.
            return json.loads(resp.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError) as exc:
        print(f"[경고] 요청 실패 ({url}): {exc}")
        return None


def extract_learnset(pokemon_data: dict, slug_to_ko_move: dict[str, str]) -> list[str]:
    """등록된 공격 기술명과 일치하는 습득 가능 기술 목록을 중복 없이 만듭니다."""
    learnset: list[str] = []
    seen: set[str] = set()
    for item in pokemon_data.get("moves", []):
        slug = item["move"]["name"]
        ko_name = slug_to_ko_move.get(slug)
        if ko_name and ko_name not in seen:
            seen.add(ko_name)
            learnset.append(ko_name)
    return learnset


def build_move_entry(move_url: str, move_cache: dict[str, dict]) -> tuple[str, dict] | None:
    """캐시 또는 API에서 기술 상세를 읽어 공격 기술만 (슬러그, 기술 dict)로 반환합니다."""
    if move_url in move_cache:
        m_data = move_cache[move_url]
    else:
        m_data = fetch_json(move_url)
        if not m_data:
            return None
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


def apply_pokemon_overrides(entry: dict, overrides: dict) -> dict:
    """메가진화·폼 차이나 수동 보정 값을 포켓몬 항목에 덮어씁니다."""
    poke_overrides = overrides.get("pokemon", {})
    patch = poke_overrides.get(entry["name"])
    if not patch:
        return entry

    merged = dict(entry)
    for key, val in patch.items():
        if key == "add_moves" and isinstance(val, list):
            # 기존 learnset을 유지하면서 지정한 기술만 추가로 붙입니다.
            existing = set(merged.get("learnset", []))
            merged["learnset"] = list(merged.get("learnset", [])) + [m for m in val if m not in existing]
        elif key == "remove_moves" and isinstance(val, list):
            # 레귤레이션에서 사용 불가 처리된 기술을 제거합니다.
            blocked = set(val)
            merged["learnset"] = [m for m in merged.get("learnset", []) if m not in blocked]
        else:
            merged[key] = val
    return merged


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    roster = load_json_or_default(ROSTER_PATH, DEFAULT_ROSTER)
    overrides = load_json_or_default(OVERRIDES_PATH, {"pokemon": {}, "moves": {}})
    move_cache = load_json_or_default(MOVE_CACHE_PATH, {})

    fetched_pokemon: list[tuple[str, dict]] = []
    candidate_move_urls: list[str] = []

    # 1. 로스터에 등록된 포켓몬별 기본 데이터와 기술 URL 후보를 수집합니다.
    for item in roster:
        ko_name = item["ko"]
        api_name = item["api"]
        data = fetch_json(f"https://pokeapi.co/api/v2/pokemon/{api_name}")
        if not data:
            continue
        fetched_pokemon.append((ko_name, data))
        candidate_move_urls.extend(m["move"]["url"] for m in data.get("moves", []))
        print(f"포켓몬 수집 완료: {ko_name} ({api_name})")

    # 2. 중복 URL을 제거하고 캐시를 활용해 공격 기술 목록과 슬러그 매핑을 만듭니다.
    unique_move_urls = list(dict.fromkeys(candidate_move_urls))
    attack_moves: list[dict] = []
    slug_to_ko_move: dict[str, str] = {}
    seen_move_names: set[str] = set()
    total = len(unique_move_urls)

    for idx, url in enumerate(unique_move_urls, start=1):
        # if idx % 25 == 0 or idx == total:
        #     print(f"기술 데이터 처리 중: {idx}/{total}")

        # \r로 줄 맨 앞으로 돌아가 기존 줄을 덮어쓰고, flush=True로 즉시 화면에 출력합니다.
        print(f"\r기술 데이터 처리 중: {idx}/{total}", end="", flush=True)
        built = build_move_entry(url, move_cache)
        if not built:
            continue
        slug, move_entry = built

        # 기술 위력·타입 등 패치 값이 있다면 적용합니다.
        move_patch = overrides.get("moves", {}).get(move_entry["name"])
        if move_patch:
            move_entry.update(move_patch)

        slug_to_ko_move[slug] = move_entry["name"]
        if move_entry["name"] not in seen_move_names:
            seen_move_names.add(move_entry["name"])
            attack_moves.append(move_entry)

    
    # 루프가 끝난 뒤 다음 출력이 같은 줄에 이어지지 않도록 줄바꿈을 한 번 넣습니다.
    print()

    
    # 3. 각 포켓몬의 종족값·타입·learnset을 조립하고 보정 규칙을 반영합니다.
    pokemon_list: list[dict] = []
    for ko_name, data in fetched_pokemon:
        stat_map = {item["stat"]["name"]: item["base_stat"] for item in data["stats"]}
        base_stats = [stat_map[s] for s in STAT_ORDER]

        sorted_types = sorted(data["types"], key=lambda x: x["slot"])
        ko_types = [TYPE_KO.get(t["type"]["name"], t["type"]["name"]) for t in sorted_types[:2]]
        if len(ko_types) == 1:
            ko_types.append(None)

        entry = {
            "name": ko_name,
            "types": ko_types,
            "base": base_stats,
            "learnset": extract_learnset(data, slug_to_ko_move),
        }
        entry = apply_pokemon_overrides(entry, overrides)
        pokemon_list.append(entry)

    # 4. 최종 데이터 파일과 기술 캐시를 저장합니다.
    save_json(DATA_DIR / "pokemon_md.json", pokemon_list)
    save_json(DATA_DIR / "moves_md.json", attack_moves)
    save_json(MOVE_CACHE_PATH, move_cache)
    print(f"\n저장 완료: 포켓몬 {len(pokemon_list)}마리, 공격 기술 {len(attack_moves)}개")


if __name__ == "__main__":
    main()
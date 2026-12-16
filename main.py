import json  # JSON 데이터 파일을 불러오기 위해 사용합니다.
from pathlib import Path  # 운영체제에 안전한 파일 경로 처리를 위해 사용합니다.

# 앞에서 만든 5~6단계 모듈에서 필요한 함수들을 가져옵니다.
from battle_random import draw_round
from calc_engine import (
    calc_damage_details,
    calc_defensive_power,
    calc_hp_stat,
    calc_offensive_power,
    calc_other_stat,
    get_type_multiplier,
)

# main.py 위치 기준으로 data 폴더 경로를 잡습니다.
BASE_DIR = Path(__file__).resolve().parent
POKEMON_PATH = BASE_DIR / "data" / "pokemon_md.json"
MOVES_PATH = BASE_DIR / "data" / "moves_md.json"


def load_game_data() -> tuple[list[dict], list[dict]]:
    """포켓몬 목록과 변화기를 제외한 공격 기술 목록을 불러옵니다."""
    with POKEMON_PATH.open("r", encoding="utf-8") as f:
        pokemon_list = json.load(f)

    with MOVES_PATH.open("r", encoding="utf-8") as f:
        raw_moves = json.load(f)

    # '물리' 또는 '특수' 분류이면서 위력이 0보다 큰 기술만 남깁니다.
    attack_moves = [
        move
        for move in raw_moves
        if move.get("category") in ("물리", "특수") and move.get("power", 0) > 0
    ]
    return pokemon_list, attack_moves


def format_types(types: list[str | None]) -> str:
    """['불꽃', '비행'] -> '불꽃/비행', ['노말', None] -> '노말' 형태로 보기 좋게 바꿉니다."""
    valid_types = [t for t in types if t]
    return "/".join(valid_types) if valid_types else "없음"


def print_round_screen(attacker: dict, defender: dict, moves: list[dict], stats_info: dict) -> None:
    """현재 라운드의 공격/방어 포켓몬 정보와 1~4번 기술 목록을 화면에 출력합니다."""
    print("\n" + "=" * 52)
    print(
        f"[공격] {attacker['name']} ({format_types(attacker['types'])}) "
        f"| 공: {stats_info['atk_stat']} / 특공: {stats_info['spa_stat']}"
    )
    print(
        f"[방어] {defender['name']} ({format_types(defender['types'])}) "
        f"| HP: {stats_info['def_hp']} / 방: {stats_info['def_stat']} / 특방: {stats_info['spd_stat']}"
    )
    print("-" * 52)
    print("공격 기술을 선택하세요:")
    for idx, move in enumerate(moves, start=1):
        print(
            f"  {idx}. {move['name']} "
            f"[{move['type']} / {move['category']} / 위력 {move['power']}]"
        )
    print("-" * 52)
    print("입력 안내: [1~4] 기술 사용 | [r] 새 라운드 뽑기 | [q] 종료")


def evaluate_and_print_move(attacker: dict, defender: dict, move: dict, stats_info: dict) -> None:
    """선택한 1~4번 기술의 상성, 대미지 범위, 기절 확률, 결정력/내구력을 계산해 출력합니다."""
    atk_types = [t for t in attacker["types"] if t]
    def_type1 = defender["types"][0]
    def_type2 = defender["types"][1] if len(defender["types"]) > 1 else None

    # 타입 상성 배율을 계산합니다.
    multiplier = get_type_multiplier(move["type"], def_type1, def_type2)

    # 0.0배 무효인 경우 대미지 계산을 진행하지 않고 바로 무효 결과를 출력합니다.
    if multiplier == 0.0:
        print("\n▶ 결과: 효과가 없다!")
        print("▶ 이번 대미지: 0")
        return

    # 기술 분류('물리' 또는 '특수')에 따라 쓸 공격 실수치와 방어 실수치, 실질 내구력을 고릅니다.
    if move["category"] == "물리":
        atk_stat = stats_info["atk_stat"]
        def_stat = stats_info["def_stat"]
        def_power = stats_info["phys_def_power"]
    else:
        atk_stat = stats_info["spa_stat"]
        def_stat = stats_info["spd_stat"]
        def_power = stats_info["spec_def_power"]

    # 공격 포켓몬의 타입 중 하나와 기술 타입이 같으면 자속 보정(STAB) 1.5배를 적용합니다.
    stab = 1.5 if move["type"] in atk_types else 1.0

    # 결정력: 공격/특공 실수치 × 기술 위력 × 자속 보정
    off_power = calc_offensive_power(atk_stat, move["power"], stab)

    # 16단계 난수 및 이번 턴 실제 대미지를 계산합니다.
    result = calc_damage_details(
        atk_stat=atk_stat,
        def_stat=def_stat,
        defender_hp=stats_info["def_hp"],
        power=move["power"],
        stab=stab,
        effectiveness=multiplier,
    )

    print("\n▶ 공격 결과")
    print(f"  - 기술: {move['name']} ({move['type']}, {move['category']}, 위력 {move['power']}, 자속 {stab}배)")
    print(f"  - 타입 상성 배율: {multiplier:g}배")
    print(
        f"  - 16단계 대미지 범위: {result['min_damage']} ~ {result['max_damage']} "
        f"({result['min_pct']:.1f}% ~ {result['max_pct']:.1f}%) | {result['ko_summary']}"
    )
    print(f"  - 이번 난수({result['chosen_roll']}) 대미지: {result['roll_damage']}")
    print(f"  - 결정력: {off_power:.1f} | 방어 측 실질 내구력: {def_power:.1f}")


def build_round_stats(attacker: dict, defender: dict) -> dict:
    """레벨 50, 개체값 31, 노력치 0, 성격 1.0 기준으로 양쪽 실수치와 내구력을 계산합니다."""
    # base 순서: [HP, 공격, 방어, 특공, 특방, 스피드]
    _, atk_base, _, spa_base, _, _ = attacker["base"]
    def_hp_base, _, def_base, _, spd_base, _ = defender["base"]

    def_hp = calc_hp_stat(def_hp_base)
    def_stat = calc_other_stat(def_base)
    spd_stat = calc_other_stat(spd_base)

    return {
        "atk_stat": calc_other_stat(atk_base),
        "spa_stat": calc_other_stat(spa_base),
        "def_hp": def_hp,
        "def_stat": def_stat,
        "spd_stat": spd_stat,
        "phys_def_power": calc_defensive_power(def_hp, def_stat),
        "spec_def_power": calc_defensive_power(def_hp, spd_stat),
    }


def run_loop() -> None:
    """메인 실행 루프: 라운드 추첨 -> 기술 선택/리롤 -> 종료 처리."""
    pokemon_list, attack_moves = load_game_data()
    print("포켓몬 랜덤 배틀 & 대미지 계산기를 시작합니다!")

    while True:
        # 새 라운드마다 포켓몬 2마리와 공격 기술 4개를 중복 없이 뽑습니다.
        attacker, defender, moves = draw_round(pokemon_list, attack_moves, allow_same_species=False)
        stats_info = build_round_stats(attacker, defender)

        while True:
            print_round_screen(attacker, defender, moves, stats_info)
            choice = input("선택 입력: ").strip().lower()

            if choice == "q":
                print("계산기를 종료합니다. 수고하셨습니다!")
                return
            if choice == "r":
                print("새로운 포켓몬과 기술 4개를 다시 뽑습니다.")
                break
            if choice in ("1", "2", "3", "4"):
                selected_move = moves[int(choice) - 1]
                evaluate_and_print_move(attacker, defender, selected_move, stats_info)
            else:
                print("잘못된 입력입니다. 1~4, r, q 중에서 입력해 주세요.")


if __name__ == "__main__":
    run_loop()

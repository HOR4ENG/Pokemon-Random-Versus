import random  # 85~100 난수를 뽑기 위해 표준 random 모듈을 불러옵니다.


def calc_damage_details(
    atk_stat: int,        # 공격 측 공격 또는 특공 실수치
    def_stat: int,        # 방어 측 방어 또는 특방 실수치
    defender_hp: int,     # 방어 측 최대 HP 실수치
    power: int,           # 공격 기술 위력
    stab: float = 1.0,    # 자속 보정 (기술 타입과 공격 포켓몬 타입이 같으면 1.5, 아니면 1.0)
    effectiveness: float = 1.0,  # 방어 포켓몬에 대한 최종 타입 상성 배율
) -> dict:
    # 타입 상성이 0.0이면 아예 맞지 않는 공격이므로 대미지 0과 무효 안내를 바로 반환합니다.
    if effectiveness == 0.0:
        return {
            "immune": True,
            "comment": "효과가 없는 듯하다... (무효)",
            "effectiveness": 0.0,
            "roll_damage": 0,
            "chosen_roll": None,
            "min_damage": 0,
            "max_damage": 0,
            "min_pct": 0.0,
            "max_pct": 0.0,
            "rolls": [0] * 16,
            "ko_summary": "무효",
        }

    # 레벨 50 기준 기본 대미지 뼈대를 계산합니다. (방어력이 0이 되는 상황 방지용 max(1, def_stat))
    base_dmg = (((2 * 50 // 5 + 2) * power * atk_stat // max(1, def_stat)) // 50 + 2)

    # 기본 대미지에 자속 보정과 타입 상성 배율을 곱해 기준값을 만듭니다.
    scaled_base = base_dmg * stab * effectiveness

    # 85부터 100까지 16단계 난수 각각에 대해 나올 수 있는 대미지 목록을 만듭니다.
    rolls: list[int] = []
    for roll in range(85, 101):
        dmg = int(scaled_base * (roll / 100.0))  # 난수 비율을 곱한 뒤 소수점을 버립니다.
        rolls.append(max(1, dmg))                # 유효 공격인데 0이 되면 최소 1 대미지로 보정합니다.

    # 이번 턴에 실제로 당첨될 85~100 사이 난수 하나를 뽑아 실제 대미지를 구합니다.
    chosen_roll = random.randrange(85, 101)
    roll_damage = max(1, int(scaled_base * (chosen_roll / 100.0)))

    # 16단계 중 가장 약한 대미지(85 난수)와 가장 강한 대미지(100 난수)를 꺼냅니다.
    min_dmg = rolls[0]
    max_dmg = rolls[-1]

    # 16번의 난수 중 한 번에 쓰러뜨리는 횟수(1타)와 두 번에 쓰러뜨리는 횟수(2타)를 셉니다.
    ohko_count = sum(1 for d in rolls if d >= defender_hp)
    two_hko_count = sum(1 for d in rolls if d * 2 >= defender_hp)

    # 기절 횟수에 따라 확정/난수 1타·2타 여부를 요약 문자열로 만듭니다.
    if ohko_count == 16:
        ko_summary = "확정 1타"
    elif ohko_count > 0:
        ko_summary = f"난수 1타 ({ohko_count / 16 * 100:.1f}%)"
    elif two_hko_count == 16:
        ko_summary = "확정 2타"
    elif two_hko_count > 0:
        ko_summary = f"난수 2타 ({two_hko_count / 16 * 100:.1f}%)"
    else:
        ko_summary = "3타 이상"

    # 출력이나 다음 단계에서 쓰기 쉽도록 계산 결과를 딕셔너리로 묶어 반환합니다.
    return {
        "immune": False,
        "comment": "",
        "effectiveness": effectiveness,
        "roll_damage": roll_damage,
        "chosen_roll": chosen_roll,
        "min_damage": min_dmg,
        "max_damage": max_dmg,
        "min_pct": (min_dmg / max(1, defender_hp)) * 100,  # 최소 대미지가 상대 HP에서 차지하는 비율(%)
        "max_pct": (max_dmg / max(1, defender_hp)) * 100,  # 최대 대미지가 상대 HP에서 차지하는 비율(%)
        "rolls": rolls,
        "ko_summary": ko_summary,
    }


ALL_TYPES = [
    "노말", "불꽃", "물", "풀", "전기", "얼음",
    "격투", "독", "땅", "비행", "에스퍼", "벌레",
    "바위", "고스트", "드래곤", "악", "강철", "페어리",
]

# 공격 타입 -> { 방어 타입: 배율 } (표기되지 않은 조합은 기본 1.0배)
TYPE_CHART: dict[str, dict[str, float]] = {
    "노말": {"바위": 0.5, "강철": 0.5, "고스트": 0.0},
    "불꽃": {"불꽃": 0.5, "물": 0.5, "풀": 2.0, "얼음": 2.0, "벌레": 2.0, "바위": 0.5, "드래곤": 0.5, "강철": 2.0},
    "물": {"불꽃": 2.0, "물": 0.5, "풀": 0.5, "땅": 2.0, "바위": 2.0, "드래곤": 0.5},
    "풀": {"불꽃": 0.5, "물": 2.0, "풀": 0.5, "독": 0.5, "땅": 2.0, "비행": 0.5, "벌레": 0.5, "바위": 2.0, "드래곤": 0.5, "강철": 0.5},
    "전기": {"물": 2.0, "풀": 0.5, "전기": 0.5, "땅": 0.0, "비행": 2.0, "드래곤": 0.5},
    "얼음": {"불꽃": 0.5, "물": 0.5, "풀": 2.0, "땅": 2.0, "비행": 2.0, "드래곤": 2.0, "강철": 0.5},
    "격투": {"노말": 2.0, "얼음": 2.0, "독": 0.5, "비행": 0.5, "에스퍼": 0.5, "벌레": 0.5, "바위": 2.0, "고스트": 0.0, "악": 2.0, "강철": 2.0, "페어리": 0.5},
    "독": {"풀": 2.0, "독": 0.5, "땅": 0.5, "바위": 0.5, "고스트": 0.5, "강철": 0.0, "페어리": 2.0},
    "땅": {"불꽃": 2.0, "풀": 0.5, "전기": 2.0, "독": 2.0, "비행": 0.0, "벌레": 0.5, "바위": 2.0, "강철": 2.0},
    "비행": {"풀": 2.0, "전기": 0.5, "격투": 2.0, "벌레": 2.0, "바위": 0.5, "강철": 0.5},
    "에스퍼": {"격투": 2.0, "독": 2.0, "에스퍼": 0.5, "악": 0.0, "강철": 0.5},
    "벌레": {"불꽃": 0.5, "풀": 2.0, "격투": 0.5, "독": 0.5, "비행": 0.5, "에스퍼": 2.0, "고스트": 0.5, "악": 2.0, "강철": 0.5, "페어리": 0.5},
    "바위": {"불꽃": 2.0, "얼음": 2.0, "격투": 0.5, "땅": 0.5, "비행": 2.0, "벌레": 2.0, "강철": 0.5},
    "고스트": {"노말": 0.0, "에스퍼": 2.0, "고스트": 2.0, "악": 0.5},
    "드래곤": {"드래곤": 2.0, "강철": 0.5, "페어리": 0.0},
    "악": {"격투": 0.5, "에스퍼": 2.0, "고스트": 2.0, "악": 0.5, "페어리": 0.5},
    "강철": {"불꽃": 0.5, "물": 0.5, "전기": 0.5, "얼음": 2.0, "바위": 2.0, "강철": 0.5, "페어리": 2.0},
    "페어리": {"불꽃": 0.5, "독": 0.5, "격투": 2.0, "드래곤": 2.0, "악": 2.0, "강철": 0.5},
}


def get_type_multiplier(move_type: str, def_type1: str, def_type2: str | None = None) -> float:
    """공격 기술 타입과 방어 포켓몬 타입(1~2개)으로 상성 배율을 계산합니다."""
    atk_map = TYPE_CHART.get(move_type, {})
    m1 = atk_map.get(def_type1, 1.0)
    m2 = atk_map.get(def_type2, 1.0) if def_type2 else 1.0
    return m1 * m2


def evaluate_type_matchup(move_type: str, def_type1: str, def_type2: str | None = None) -> tuple[float, int | None, str]:
    """
    상성 배율, 대미지(무효일 때만 0, 유효할 때는 다음 단계 계산용 None), 안내 코멘트를 반환합니다.
    """
    multiplier = get_type_multiplier(move_type, def_type1, def_type2)
    if multiplier == 0.0:
        return 0.0, 0, "효과가 없는 듯하다... (무효)"
    if multiplier >= 2.0:
        comment = f"효과가 굉장했다! ({multiplier:g}배)"
    elif multiplier < 1.0:
        comment = f"효과가 별로인 듯하다... ({multiplier:g}배)"
    else:
        comment = "보통 위력이다. (1배)"
    return multiplier, None, comment

def calc_hp_stat(base: int, ev: int = 0, iv: int = 31, level: int = 50) -> int:
    """레벨 50 기준 HP 실수치를 계산합니다."""
    return ((2 * base + iv + (ev // 4)) * level) // 100 + level + 10


def calc_other_stat(base: int, ev: int = 0, iv: int = 31, level: int = 50, nature: float = 1.0) -> int:
    """HP를 제외한 공·방·특공·특방·스피드 실수치를 계산합니다."""
    raw = ((2 * base + iv + (ev // 4)) * level) // 100 + 5
    return int(raw * nature)


def calc_offensive_power(attack_stat: int, power: int, stab: float = 1.0) -> float:
    """결정력: 공격(또는 특공) 실수치 × 기술 위력 × 자속 보정"""
    return attack_stat * power * stab

def calc_defensive_power(hp_stat: int, def_stat: int) -> float:
    """실질 내구력: (HP 실수치 × 방어 또는 특방 실수치) / 0.411"""
    return (hp_stat * def_stat) / 0.411

if __name__ == "__main__":
    cases = [
        ("땅", "불꽃", "비행"),   # 2.0 * 0.0 = 0.0 (무효)
        ("얼음", "풀", "독"),     # 2.0 * 1.0 = 2.0 (효과 굉장함)
        ("불꽃", "불꽃", "비행"), # 0.5 * 1.0 = 0.5 (효과 별로)
        ("전기", "노말", None),   # 1.0 * 1.0 = 1.0 (보통)
    ]
    for m_type, t1, t2 in cases:
        mult, dmg, msg = evaluate_type_matchup(m_type, t1, t2)
        print(f"공격:{m_type} vs 방어:({t1}, {t2}) -> 배율:{mult}, 대미지:{dmg}, {msg}")

    hp = calc_hp_stat(base=78)          # 리자몽 HP 종족값 78, EV 0
    atk = calc_other_stat(base=109, nature=1.1)  # 특공 종족값 109, 성격 상승(1.1)
    off_power = calc_offensive_power(attack_stat=atk, power=90, stab=1.5)
    def_power = calc_defensive_power(hp_stat=calc_hp_stat(160), def_stat=calc_other_stat(110))

    print(f"리자몽 HP 실수치: {hp}, 특공 실수치: {atk}")
    print(f"결정력: {off_power:.1f} | 잠만보 특수 실질 내구력: {def_power:.1f}")

    dmg_info = calc_damage_details( # 예시: 리자몽이 잠만보에게 불꽃 기술을 쓸 때의 대미지 계산
        atk_stat=141,
        def_stat=130,
        defender_hp=191,
        power=90,
        stab=1.5,
        effectiveness=2.0,
    )
    print("16단계 난수 목록:", dmg_info["rolls"])
    print(
        f"범위: {dmg_info['min_damage']}~{dmg_info['max_damage']} "
        f"({dmg_info['min_pct']:.1f}%~{dmg_info['max_pct']:.1f}%) | "
        f"이번 난수({dmg_info['chosen_roll']}): {dmg_info['roll_damage']} | {dmg_info['ko_summary']}"
    )
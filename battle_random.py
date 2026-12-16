import random  # 중복 없이 무작위 뽑기(random.sample)를 쓰기 위해 불러옵니다.

#################
## 기술 폭 고려 안한 초기 로직

# def draw_round(
#     pokemon_list: list[dict],   # 불러온 포켓몬 목록
#     attack_moves: list[dict],   # 변화기를 제외한 공격 기술 목록
#     allow_same_species: bool = False,  # 같은 포켓몬끼리 붙는 것을 허용할지 여부
# ) -> tuple[dict, dict, list[dict]]:
#     # 포켓몬 목록이 2마리 미만이면 뽑을 수 없으므로 안내 에러를 발생시킵니다.
#     if len(pokemon_list) < 2:
#         raise ValueError("포켓몬 데이터가 최소 2마리 이상 필요합니다.")

#     # 공격 기술 목록이 4개 미만이면 4개를 중복 없이 뽑을 수 없으므로 안내합니다.
#     if len(attack_moves) < 4:
#         raise ValueError("공격 기술 데이터가 최소 4개 이상 필요합니다.")

#     # 같은 종족 허용 여부에 따라 공격 포켓몬과 방어 포켓몬을 뽑습니다.
#     if allow_same_species:
#         attacker = random.choice(pokemon_list)  # 중복 허용 시 각각 독립적으로 뽑기
#         defender = random.choice(pokemon_list)
#     else:
#         attacker, defender = random.sample(pokemon_list, 2)  # 서로 다른 2마리 중복 없이 뽑기

#     # 전체 공격 기술 중에서 중복 없이 4개를 뽑아 이번 라운드 기술로 배정합니다.
#     chosen_moves = random.sample(attack_moves, 4)

#     # (공격 포켓몬, 방어 포켓몬, 기술 4개 리스트) 순서로 반환합니다.
#     return attacker, defender, chosen_moves

#### 기술 폭 고려 버전
def get_available_attack_moves(attacker: dict, attack_moves: list[dict]) -> list[dict]:
    """공격 포켓몬의 learnset에 포함된 공격 기술만 추려냅니다."""
    # set으로 바꾸면 기술 개수가 많아져도 포함 여부(in) 확인이 빠릅니다.
    learnset_names = set(attacker.get("learnset", []))
    return [move for move in attack_moves if move["name"] in learnset_names]


def draw_round(
    pokemon_list: list[dict],
    attack_moves: list[dict],
    allow_same_species: bool = False,
) -> tuple[dict, dict, list[dict]]:
    # 포켓몬이 2마리 미만이면 매칭이 불가능하므로 안내 에러를 발생시킵니다.
    if len(pokemon_list) < 2:
        raise ValueError("포켓몬 데이터가 최소 2마리 이상 필요합니다.")

    # 같은 종족 허용 여부에 따라 공격/방어 포켓몬을 뽑습니다.
    if allow_same_species:
        attacker = random.choice(pokemon_list)
        defender = random.choice(pokemon_list)
    else:
        attacker, defender = random.sample(pokemon_list, 2)

    # 1) 공격 포켓몬이 배울 수 있는 공격 기술만 먼저 걸러냅니다.
    available_moves = get_available_attack_moves(attacker, attack_moves)

    # 2) 배울 수 있는 공격 기술이 4개 이상이면 그중 중복 없이 4개를 뽑습니다.
    if len(available_moves) >= 4:
        chosen_moves = random.sample(available_moves, 4)
    else:
        # 아직 수집된 기술이 4개 미만인 테스트 단계에서 에러로 멈추지 않게 보완합니다.
        chosen_moves = list(available_moves)
        remaining_pool = [m for m in attack_moves if m not in chosen_moves]
        need_count = min(4 - len(chosen_moves), len(remaining_pool))
        if need_count > 0:
            chosen_moves.extend(random.sample(remaining_pool, need_count))

    if len(chosen_moves) < 4:
        raise ValueError("배정할 공격 기술이 4개 미만입니다. moves_md.json 데이터를 늘려주세요.")

    return attacker, defender, chosen_moves



# 테스트용 관용 문법
if __name__ == "__main__":
    # 단독 테스트용 더미 데이터로 1라운드 뽑기를 확인합니다.
    sample_pokemon = [
        {"name": "이상해꽃", "types": ["풀", "독"], "base": [80, 82, 83, 100, 100, 80]},
        {"name": "리자몽", "types": ["불꽃", "비행"], "base": [78, 84, 78, 109, 85, 100]},
        {"name": "잠만보", "types": ["노말", None], "base": [160, 110, 65, 65, 110, 30]},
    ]
    sample_moves = [
        {"name": "지진", "type": "땅", "category": "물리", "power": 100},
        {"name": "냉동빔", "type": "얼음", "category": "특수", "power": 90},
        {"name": "10만볼트", "type": "전기", "category": "특수", "power": 90},
        {"name": "화염방사", "type": "불꽃", "category": "특수", "power": 90},
        {"name": "깨트리기", "type": "격투", "category": "물리", "power": 75},
    ]

    atk_poke, def_poke, moves_4 = draw_round(sample_pokemon, sample_moves)
    print("공격 포켓몬:", atk_poke["name"])
    print("방어 포켓몬:", def_poke["name"])
    print("배정된 기술 4개:", [m["name"] for m in moves_4])
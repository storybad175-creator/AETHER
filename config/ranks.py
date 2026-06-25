"""
Mapping for rank integer codes to human-readable rank names.
Supports both Battle Royale (BR) and Clash Squad (CS) modes.
"""

# Common Rank Mapping
RANK_MAP: dict[int, str] = {
    0: "Unranked",
    # Bronze
    101: "Bronze I", 102: "Bronze II", 103: "Bronze III",
    # Silver
    201: "Silver I", 202: "Silver II", 203: "Silver III",
    # Gold
    301: "Gold I", 302: "Gold II", 303: "Gold III", 304: "Gold IV",
    # Platinum
    401: "Platinum I", 402: "Platinum II", 403: "Platinum III", 404: "Platinum IV",
    # Diamond
    501: "Diamond I", 502: "Diamond II", 503: "Diamond III", 504: "Diamond IV",
    # Heroic
    601: "Heroic",
    # Master
    602: "Master",
    # Grandmaster
    701: "Grandmaster",
}

def get_rank_name(rank_code: int) -> str:
    """Translates integer rank code to string name."""
    if rank_code is None or rank_code == 0:
        return "Unranked"

    if rank_code in RANK_MAP:
        return RANK_MAP[rank_code]

    # Fallback/Default naming logic for variants
    if 101 <= rank_code <= 103: return f"Bronze {rank_code - 100}"
    if 201 <= rank_code <= 203: return f"Silver {rank_code - 200}"
    if 301 <= rank_code <= 304: return f"Gold {rank_code - 300}"
    if 401 <= rank_code <= 404: return f"Platinum {rank_code - 400}"
    if 501 <= rank_code <= 504: return f"Diamond {rank_code - 500}"
    if rank_code == 601: return "Heroic"
    if rank_code == 602: return "Master"
    if rank_code >= 701: return "Grandmaster"

    return f"Rank {rank_code}"

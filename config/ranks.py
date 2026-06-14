from __future__ import annotations
"""
Mapping for rank integer codes to human-readable rank names.
Supports both Battle Royale (BR) and Clash Squad (CS) modes.
"""

# Common Rank Mapping based on community documentation
RANK_MAP: dict[int, str] = {
    0: "Unranked",
    # Bronze
    1: "Bronze I", 2: "Bronze II", 3: "Bronze III",
    # Silver
    4: "Silver I", 5: "Silver II", 6: "Silver III",
    # Gold
    7: "Gold I", 8: "Gold II", 9: "Gold III", 10: "Gold IV",
    # Platinum
    11: "Platinum I", 12: "Platinum II", 13: "Platinum III", 14: "Platinum IV",
    # Diamond
    15: "Diamond I", 16: "Diamond II", 17: "Diamond III", 18: "Diamond IV",
    # Heroic
    19: "Heroic",
    # Master
    20: "Master",
    # Grandmaster
    21: "Grandmaster",

    # Alternative mapping (often used in some regions/versions)
    101: "Bronze I", 102: "Bronze II", 103: "Bronze III",
    201: "Silver I", 202: "Silver II", 203: "Silver III",
    301: "Gold I", 302: "Gold II", 303: "Gold III", 304: "Gold IV",
    401: "Platinum I", 402: "Platinum II", 403: "Platinum III", 404: "Platinum IV",
    501: "Diamond I", 502: "Diamond II", 503: "Diamond III", 504: "Diamond IV",
    601: "Heroic", 602: "Master",
    701: "Grandmaster",
}

def get_rank_name(rank_code: int | None) -> str:
    """Translates integer rank code to string name."""
    if rank_code is None or rank_code == 0:
        return "Unranked"

    if rank_code in RANK_MAP:
        return RANK_MAP[rank_code]

    # Fallback/Default naming
    return f"Rank {rank_code}"

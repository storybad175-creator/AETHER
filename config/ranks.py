"""
Mapping for rank integer codes to human-readable rank names.
Supports both Battle Royale (BR) and Clash Squad (CS) modes.
"""
from typing import Optional

# Standard Mapping as of OB53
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
    # Elite
    601: "Heroic",
    602: "Master",
    # Grandmaster
    701: "Grandmaster",
}

def get_rank_name(rank_code: Optional[int]) -> str:
    """
    Translates integer rank code to string name.
    Returns 'Unranked' for None or 0.
    """
    if rank_code is None or rank_code == 0:
        return "Unranked"

    return RANK_MAP.get(rank_code, f"Rank {rank_code}")

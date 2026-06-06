"""
Mapping for rank integer codes to human-readable rank names.
Supports both Battle Royale (BR) and Clash Squad (CS) modes.
"""

# Common Rank Mapping
# Based on OB53 community-documented rank tiers
RANK_MAP: dict[int, str] = {
    0: "Unranked",
    # Bronze (100s)
    101: "Bronze I", 102: "Bronze II", 103: "Bronze III",
    # Silver (200s)
    201: "Silver I", 202: "Silver II", 203: "Silver III",
    # Gold (301-304)
    301: "Gold I", 302: "Gold II", 303: "Gold III", 304: "Gold IV",
    # Platinum (401-404)
    401: "Platinum I", 402: "Platinum II", 403: "Platinum III", 404: "Platinum IV",
    # Diamond (501-504)
    501: "Diamond I", 502: "Diamond II", 503: "Diamond III", 504: "Diamond IV",
    # Heroic (601)
    601: "Heroic",
    # Master (602+) - Some versions use Master before Grandmaster
    602: "Master",
    # Grandmaster (701+)
    701: "Grandmaster",
}

def get_rank_name(rank_code: int) -> str:
    """
    Translates integer rank code to string name.
    If exact match not found, uses range-based heuristics.
    """
    if rank_code is None:
        return "Unranked"

    if rank_code in RANK_MAP:
        return RANK_MAP[rank_code]

    # Heuristics for codes not explicitly in map
    if 100 <= rank_code < 200: return f"Bronze"
    if 200 <= rank_code < 300: return f"Silver"
    if 300 <= rank_code < 400: return f"Gold"
    if 400 <= rank_code < 500: return f"Platinum"
    if 500 <= rank_code < 600: return f"Diamond"
    if 600 <= rank_code < 700: return "Heroic"
    if rank_code >= 700: return "Grandmaster"

    return "Unranked"

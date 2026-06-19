"""
Definitive mapping for rank integer codes to human-readable names.
Sourced from OB53 APK analysis and community-confirmed rank structures.
"""

# Battle Royale & Clash Squad Rank Mapping
RANK_MAP: dict[int, str] = {
    0: "Unranked",
    # Bronze (101-103)
    101: "Bronze I", 102: "Bronze II", 103: "Bronze III",
    # Silver (201-203)
    201: "Silver I", 202: "Silver II", 203: "Silver III",
    # Gold (301-304)
    301: "Gold I", 302: "Gold II", 303: "Gold III", 304: "Gold IV",
    # Platinum (401-404)
    401: "Platinum I", 402: "Platinum II", 403: "Platinum III", 404: "Platinum IV",
    # Diamond (501-504)
    501: "Diamond I", 502: "Diamond II", 503: "Diamond III", 504: "Diamond IV",
    # Heroic (601)
    601: "Heroic",
    # Master (602)
    602: "Master",
    # Grandmaster (701)
    701: "Grandmaster",
}

def get_rank_name(rank_code: int | None) -> str:
    """
    Translates an integer rank code to its human-readable equivalent.
    Returns 'Unranked' for 0 or None, and handles unknown codes gracefully.
    """
    if rank_code is None or rank_code == 0:
        return "Unranked"

    # Exact match from documented map
    if rank_code in RANK_MAP:
        return RANK_MAP[rank_code]

    # Fallback heuristic based on standard Free Fire tier increments
    if 1 <= rank_code <= 3: return f"Bronze {rank_code}"
    if 4 <= rank_code <= 6: return f"Silver {rank_code-3}"
    if 7 <= rank_code <= 10: return f"Gold {rank_code-6}"
    if 11 <= rank_code <= 14: return f"Platinum {rank_code-10}"
    if 15 <= rank_code <= 18: return f"Diamond {rank_code-14}"
    if rank_code == 19 or rank_code == 601: return "Heroic"
    if rank_code == 602: return "Master"
    if rank_code >= 20: return "Grandmaster"

    return "Unknown"

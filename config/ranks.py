"""
Mapping for rank integer codes to human-readable rank names.
Supports both Battle Royale (BR) and Clash Squad (CS) modes.
"""

# Common Rank Mapping (Generic for both BR and CS)
RANK_MAP: dict[int, str] = {
    0: "Unranked",
    101: "Bronze I", 102: "Bronze II", 103: "Bronze III",
    104: "Silver I", 105: "Silver II", 106: "Silver III",
    201: "Gold I", 202: "Gold II", 203: "Gold III", 204: "Gold IV",
    301: "Platinum I", 302: "Platinum II", 303: "Platinum III", 304: "Platinum IV",
    401: "Diamond I", 402: "Diamond II", 403: "Diamond III", 404: "Diamond IV",
    501: "Heroic",
    601: "Elite Heroic",
    701: "Grandmaster",
}

def get_rank_name(rank_code: int | None) -> str:
    """Translates integer rank code to string name."""
    if rank_code is None:
        return "Unknown"

    if rank_code in RANK_MAP:
        return RANK_MAP[rank_code]

    # Handle various code formats used across different regions/versions
    if 101 <= rank_code <= 103: return f"Bronze {rank_code - 100}"
    if 104 <= rank_code <= 106: return f"Silver {rank_code - 103}"
    if 201 <= rank_code <= 204: return f"Gold {rank_code - 200}"
    if 301 <= rank_code <= 304: return f"Platinum {rank_code - 300}"
    if 401 <= rank_code <= 404: return f"Diamond {rank_code - 400}"
    if rank_code == 501: return "Heroic"
    if rank_code == 601: return "Elite Heroic"
    if rank_code >= 701: return "Grandmaster"

    return "Unknown"

from __future__ import annotations
"""
Protobuf field ID mappings for request and response messages.
Based on community reverse-engineering of the Garena Free Fire wire protocol.
"""

# Request Field IDs (Strategy B)
REQUEST_FIELD_MAP: dict[int, str] = {
    1: "uid",
    2: "region",
    3: "version",
}

# Response Field IDs (Strategy B) - Grouped by Category
RESPONSE_FIELD_MAP: dict[int, str] = {
    # Account Info
    1: "account",
    101: "uid",
    102: "nickname",
    103: "level",
    104: "exp",
    105: "region",
    106: "season_id",
    107: "preferred_mode",
    108: "language",
    109: "signature",
    110: "honor_score",
    111: "total_likes",
    112: "ob_version",
    113: "created_at_epoch",
    114: "last_login_epoch",
    115: "account_type",

    # Rank Info
    2: "rank",
    201: "br_rank_code",
    202: "br_points",
    203: "br_max_rank_code",
    204: "br_visible",
    205: "cs_rank_code",
    206: "cs_points",
    207: "cs_visible",

    # Stats Info
    3: "stats",
    301: "br_solo",
    302: "br_duo",
    303: "br_squad",
    304: "cs_ranked",

    # StatLine sub-fields (usually nested or flat with prefixes)
    401: "matches",
    402: "wins",
    403: "kills",
    404: "deaths",
    405: "headshots",
    406: "avg_damage",
    407: "booyahs",

    # Social / Guild
    4: "social",
    501: "guild_id",
    502: "guild_name",
    503: "guild_level",
    504: "guild_member_count",
    505: "guild_capacity",
    506: "guild_leader_uid",
    507: "guild_leader_nickname",
    508: "guild_leader_level",
    509: "guild_leader_rank",

    # Pet Info
    5: "pet",
    601: "pet_name",
    602: "pet_level",
    603: "pet_exp",
    604: "pet_active_skill",
    605: "pet_skin_id",
    606: "pet_is_selected",

    # Cosmetics
    6: "cosmetics",
    701: "avatar_id",
    702: "banner_id",
    703: "pin_id",
    704: "character_id",
    705: "equipped_outfit_ids",
    706: "equipped_weapon_skin_ids",

    # Pass Info
    7: "pass_info",
    801: "booyah_pass_level",
    802: "fire_pass_status",
    803: "fire_pass_badge_count",

    # Credit Info
    8: "credit",
    901: "credit_score",
    902: "credit_reward_claimed",
    903: "credit_summary_period",

    # Ban Info
    9: "ban",
    1001: "is_banned",
    1002: "ban_period",
    1003: "ban_type",
}

"""
Protobuf field ID mappings for request and response messages.
Based on community reverse-engineering of the Garena Free Fire wire protocol.
"""

# Consolidated Field Map (Semantic Names)
PROTO_FIELD_MAP = {
    # Request Fields
    1: "uid",
    2: "region",
    3: "version",

    # Response Root Categories
    1: "account",
    2: "rank",
    3: "stats",
    4: "social",
    5: "pet",
    6: "cosmetics",
    7: "pass_info",
    8: "credit",
    9: "ban",

    # AccountInfo (Nested under ID 1)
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

    # RankInfo (Nested under ID 2)
    201: "br_rank_code",
    202: "br_points",
    203: "br_max_rank_code",
    204: "br_visible",
    205: "cs_rank_code",
    206: "cs_points",
    207: "cs_visible",

    # Stats Category (Nested under ID 3)
    301: "br_solo",
    302: "br_duo",
    303: "br_squad",
    304: "cs_ranked",

    # StatLine (Nested under 301, 302, 303, 304)
    401: "matches",
    402: "wins",
    403: "kills",
    404: "deaths",
    405: "headshots",
    406: "avg_damage",
    407: "booyahs",

    # Social/Guild (Nested under ID 4)
    501: "guild_id",
    502: "guild_name",
    503: "guild_level",
    504: "guild_member_count",
    505: "guild_capacity",
    506: "guild_leader_uid",
    507: "guild_leader_nickname",
    508: "guild_leader_level",
    509: "guild_leader_rank",

    # PetInfo (Nested under ID 5)
    601: "pet_name",
    602: "pet_level",
    603: "pet_exp",
    604: "pet_active_skill",
    605: "pet_skin_id",
    606: "pet_is_selected",

    # Cosmetics (Nested under ID 6)
    701: "avatar_id",
    702: "banner_id",
    703: "pin_id",
    704: "character_id",
    705: "equipped_outfit_ids",
    706: "equipped_weapon_skin_ids",

    # Pass Info (Nested under ID 7)
    801: "booyah_pass_level",
    802: "fire_pass_status",
    803: "fire_pass_badge_count",

    # Credit Info (Nested under ID 8)
    901: "credit_score",
    902: "credit_reward_claimed",
    903: "credit_summary_period",

    # Ban Info (Nested under ID 9)
    1001: "is_banned",
    1002: "ban_period",
    1003: "ban_type",
}

# Compatibility Aliases
REQUEST_FIELD_MAP = {1: "uid", 2: "region", 3: "version"}
RESPONSE_FIELD_MAP = PROTO_FIELD_MAP

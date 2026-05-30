import time
import logging
from typing import Any, Dict, Optional, Union
from core.crypto import aes_decrypt
from core.proto import decode_response
from api.schemas import PlayerData
from config.ranks import get_rank_name
from api.errors import FFError, ErrorCode

logger = logging.getLogger(__name__)

def decode_player_data(raw_encrypted: bytes) -> PlayerData:
    """
    Decrypts, decodes, and maps raw Garena response bytes to a PlayerData model.
    Utilizes recursive Strategy B decoding for semantic mapping.
    """
    try:
        # Step 1: AES Decrypt
        decrypted_bytes = aes_decrypt(raw_encrypted)

        # Step 2: Protobuf Decode (Recursive Strategy B)
        # Result is already mapped to semantic names from RESPONSE_FIELD_MAP
        decoded = decode_response(decrypted_bytes)

        def safe_get(data: Dict[str, Any], key: str, default: Any = None) -> Any:
            if not isinstance(data, dict):
                return default
            return data.get(key, default)

        def to_str(val: Any) -> Optional[str]:
            if isinstance(val, bytes):
                try:
                    return val.decode('utf-8')
                except:
                    return None
            return str(val) if val is not None else None

        def format_timestamp(epoch: Optional[int]) -> Optional[str]:
            if not epoch:
                return None
            try:
                return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(epoch))
            except:
                return None

        # --- Data Mapping ---

        # Account
        acc_raw = safe_get(decoded, "account", {})
        created_at_epoch = safe_get(acc_raw, "created_at_epoch")
        last_login_epoch = safe_get(acc_raw, "last_login_epoch")

        account = {
            "uid": to_str(safe_get(acc_raw, "uid")),
            "nickname": to_str(safe_get(acc_raw, "nickname")),
            "level": safe_get(acc_raw, "level"),
            "exp": safe_get(acc_raw, "exp"),
            "region": to_str(safe_get(acc_raw, "region")),
            "season_id": safe_get(acc_raw, "season_id"),
            "preferred_mode": to_str(safe_get(acc_raw, "preferred_mode")) or "Battle Royale",
            "language": to_str(safe_get(acc_raw, "language")) or "English",
            "signature": to_str(safe_get(acc_raw, "signature")),
            "honor_score": safe_get(acc_raw, "honor_score"),
            "total_likes": safe_get(acc_raw, "total_likes"),
            "ob_version": to_str(safe_get(acc_raw, "ob_version")),
            "created_at_epoch": created_at_epoch,
            "created_at": format_timestamp(created_at_epoch),
            "last_login_epoch": last_login_epoch,
            "last_login": format_timestamp(last_login_epoch),
            "account_type": "Normal" if safe_get(acc_raw, "account_type") == 0 else "Special"
        }

        # Rank
        rank_raw = safe_get(decoded, "rank", {})
        rank = {
            "battle_royale": {
                "rank_name": get_rank_name(safe_get(rank_raw, "br_rank_code")),
                "rank_code": safe_get(rank_raw, "br_rank_code"),
                "points": safe_get(rank_raw, "br_points"),
                "max_rank_name": get_rank_name(safe_get(rank_raw, "br_max_rank_code")),
                "max_rank_code": safe_get(rank_raw, "br_max_rank_code"),
                "visible": bool(safe_get(rank_raw, "br_visible", True))
            },
            "clash_squad": {
                "rank_name": get_rank_name(safe_get(rank_raw, "cs_rank_code")),
                "rank_code": safe_get(rank_raw, "cs_rank_code"),
                "points": safe_get(rank_raw, "cs_points"),
                "visible": bool(safe_get(rank_raw, "cs_visible", True))
            }
        }

        # Stats
        stats_raw = safe_get(decoded, "stats", {})

        def map_stat_line(d: Dict[str, Any]) -> Dict[str, Any]:
            m = safe_get(d, "matches", 0)
            w = safe_get(d, "wins", 0)
            k = safe_get(d, "kills", 0)
            de = safe_get(d, "deaths", 0)
            hs = safe_get(d, "headshots", 0)

            return {
                "matches": m,
                "wins": w,
                "win_rate": f"{(w / max(m, 1) * 100):.2f}%",
                "kills": k,
                "deaths": de,
                "kd_ratio": round(k / max(de, 1), 2),
                "headshots": hs,
                "headshot_rate": f"{(hs / max(k, 1) * 100):.2f}%",
                "avg_damage_per_match": round(safe_get(d, "avg_damage", 0.0), 2),
                "booyahs": w
            }

        stats = {
            "battle_royale": {
                "solo": map_stat_line(safe_get(stats_raw, "br_solo", {})),
                "duo": map_stat_line(safe_get(stats_raw, "br_duo", {})),
                "squad": map_stat_line(safe_get(stats_raw, "br_squad", {}))
            },
            "clash_squad": {
                "ranked": {
                    "matches": safe_get(safe_get(stats_raw, "cs_ranked", {}), "matches", 0),
                    "wins": safe_get(safe_get(stats_raw, "cs_ranked", {}), "wins", 0),
                    "win_rate": "0.00%",
                    "kills": safe_get(safe_get(stats_raw, "cs_ranked", {}), "kills", 0),
                    "kd_ratio": 0.0
                }
            }
        }
        # CS Ranked Calculations
        cs_r = stats["clash_squad"]["ranked"]
        cs_r["win_rate"] = f"{(cs_r['wins'] / max(cs_r['matches'], 1) * 100):.2f}%"
        cs_r["kd_ratio"] = round(cs_r["kills"] / max(cs_r["matches"] - cs_r["wins"], 1), 2)

        # Social
        social_raw = safe_get(decoded, "social", {})
        guild_id = to_str(safe_get(social_raw, "guild_id"))
        social = {
            "guild": {
                "id": guild_id,
                "name": to_str(safe_get(social_raw, "guild_name")),
                "level": safe_get(social_raw, "guild_level"),
                "member_count": safe_get(social_raw, "guild_member_count"),
                "capacity": safe_get(social_raw, "guild_capacity"),
                "leader": {
                    "uid": to_str(safe_get(social_raw, "guild_leader_uid")),
                    "nickname": to_str(safe_get(social_raw, "guild_leader_nickname")),
                    "level": safe_get(social_raw, "guild_leader_level"),
                    "rank_name": get_rank_name(safe_get(social_raw, "guild_leader_rank"))
                }
            } if guild_id else None
        }

        # Pet
        pet_raw = safe_get(decoded, "pet", {})
        pet_name = to_str(safe_get(pet_raw, "pet_name"))
        pet = {
            "name": pet_name,
            "level": safe_get(pet_raw, "pet_level"),
            "exp": safe_get(pet_raw, "pet_exp"),
            "active_skill": to_str(safe_get(pet_raw, "pet_active_skill")),
            "skin_id": safe_get(pet_raw, "pet_skin_id"),
            "is_selected": bool(safe_get(pet_raw, "pet_is_selected"))
        } if pet_name else None

        # Cosmetics
        cosm_raw = safe_get(decoded, "cosmetics", {})

        def to_int_list(val: Any) -> list[int]:
            if isinstance(val, list):
                return [int.from_bytes(x, 'little') if isinstance(x, bytes) else int(x) for x in val]
            if isinstance(val, (bytes, int)):
                return [int.from_bytes(val, 'little') if isinstance(val, bytes) else int(val)]
            return []

        cosmetics = {
            "avatar_id": safe_get(cosm_raw, "avatar_id"),
            "banner_id": safe_get(cosm_raw, "banner_id"),
            "pin_id": safe_get(cosm_raw, "pin_id"),
            "character_id": safe_get(cosm_raw, "character_id"),
            "equipped_outfit_ids": to_int_list(safe_get(cosm_raw, "equipped_outfit_ids", [])),
            "equipped_weapon_skin_ids": to_int_list(safe_get(cosm_raw, "equipped_weapon_skin_ids", []))
        }

        # Pass
        pass_raw = safe_get(decoded, "pass_info", {})
        pass_info = {
            "booyah_pass_level": safe_get(pass_raw, "booyah_pass_level"),
            "fire_pass_status": to_str(safe_get(pass_raw, "fire_pass_status")) or "Basic",
            "fire_pass_badge_count": safe_get(pass_raw, "fire_pass_badge_count")
        }

        # Credit
        cred_raw = safe_get(decoded, "credit", {})
        credit = {
            "score": safe_get(cred_raw, "credit_score"),
            "reward_claimed": bool(safe_get(cred_raw, "credit_reward_claimed")),
            "summary_period": to_str(safe_get(cred_raw, "credit_summary_period"))
        }

        # Ban
        ban_raw = safe_get(decoded, "ban", {})
        ban = {
            "is_banned": bool(safe_get(ban_raw, "is_banned")),
            "ban_period": to_str(safe_get(ban_raw, "ban_period")),
            "ban_type": to_str(safe_get(ban_raw, "ban_type"))
        }

        return PlayerData(
            account=account,
            rank=rank,
            stats=stats,
            social=social,
            pet=pet,
            cosmetics=cosmetics,
            pass_info=pass_info,
            credit=credit,
            ban=ban
        )

    except FFError:
        raise
    except Exception as e:
        logger.exception("Decoding error")
        raise FFError(
            ErrorCode.DECODE_ERROR,
            f"Failed to decode player data: {str(e)}"
        )

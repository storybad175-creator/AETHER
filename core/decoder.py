import time
import logging
from datetime import datetime, timezone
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
    Handles nested protobuf messages via Strategy B with semantic mapping.
    """
    try:
        # Step 1: AES Decrypt
        decrypted_bytes = aes_decrypt(raw_encrypted)

        # Step 2: Protobuf Decode (Recursive Strategy B)
        # The decode_response now returns a dict with semantic keys where possible.
        decoded = decode_response(decrypted_bytes)

        def safe_get(data: Any, key: Union[str, int], default: Any = None) -> Any:
            if not isinstance(data, dict):
                return default
            return data.get(key, default)

        def to_iso8601(epoch: Optional[int]) -> Optional[str]:
            if epoch is None:
                return None
            try:
                return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            except Exception:
                return None

        # --- Mapping to PlayerData ---

        # 1: Account
        acc_raw = safe_get(decoded, "account", {})
        created_at_epoch = safe_get(acc_raw, "created_at_epoch")
        last_login_epoch = safe_get(acc_raw, "last_login_epoch")

        account = {
            "uid": str(safe_get(acc_raw, "uid", "")),
            "nickname": safe_get(acc_raw, "nickname"),
            "level": safe_get(acc_raw, "level"),
            "exp": safe_get(acc_raw, "exp"),
            "region": safe_get(acc_raw, "region"),
            "season_id": safe_get(acc_raw, "season_id"),
            "preferred_mode": safe_get(acc_raw, "preferred_mode") or "Battle Royale",
            "language": safe_get(acc_raw, "language") or "English",
            "signature": safe_get(acc_raw, "signature"),
            "honor_score": safe_get(acc_raw, "honor_score"),
            "total_likes": safe_get(acc_raw, "total_likes"),
            "ob_version": safe_get(acc_raw, "ob_version"),
            "created_at_epoch": created_at_epoch,
            "created_at": to_iso8601(created_at_epoch),
            "last_login_epoch": last_login_epoch,
            "last_login": to_iso8601(last_login_epoch),
            "account_type": "Normal" if safe_get(acc_raw, "account_type") == 0 else "Special"
        }

        # 2: Rank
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

        # 3: Stats
        stats_raw = safe_get(decoded, "stats", {})

        def parse_stat_line(d: Any) -> Dict[str, Any]:
            if not isinstance(d, dict):
                d = {}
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

        cs_raw = safe_get(stats_raw, "cs_ranked", {})
        cs_matches = safe_get(cs_raw, "matches", 0)
        cs_wins = safe_get(cs_raw, "wins", 0)
        cs_kills = safe_get(cs_raw, "kills", 0)

        stats = {
            "battle_royale": {
                "solo": parse_stat_line(safe_get(stats_raw, "br_solo")),
                "duo": parse_stat_line(safe_get(stats_raw, "br_duo")),
                "squad": parse_stat_line(safe_get(stats_raw, "br_squad"))
            },
            "clash_squad": {
                "ranked": {
                    "matches": cs_matches,
                    "wins": cs_wins,
                    "win_rate": f"{(cs_wins / max(cs_matches, 1) * 100):.2f}%",
                    "kills": cs_kills,
                    "kd_ratio": round(cs_kills / max(cs_matches - cs_wins, 1), 2)
                }
            }
        }

        # 4: Social
        soc_raw = safe_get(decoded, "social", {})
        guild_id = safe_get(soc_raw, "guild_id")
        social = {
            "guild": {
                "id": str(guild_id),
                "name": safe_get(soc_raw, "guild_name"),
                "level": safe_get(soc_raw, "guild_level"),
                "member_count": safe_get(soc_raw, "guild_member_count"),
                "capacity": safe_get(soc_raw, "guild_capacity"),
                "leader": {
                    "uid": str(safe_get(soc_raw, "guild_leader_uid", "")),
                    "nickname": safe_get(soc_raw, "guild_leader_nickname"),
                    "level": safe_get(soc_raw, "guild_leader_level"),
                    "rank_name": get_rank_name(safe_get(soc_raw, "guild_leader_rank"))
                }
            } if guild_id else None
        }

        # 5: Pet
        pet_raw = safe_get(decoded, "pet", {})
        pet_name = safe_get(pet_raw, "pet_name")
        pet = {
            "name": pet_name,
            "level": safe_get(pet_raw, "pet_level"),
            "exp": safe_get(pet_raw, "pet_exp"),
            "active_skill": safe_get(pet_raw, "pet_active_skill"),
            "skin_id": safe_get(pet_raw, "pet_skin_id"),
            "is_selected": bool(safe_get(pet_raw, "pet_is_selected"))
        } if pet_name else None

        # 6: Cosmetics
        cosm_raw = safe_get(decoded, "cosmetics", {})

        def to_int_list(data: Any) -> list[int]:
            if isinstance(data, list):
                res = []
                for x in data:
                    if isinstance(x, bytes):
                        res.append(int.from_bytes(x, 'little'))
                    elif isinstance(x, (int, str)) and str(x).isdigit():
                        res.append(int(x))
                return res
            if isinstance(data, bytes):
                return [int.from_bytes(data, 'little')]
            if isinstance(data, (int, str)) and str(data).isdigit():
                return [int(data)]
            return []

        cosmetics = {
            "avatar_id": safe_get(cosm_raw, "avatar_id"),
            "banner_id": safe_get(cosm_raw, "banner_id"),
            "pin_id": safe_get(cosm_raw, "pin_id"),
            "character_id": safe_get(cosm_raw, "character_id"),
            "equipped_outfit_ids": to_int_list(safe_get(cosm_raw, "equipped_outfit_ids", [])),
            "equipped_weapon_skin_ids": to_int_list(safe_get(cosm_raw, "equipped_weapon_skin_ids", []))
        }

        # 7: Pass
        pass_raw = safe_get(decoded, "pass_info", {})
        pass_info = {
            "booyah_pass_level": safe_get(pass_raw, "booyah_pass_level"),
            "fire_pass_status": safe_get(pass_raw, "fire_pass_status") or "Basic",
            "fire_pass_badge_count": safe_get(pass_raw, "fire_pass_badge_count")
        }

        # 8: Credit
        cred_raw = safe_get(decoded, "credit", {})
        credit = {
            "score": safe_get(cred_raw, "credit_score"),
            "reward_claimed": bool(safe_get(cred_raw, "credit_reward_claimed")),
            "summary_period": safe_get(cred_raw, "credit_summary_period")
        }

        # 9: Ban
        ban_raw = safe_get(decoded, "ban", {})
        ban = {
            "is_banned": bool(safe_get(ban_raw, "is_banned")),
            "ban_period": safe_get(ban_raw, "ban_period"),
            "ban_type": safe_get(ban_raw, "ban_type")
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

    except Exception as e:
        if isinstance(e, FFError):
            raise
        logger.exception("Decoding error")
        raise FFError(
            ErrorCode.DECODE_ERROR,
            f"Failed to decode player data: {str(e)}",
            extra={"possible_key_rotation": True, "action": "Update AES_KEY and AES_IV in .env"}
        )

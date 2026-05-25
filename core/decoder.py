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
    Handles nested protobuf messages via recursive Strategy B.
    """
    try:
        # Step 1: AES Decrypt
        decrypted_bytes = aes_decrypt(raw_encrypted)

        # Step 2: Protobuf Decode
        # Result will be a dict with semantic keys from RESPONSE_FIELD_MAP
        decoded = decode_response(decrypted_bytes)

        def to_str(data: Any) -> Optional[str]:
            if isinstance(data, bytes):
                try:
                    return data.decode('utf-8')
                except:
                    return None
            return str(data) if data is not None else None

        def to_iso(epoch: Optional[int]) -> Optional[str]:
            if epoch:
                return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            return None

        # 1: Account
        acc = decoded.get("account", {})
        account = {
            "uid": to_str(acc.get("uid")),
            "nickname": to_str(acc.get("nickname")),
            "level": acc.get("level"),
            "exp": acc.get("exp"),
            "region": to_str(acc.get("region")),
            "season_id": acc.get("season_id"),
            "preferred_mode": to_str(acc.get("preferred_mode")) or "Battle Royale",
            "language": to_str(acc.get("language")) or "English",
            "signature": to_str(acc.get("signature")),
            "honor_score": acc.get("honor_score"),
            "total_likes": acc.get("total_likes"),
            "ob_version": to_str(acc.get("ob_version")),
            "created_at_epoch": acc.get("created_at_epoch"),
            "created_at": to_iso(acc.get("created_at_epoch")),
            "last_login_epoch": acc.get("last_login_epoch"),
            "last_login": to_iso(acc.get("last_login_epoch")),
            "account_type": "Normal" if acc.get("account_type") == 0 else "Special"
        }

        # 2: Rank
        r = decoded.get("rank", {})
        rank = {
            "battle_royale": {
                "rank_name": get_rank_name(r.get("br_rank_code")),
                "rank_code": r.get("br_rank_code"),
                "points": r.get("br_points"),
                "max_rank_name": get_rank_name(r.get("br_max_rank_code")),
                "max_rank_code": r.get("br_max_rank_code"),
                "visible": bool(r.get("br_visible", True))
            },
            "clash_squad": {
                "rank_name": get_rank_name(r.get("cs_rank_code")),
                "rank_code": r.get("cs_rank_code"),
                "points": r.get("cs_points"),
                "visible": bool(r.get("cs_visible", True))
            }
        }

        # 3: Stats
        s_root = decoded.get("stats", {})

        def map_stat_line(d: Dict[str, Any]) -> Dict[str, Any]:
            m = d.get("matches", 0)
            w = d.get("wins", 0)
            k = d.get("kills", 0)
            de = d.get("deaths", 0)
            hs = d.get("headshots", 0)

            return {
                "matches": m,
                "wins": w,
                "win_rate": f"{(w / max(m, 1) * 100):.2f}%",
                "kills": k,
                "deaths": de,
                "kd_ratio": round(k / max(de, 1), 2),
                "headshots": hs,
                "headshot_rate": f"{(hs / max(k, 1) * 100):.2f}%",
                "avg_damage_per_match": round(float(d.get("avg_damage", 0.0)), 2),
                "booyahs": d.get("booyahs", w)
            }

        cs_r_raw = s_root.get("cs_ranked", {})
        cs_matches = cs_r_raw.get("matches", 0)
        cs_wins = cs_r_raw.get("wins", 0)
        cs_kills = cs_r_raw.get("kills", 0)

        stats = {
            "battle_royale": {
                "solo": map_stat_line(s_root.get("br_solo", {})),
                "duo": map_stat_line(s_root.get("br_duo", {})),
                "squad": map_stat_line(s_root.get("br_squad", {}))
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
        soc = decoded.get("social", {})
        guild_id = to_str(soc.get("guild_id"))
        social = {
            "guild": {
                "id": guild_id,
                "name": to_str(soc.get("guild_name")),
                "level": soc.get("guild_level"),
                "member_count": soc.get("guild_member_count"),
                "capacity": soc.get("guild_capacity"),
                "leader": {
                    "uid": to_str(soc.get("guild_leader_uid")),
                    "nickname": to_str(soc.get("guild_leader_nickname")),
                    "level": soc.get("guild_leader_level"),
                    "rank_name": get_rank_name(soc.get("guild_leader_rank"))
                }
            } if guild_id else None
        }

        # 5: Pet
        p = decoded.get("pet", {})
        pet_name = to_str(p.get("pet_name"))
        pet = {
            "name": pet_name,
            "level": p.get("pet_level"),
            "exp": p.get("pet_exp"),
            "active_skill": to_str(p.get("pet_active_skill")),
            "skin_id": p.get("pet_skin_id"),
            "is_selected": bool(p.get("pet_is_selected"))
        } if pet_name else None

        # 6: Cosmetics
        c = decoded.get("cosmetics", {})

        def to_int_list(data: Any) -> list[int]:
            if isinstance(data, list):
                return [int(x) for x in data if str(x).isdigit()]
            if data is not None:
                return [int(data)]
            return []

        cosmetics = {
            "avatar_id": c.get("avatar_id"),
            "banner_id": c.get("banner_id"),
            "pin_id": c.get("pin_id"),
            "character_id": c.get("character_id"),
            "equipped_outfit_ids": to_int_list(c.get("equipped_outfit_ids", [])),
            "equipped_weapon_skin_ids": to_int_list(c.get("equipped_weapon_skin_ids", []))
        }

        # 7: Pass
        pas = decoded.get("pass_info", {})
        pass_info = {
            "booyah_pass_level": pas.get("booyah_pass_level"),
            "fire_pass_status": to_str(pas.get("fire_pass_status")) or "Basic",
            "fire_pass_badge_count": pas.get("fire_pass_badge_count")
        }

        # 8: Credit
        cred = decoded.get("credit", {})
        credit = {
            "score": cred.get("credit_score"),
            "reward_claimed": bool(cred.get("credit_reward_claimed")),
            "summary_period": to_str(cred.get("credit_summary_period"))
        }

        # 9: Ban
        bn = decoded.get("ban", {})
        ban = {
            "is_banned": bool(bn.get("is_banned")),
            "ban_period": to_str(bn.get("ban_period")),
            "ban_type": to_str(bn.get("ban_type"))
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
        # Check for possible key rotation (FM-04)
        is_proto_error = any(x in str(e).lower() for x in ["tag", "wire", "varint", "index out of range"])
        extra = {}
        if is_proto_error:
            logger.warning("Decryption succeeded but protobuf parsing failed. POSSIBLE AES KEY ROTATION DETECTED.")
            extra = {"possible_key_rotation": True, "action": "Update AES_KEY and AES_IV in .env"}

        raise FFError(
            ErrorCode.DECODE_ERROR,
            f"Failed to decode player data: {str(e)}",
            extra=extra
        )

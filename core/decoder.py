import time
import logging
from typing import Any, Dict, Optional, Union, List
from core.crypto import aes_decrypt
from core.proto import decode_response
from api.schemas import PlayerData
from config.ranks import get_rank_name
from api.errors import FFError, ErrorCode

logger = logging.getLogger(__name__)

def decode_player_data(raw_encrypted: bytes) -> PlayerData:
    """
    Decrypts, decodes, and maps raw Garena response bytes to a PlayerData model.
    Handles nested protobuf messages and performs statistics calculations.
    """
    try:
        # Step 1: AES Decrypt
        try:
            decrypted_bytes = aes_decrypt(raw_encrypted)
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise FFError(
                ErrorCode.DECODE_ERROR,
                "Failed to decrypt payload. Possible AES key rotation.",
                extra={"possible_key_rotation": True}
            )

        # Step 2: Protobuf Decode
        # Strategy B handles recursion, so raw_msg is already a nested dict.
        raw_msg = decode_response(decrypted_bytes)
        if not raw_msg:
            raise ValueError("Empty or invalid protobuf payload.")

        def safe_get(data: Dict[int, Any], field_id: int, default: Any = None) -> Any:
            if not isinstance(data, dict): return default
            return data.get(field_id, default)

        def to_str(data: Any) -> Optional[str]:
            if isinstance(data, bytes):
                try:
                    return data.decode('utf-8')
                except:
                    return None
            return str(data) if data is not None else None

        def decode_varint_list(data: Any) -> List[int]:
            """Decodes a packed repeated varint field."""
            if isinstance(data, list):
                return [int(x) if not isinstance(x, bytes) else int.from_bytes(x, 'little') for x in data]
            if isinstance(data, bytes):
                # Protobuf packed repeated field
                res = []
                p = 0
                while p < len(data):
                    from core.proto import decode_varint
                    val, p = decode_varint(data, p)
                    res.append(val)
                return res
            return []

        # --- Mapping Logic ---

        # 1: Account
        acc_raw = safe_get(raw_msg, 1, {})
        created_at_epoch = safe_get(acc_raw, 113, 0)
        last_login_epoch = safe_get(acc_raw, 114, 0)

        account = {
            "uid": to_str(safe_get(acc_raw, 101)),
            "nickname": to_str(safe_get(acc_raw, 102)),
            "level": safe_get(acc_raw, 103),
            "exp": safe_get(acc_raw, 104),
            "region": to_str(safe_get(acc_raw, 105)),
            "season_id": safe_get(acc_raw, 106),
            "preferred_mode": to_str(safe_get(acc_raw, 107)) or "Battle Royale",
            "language": to_str(safe_get(acc_raw, 108)) or "English",
            "signature": to_str(safe_get(acc_raw, 109)),
            "honor_score": safe_get(acc_raw, 110),
            "total_likes": safe_get(acc_raw, 111),
            "ob_version": to_str(safe_get(acc_raw, 112)),
            "created_at_epoch": created_at_epoch,
            "created_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(created_at_epoch)) if created_at_epoch else None,
            "last_login_epoch": last_login_epoch,
            "last_login": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(last_login_epoch)) if last_login_epoch else None,
            "account_type": "Normal" if safe_get(acc_raw, 115) == 0 else "Special"
        }

        # 2: Rank
        rank_raw = safe_get(raw_msg, 2, {})
        rank = {
            "battle_royale": {
                "rank_name": get_rank_name(safe_get(rank_raw, 201)),
                "rank_code": safe_get(rank_raw, 201),
                "points": safe_get(rank_raw, 202),
                "max_rank_name": get_rank_name(safe_get(rank_raw, 203)),
                "max_rank_code": safe_get(rank_raw, 203),
                "visible": bool(safe_get(rank_raw, 204, True))
            },
            "clash_squad": {
                "rank_name": get_rank_name(safe_get(rank_raw, 205)),
                "rank_code": safe_get(rank_raw, 205),
                "points": safe_get(rank_raw, 206),
                "visible": bool(safe_get(rank_raw, 207, True))
            }
        }

        # 3: Stats
        stats_raw = safe_get(raw_msg, 3, {})

        def parse_stat_line(data: Any) -> Dict[str, Any]:
            d = data if isinstance(data, dict) else {}
            m = safe_get(d, 401, 0)
            w = safe_get(d, 402, 0)
            k = safe_get(d, 403, 0)
            de = safe_get(d, 404, 0)
            hs = safe_get(d, 405, 0)
            dmg = safe_get(d, 406, 0.0)

            return {
                "matches": m,
                "wins": w,
                "win_rate": f"{(w / max(m, 1) * 100):.2f}%",
                "kills": k,
                "deaths": de,
                "kd_ratio": round(k / max(de, 1), 2),
                "headshots": hs,
                "headshot_rate": f"{(hs / max(k, 1) * 100):.2f}%",
                "avg_damage_per_match": round(dmg / max(m, 1), 2) if isinstance(dmg, (int, float)) else 0.0,
                "booyahs": w
            }

        stats = {
            "battle_royale": {
                "solo": parse_stat_line(safe_get(stats_raw, 301)),
                "duo": parse_stat_line(safe_get(stats_raw, 302)),
                "squad": parse_stat_line(safe_get(stats_raw, 303))
            },
            "clash_squad": {
                "ranked": {
                    "matches": safe_get(safe_get(stats_raw, 304, {}), 401, 0),
                    "wins": safe_get(safe_get(stats_raw, 304, {}), 402, 0),
                    "win_rate": "0.00%",
                    "kills": safe_get(safe_get(stats_raw, 304, {}), 403, 0),
                    "kd_ratio": 0.0
                }
            }
        }
        # Final CS calculations
        cs_r = stats["clash_squad"]["ranked"]
        cs_r["win_rate"] = f"{(cs_r['wins'] / max(cs_r['matches'], 1) * 100):.2f}%"
        cs_r["kd_ratio"] = round(cs_r["kills"] / max(cs_r["matches"], 1), 2) # CS K/D is often matches-based or round-based

        # 4: Social
        soc_raw = safe_get(raw_msg, 4, {})
        guild_id = to_str(safe_get(soc_raw, 501))
        social = {
            "guild": {
                "id": guild_id,
                "name": to_str(safe_get(soc_raw, 502)),
                "level": safe_get(soc_raw, 503),
                "member_count": safe_get(soc_raw, 504),
                "capacity": safe_get(soc_raw, 505),
                "leader": {
                    "uid": to_str(safe_get(soc_raw, 506)),
                    "nickname": to_str(safe_get(soc_raw, 507)),
                    "level": safe_get(soc_raw, 508),
                    "rank_name": get_rank_name(safe_get(soc_raw, 509))
                }
            } if guild_id else None
        }

        # 5: Pet
        pet_raw = safe_get(raw_msg, 5, {})
        pet_name = to_str(safe_get(pet_raw, 601))
        pet = {
            "name": pet_name,
            "level": safe_get(pet_raw, 602),
            "exp": safe_get(pet_raw, 603),
            "active_skill": to_str(safe_get(pet_raw, 604)),
            "skin_id": safe_get(pet_raw, 605),
            "is_selected": bool(safe_get(pet_raw, 606))
        } if pet_name else None

        # 6: Cosmetics
        cos_raw = safe_get(raw_msg, 6, {})
        cosmetics = {
            "avatar_id": safe_get(cos_raw, 701),
            "banner_id": safe_get(cos_raw, 702),
            "pin_id": safe_get(cos_raw, 703),
            "character_id": safe_get(cos_raw, 704),
            "equipped_outfit_ids": decode_varint_list(safe_get(cos_raw, 705, [])),
            "equipped_weapon_skin_ids": decode_varint_list(safe_get(cos_raw, 706, []))
        }

        # 7: Pass
        pass_raw = safe_get(raw_msg, 7, {})
        pass_info = {
            "booyah_pass_level": safe_get(pass_raw, 801),
            "fire_pass_status": to_str(safe_get(pass_raw, 802)) or "Basic",
            "fire_pass_badge_count": safe_get(pass_raw, 803)
        }

        # 8: Credit
        cre_raw = safe_get(raw_msg, 8, {})
        credit = {
            "score": safe_get(cre_raw, 901, 100),
            "reward_claimed": bool(safe_get(cre_raw, 902)),
            "summary_period": to_str(safe_get(cre_raw, 903))
        }

        # 9: Ban
        ban_raw = safe_get(raw_msg, 9, {})
        ban = {
            "is_banned": bool(safe_get(ban_raw, 1001)),
            "ban_period": to_str(safe_get(ban_raw, 1002)),
            "ban_type": to_str(safe_get(ban_raw, 1003))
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
        logger.exception("Final decoding stage failed")
        raise FFError(ErrorCode.DECODE_ERROR, f"Data mapping failed: {str(e)}")

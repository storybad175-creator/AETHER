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
    Utilizes recursive Strategy B decoding and rounds statistics.
    """
    try:
        # Step 1: AES Decrypt
        try:
            decrypted_bytes = aes_decrypt(raw_encrypted)
        except ValueError as e:
            # Possible key rotation if decryption fails or padding is wrong
            raise FFError(
                ErrorCode.DECODE_ERROR,
                "Failed to decrypt response. This may indicate an AES key rotation.",
                extra={"possible_key_rotation": True}
            )

        # Step 2: Protobuf Decode
        # Strategy B is recursive, so raw_msg will be a deeply nested dict
        raw_msg = decode_response(decrypted_bytes)

        def safe_get(data: Any, field_id: int, default: Any = None) -> Any:
            if not isinstance(data, dict):
                return default
            return data.get(field_id, default)

        def to_str(data: Any) -> Optional[str]:
            if isinstance(data, bytes):
                try:
                    return data.decode('utf-8')
                except:
                    return None
            return str(data) if data is not None else None

        def format_iso(epoch: Any) -> Optional[str]:
            if not epoch or not isinstance(epoch, (int, float)):
                return None
            return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(epoch))

        # --- Mapping logic ---

        # 1: Account Info
        acc_raw = safe_get(raw_msg, 1)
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
            "created_at_epoch": safe_get(acc_raw, 113),
            "created_at": format_iso(safe_get(acc_raw, 113)),
            "last_login_epoch": safe_get(acc_raw, 114),
            "last_login": format_iso(safe_get(acc_raw, 114)),
            "account_type": "Normal" if safe_get(acc_raw, 115) == 0 else "Special"
        }

        # 2: Rank Info
        rank_raw = safe_get(raw_msg, 2)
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

        # 3: Stats Info
        stats_raw = safe_get(raw_msg, 3)

        def parse_stat_line(d: Any) -> Dict[str, Any]:
            m = safe_get(d, 401, 0)
            w = safe_get(d, 402, 0)
            k = safe_get(d, 403, 0)
            de = safe_get(d, 404, 0)
            hs = safe_get(d, 405, 0)
            dmg = float(safe_get(d, 406, 0.0))

            return {
                "matches": m,
                "wins": w,
                "win_rate": f"{(w / max(m, 1) * 100):.2f}%",
                "kills": k,
                "deaths": de,
                "kd_ratio": round(k / max(de, 1), 2),
                "headshots": hs,
                "headshot_rate": f"{(hs / max(k, 1) * 100):.2f}%",
                "avg_damage_per_match": round(dmg, 2),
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
                    "matches": safe_get(safe_get(stats_raw, 304), 401, 0),
                    "wins": safe_get(safe_get(stats_raw, 304), 402, 0),
                    "win_rate": "0.00%",
                    "kills": safe_get(safe_get(stats_raw, 304), 403, 0),
                    "kd_ratio": 0.0
                }
            }
        }
        # Correct CS ranked stats
        csr = stats["clash_squad"]["ranked"]
        csr["win_rate"] = f"{(csr['wins'] / max(csr['matches'], 1) * 100):.2f}%"
        # In CS, losses are a proxy for deaths
        csr["kd_ratio"] = round(csr["kills"] / max(csr["matches"] - csr["wins"], 1), 2)

        # 4: Social / Guild
        social_raw = safe_get(raw_msg, 4)
        guild_id = to_str(safe_get(social_raw, 501))
        social = {
            "guild": {
                "id": guild_id,
                "name": to_str(safe_get(social_raw, 502)),
                "level": safe_get(social_raw, 503),
                "member_count": safe_get(social_raw, 504),
                "capacity": safe_get(social_raw, 505),
                "leader": {
                    "uid": to_str(safe_get(social_raw, 506)),
                    "nickname": to_str(safe_get(social_raw, 507)),
                    "level": safe_get(social_raw, 508),
                    "rank_name": get_rank_name(safe_get(social_raw, 509))
                }
            } if guild_id else None
        }

        # 5: Pet
        pet_raw = safe_get(raw_msg, 5)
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
        cosm_raw = safe_get(raw_msg, 6)

        def decode_varint_list(data: Any) -> List[int]:
            """Helper to parse packed varint lists if they come as raw bytes."""
            if not isinstance(data, bytes):
                return [data] if isinstance(data, int) else []

            results = []
            pos = 0
            while pos < len(data):
                try:
                    val, pos = decode_varint_internal(data, pos)
                    results.append(val)
                except:
                    break
            return results

        def decode_varint_internal(data, pos):
            # Inline varint decoder to avoid circular imports if any
            res, shift = 0, 0
            while True:
                b = data[pos]
                res |= (b & 0x7F) << shift
                pos += 1
                if not (b & 0x80): break
                shift += 7
            return res, pos

        cosmetics = {
            "avatar_id": safe_get(cosm_raw, 701),
            "banner_id": safe_get(cosm_raw, 702),
            "pin_id": safe_get(cosm_raw, 703),
            "character_id": safe_get(cosm_raw, 704),
            "equipped_outfit_ids": decode_varint_list(safe_get(cosm_raw, 705, [])),
            "equipped_weapon_skin_ids": decode_varint_list(safe_get(cosm_raw, 706, []))
        }

        # 7: Pass
        pass_raw = safe_get(raw_msg, 7)
        pass_info = {
            "booyah_pass_level": safe_get(pass_raw, 801),
            "fire_pass_status": to_str(safe_get(pass_raw, 802)) or "Basic",
            "fire_pass_badge_count": safe_get(pass_raw, 803)
        }

        # 8: Credit
        cred_raw = safe_get(raw_msg, 8)
        credit = {
            "score": safe_get(cred_raw, 901),
            "reward_claimed": bool(safe_get(cred_raw, 902)),
            "summary_period": to_str(safe_get(cred_raw, 903))
        }

        # 9: Ban
        ban_raw = safe_get(raw_msg, 9)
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
        logger.exception("Unexpected decoding error")
        raise FFError(ErrorCode.DECODE_ERROR, f"Failed to parse Garena response: {str(e)}")

import time
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Union, List
from core.crypto import aes_decrypt
from core.proto import decode_response
from api.schemas import (
    PlayerData, AccountInfo, ModeRankInfo, StatsInfo, BRStats,
    CSRankedStats, StatLine, SocialInfo, PetInfo, CosmeticsInfo,
    PassInfo, CreditInfo, BanInfo, GuildInfo, GuildLeader, BRRankInfo
)
from config.ranks import get_rank_name
from api.errors import FFError, ErrorCode

logger = logging.getLogger(__name__)

def decode_player_data(raw_encrypted: bytes) -> PlayerData:
    """
    Decrypts, decodes, and maps raw Garena response bytes to a PlayerData model.
    """
    try:
        # Step 1: AES Decrypt
        decrypted_bytes = aes_decrypt(raw_encrypted)

        # Step 2: Protobuf Decode (Strategy B handles recursion)
        raw_msg = decode_response(decrypted_bytes)

        def safe_get(data: Dict[int, Any], field_id: int, default: Any = None) -> Any:
            return data.get(field_id, default)

        def to_str(data: Any) -> Optional[str]:
            if isinstance(data, bytes):
                try:
                    return data.decode('utf-8')
                except:
                    return None
            return str(data) if data is not None else None

        def format_iso(epoch: Optional[int]) -> Optional[str]:
            if not epoch: return None
            return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

        # --- Sub-message Mapping ---

        # 1: Account
        acc_raw = safe_get(raw_msg, 1, {})
        account = AccountInfo(
            uid=to_str(safe_get(acc_raw, 101)),
            nickname=to_str(safe_get(acc_raw, 102)),
            level=safe_get(acc_raw, 103),
            exp=safe_get(acc_raw, 104),
            region=to_str(safe_get(acc_raw, 105)),
            season_id=safe_get(acc_raw, 106),
            preferred_mode=to_str(safe_get(acc_raw, 107)) or "Battle Royale",
            language=to_str(safe_get(acc_raw, 108)) or "English",
            signature=to_str(safe_get(acc_raw, 109)),
            honor_score=safe_get(acc_raw, 110),
            total_likes=safe_get(acc_raw, 111),
            ob_version=to_str(safe_get(acc_raw, 112)),
            created_at_epoch=safe_get(acc_raw, 113),
            created_at=format_iso(safe_get(acc_raw, 113)),
            last_login_epoch=safe_get(acc_raw, 114),
            last_login=format_iso(safe_get(acc_raw, 114)),
            account_type="Normal" if safe_get(acc_raw, 115) == 0 else "Special"
        )

        # 2: Rank
        rank_raw = safe_get(raw_msg, 2, {})
        rank = ModeRankInfo(
            battle_royale=BRRankInfo(
                rank_name=get_rank_name(safe_get(rank_raw, 201)),
                rank_code=safe_get(rank_raw, 201),
                points=safe_get(rank_raw, 202),
                max_rank_name=get_rank_name(safe_get(rank_raw, 203)),
                max_rank_code=safe_get(rank_raw, 203),
                visible=bool(safe_get(rank_raw, 204, True))
            ),
            clash_squad={
                "rank_name": get_rank_name(safe_get(rank_raw, 205)),
                "rank_code": safe_get(rank_raw, 205),
                "points": safe_get(rank_raw, 206),
                "visible": bool(safe_get(rank_raw, 207, True))
            }
        )

        # 3: Stats
        stats_raw = safe_get(raw_msg, 3, {})

        def map_stat_line(d: Dict[int, Any]) -> StatLine:
            m = safe_get(d, 401, 0)
            w = safe_get(d, 402, 0)
            k = safe_get(d, 403, 0)
            de = safe_get(d, 404, 0)
            hs = safe_get(d, 405, 0)
            return StatLine(
                matches=m,
                wins=w,
                win_rate=f"{(w / max(m, 1) * 100):.2f}%",
                kills=k,
                deaths=de,
                kd_ratio=round(k / max(de, 1), 2),
                headshots=hs,
                headshot_rate=f"{(hs / max(k, 1) * 100):.2f}%",
                avg_damage_per_match=round(safe_get(d, 406, 0.0), 2),
                booyahs=w
            )

        br_stats = BRStats(
            solo=map_stat_line(safe_get(stats_raw, 301, {})),
            duo=map_stat_line(safe_get(stats_raw, 302, {})),
            squad=map_stat_line(safe_get(stats_raw, 303, {}))
        )

        cs_raw = safe_get(stats_raw, 304, {})
        cs_matches = safe_get(cs_raw, 401, 0)
        cs_wins = safe_get(cs_raw, 402, 0)
        cs_kills = safe_get(cs_raw, 403, 0)
        cs_stats = CSRankedStats(
            matches=cs_matches,
            wins=cs_wins,
            win_rate=f"{(cs_wins / max(cs_matches, 1) * 100):.2f}%",
            kills=cs_kills,
            kd_ratio=round(cs_kills / max(cs_matches - cs_wins, 1), 2)
        )

        stats = StatsInfo(battle_royale=br_stats, clash_squad={"ranked": cs_stats})

        # 4: Social
        soc_raw = safe_get(raw_msg, 4, {})
        guild_id = to_str(safe_get(soc_raw, 501))
        social = SocialInfo(
            guild=GuildInfo(
                id=guild_id,
                name=to_str(safe_get(soc_raw, 502)),
                level=safe_get(soc_raw, 503),
                member_count=safe_get(soc_raw, 504),
                capacity=safe_get(soc_raw, 505),
                leader=GuildLeader(
                    uid=to_str(safe_get(soc_raw, 506)),
                    nickname=to_str(safe_get(soc_raw, 507)),
                    level=safe_get(soc_raw, 508),
                    rank_name=get_rank_name(safe_get(soc_raw, 509))
                )
            ) if guild_id else None
        )

        # 5: Pet
        pet_raw = safe_get(raw_msg, 5, {})
        p_name = to_str(safe_get(pet_raw, 601))
        pet = PetInfo(
            name=p_name,
            level=safe_get(pet_raw, 602),
            exp=safe_get(pet_raw, 603),
            active_skill=to_str(safe_get(pet_raw, 604)),
            skin_id=safe_get(pet_raw, 605),
            is_selected=bool(safe_get(pet_raw, 606))
        ) if p_name else None

        # 6: Cosmetics
        cos_raw = safe_get(raw_msg, 6, {})

        def to_list(val: Any) -> List[int]:
            if isinstance(val, list): return [int(x) for x in val]
            if val is not None: return [int(val)]
            return []

        cosmetics = CosmeticsInfo(
            avatar_id=safe_get(cos_raw, 701),
            banner_id=safe_get(cos_raw, 702),
            pin_id=safe_get(cos_raw, 703),
            character_id=safe_get(cos_raw, 704),
            equipped_outfit_ids=to_list(safe_get(cos_raw, 705)),
            equipped_weapon_skin_ids=to_list(safe_get(cos_raw, 706))
        )

        # 7: Pass
        pas_raw = safe_get(raw_msg, 7, {})
        pass_info = PassInfo(
            booyah_pass_level=safe_get(pas_raw, 801),
            fire_pass_status=to_str(safe_get(pas_raw, 802)) or "Basic",
            fire_pass_badge_count=safe_get(pas_raw, 803)
        )

        # 8: Credit
        cre_raw = safe_get(raw_msg, 8, {})
        credit = CreditInfo(
            score=safe_get(cre_raw, 901),
            reward_claimed=bool(safe_get(cre_raw, 902)),
            summary_period=to_str(safe_get(cre_raw, 903))
        )

        # 9: Ban
        ban_raw = safe_get(raw_msg, 9, {})
        ban = BanInfo(
            is_banned=bool(safe_get(ban_raw, 1001)),
            ban_period=to_str(safe_get(ban_raw, 1002)),
            ban_type=to_str(safe_get(ban_raw, 1003))
        )

        return PlayerData(
            account=account, rank=rank, stats=stats, social=social,
            pet=pet, cosmetics=cosmetics, pass_info=pass_info,
            credit=credit, ban=ban
        )

    except Exception as e:
        if isinstance(e, FFError): raise
        logger.exception("Failed to decode player data")
        raise FFError(ErrorCode.DECODE_ERROR, f"Decoding failed: {str(e)}")

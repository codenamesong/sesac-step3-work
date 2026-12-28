from dataclasses import dataclass


@dataclass
class IdolContext:
    idol_id: int
    user_id: int
    idol: dict
    nickname: str
    memories: list[str]
    photo_url: str | None = None
    photo_status: str | None = None

import io
import secrets

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from redis.asyncio import Redis

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
TTL_SECONDS = 600


def draw(text: str) -> bytes:
    image = Image.new("RGB", (170, 56), (244, 244, 236))
    canvas = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=34)
    for _ in range(7):
        a = (secrets.randbelow(170), secrets.randbelow(56))
        b = (secrets.randbelow(170), secrets.randbelow(56))
        canvas.line([a, b], fill=(150, 150, 170), width=1)
    for index, char in enumerate(text):
        canvas.text(
            (10 + index * 29, 6 + secrets.randbelow(10)), char, fill=(40, 40, 90), font=font
        )
    image = image.filter(ImageFilter.SMOOTH_MORE)
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


async def issue(redis: Redis) -> str:
    token = secrets.token_urlsafe(12)
    answer = "".join(secrets.choice(ALPHABET) for _ in range(5))
    await redis.set(f"mockgov:captcha:{token}", answer, ex=TTL_SECONDS)
    return token


async def answer_of(redis: Redis, token: str) -> str | None:
    value = await redis.get(f"mockgov:captcha:{token}")
    return str(value) if value is not None else None


async def image_of(redis: Redis, token: str) -> bytes | None:
    answer = await answer_of(redis, token)
    return draw(answer) if answer else None


async def check(redis: Redis, token: str, typed: str) -> bool:
    answer = await answer_of(redis, token)
    if answer is None:
        return False
    await redis.delete(f"mockgov:captcha:{token}")
    return typed.strip().upper() == answer

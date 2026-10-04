from __future__ import annotations

import base64
from io import BytesIO
from typing import Sequence

from PIL import Image, ImageDraw, ImageFont

from .domain import Bar


def render_candles_base64(
    bars: Sequence[Bar], symbol: str, timeframe: str, width: int = 480, height: int = 300
) -> str:
    if len(bars) < 10:
        raise ValueError("at least 10 bars are required to render a chart")
    visible = list(bars[-160:])
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    left, right, top, bottom = 55, width - 15, 35, height - 72
    volume_top, volume_bottom = height - 60, height - 24

    low = min(item.low for item in visible)
    high = max(item.high for item in visible)
    price_span = max(high - low, max(abs(high), 1.0) * 1e-8)
    volume_high = max(item.tick_volume for item in visible) or 1.0

    def y_price(value: float) -> float:
        return bottom - (value - low) / price_span * (bottom - top)

    for step in range(6):
        y = top + (bottom - top) * step / 5
        price = high - price_span * step / 5
        draw.line((left, y, right, y), fill=(225, 229, 233), width=1)
        draw.text((4, y - 6), f"{price:.6g}", fill=(55, 65, 75), font=font)

    candle_width = max(2.0, (right - left) / len(visible) * 0.65)
    step_width = (right - left) / len(visible)
    for index, bar in enumerate(visible):
        x = left + (index + 0.5) * step_width
        rising = bar.close >= bar.open
        color = (23, 135, 84) if rising else (196, 55, 65)
        draw.line((x, y_price(bar.high), x, y_price(bar.low)), fill=color, width=1)
        body_top = y_price(max(bar.open, bar.close))
        body_bottom = y_price(min(bar.open, bar.close))
        if body_bottom - body_top < 1:
            body_bottom = body_top + 1
        draw.rectangle(
            (x - candle_width / 2, body_top, x + candle_width / 2, body_bottom),
            fill=color,
            outline=color,
        )
        volume_y = volume_bottom - bar.tick_volume / volume_high * (
            volume_bottom - volume_top
        )
        draw.rectangle(
            (x - candle_width / 2, volume_y, x + candle_width / 2, volume_bottom),
            fill=(*color,)[0:3],
        )

    draw.rectangle((left, top, right, bottom), outline=(90, 98, 105), width=1)
    draw.line((left, volume_bottom, right, volume_bottom), fill=(90, 98, 105), width=1)
    first = visible[0].time.strftime("%Y-%m-%d %H:%M")
    last = visible[-1].time.strftime("%Y-%m-%d %H:%M UTC")
    title = f"{symbol} {timeframe} | {len(visible)} closed bars | {first} to {last}"
    draw.text((left, 16), title, fill=(25, 30, 35), font=font)
    draw.text((left, height - 20), "Tick volume", fill=(55, 65, 75), font=font)

    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return base64.b64encode(output.getvalue()).decode("ascii")

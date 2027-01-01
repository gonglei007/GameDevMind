"""在内存中核对颜色与采样，不依赖图形或声音设备。"""
import io
import struct
import wave


def over(rgb, alpha, background, *, premultiplied):
    """线性浮点颜色，背景完全不透明。"""
    if len(rgb) != 3 or len(background) != 3 or type(premultiplied) is not bool:
        raise ValueError("invalid format")
    if not all(0 <= c <= 1 for c in (*rgb, *background, alpha)):
        raise ValueError("expected normalized channels")
    if premultiplied and max(rgb) > alpha:
        raise ValueError("invalid premultiplied color")
    return tuple((s if premultiplied else s * alpha) + d * (1-alpha)
                 for s, d in zip(rgb, background))


def mix(a, b, divisor=1):
    """同长单声道 16 位 PCM。先累加再调增益，超界时饱和。"""
    if not a or len(a) != len(b) or type(divisor) is not int or divisor < 1:
        raise ValueError("invalid tracks or gain")
    samples = []
    clipped = 0
    for x, y in zip(a, b):
        if any(type(v) is not int or not -32768 <= v <= 32767 for v in (x, y)):
            raise ValueError("not signed PCM16")
        raw = round((x+y) / divisor)
        value = min(32767, max(-32768, raw))
        clipped += int(raw != value)
        samples.append(value)
    return samples, clipped


def wav_roundtrip(samples):
    stream = io.BytesIO()
    fmt = f"<{len(samples)}h"
    with wave.open(stream, "wb") as out:
        out.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        out.writeframes(struct.pack(fmt, *samples))
    stream.seek(0)
    with wave.open(stream, "rb") as src:
        return src.getframerate(), list(struct.unpack(fmt, src.readframes(src.getnframes())))

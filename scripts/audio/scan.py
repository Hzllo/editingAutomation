"""生成原创双音，目标 WAV 必须是新文件。"""
import io
import math
from pathlib import Path
import struct
import sys
import wave


def tone(hz=880, gain=0.24):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((1, 2, 48000, 0, "NONE", ""))
        for freq in (hz, hz * 1.5):
            def sample(i):
                t = i / 48000
                envelope = min(1, t / .005, (.105 - t) / .04)
                return int(32767 * gain * envelope * math.sin(math.tau * freq * t))
            w.writeframes(struct.pack("<5040h", *map(sample, range(5040))) + bytes(1440))
    return buf.getvalue()


if __name__ == "__main__":
    with Path(sys.argv[1]).open("xb") as f:
        f.write(tone())

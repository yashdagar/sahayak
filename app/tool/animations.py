import json
import sys
from pathlib import Path

from lottie_kit import rounded
from scene_form import form_fill
from scenes import (
    call_cut,
    connecting,
    language_bubbles,
    offline,
    otp_arrive,
    sound_waves,
    splash_pulse,
    success_tick,
    thinking_dots,
)

ANIMATIONS = {
    "splash_pulse": splash_pulse,
    "language_bubbles": language_bubbles,
    "thinking_dots": thinking_dots,
    "success_tick": success_tick,
    "connecting": connecting,
    "offline": offline,
    "sound_waves": sound_waves,
    "call_cut": call_cut,
    "otp_arrive": otp_arrive,
    "form_fill": form_fill,
}


def main(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, build in ANIMATIONS.items():
        data = json.dumps(rounded(build()), separators=(",", ":"))
        (out_dir / f"{name}.json").write_text(data + "\n")
        print(f"{name}.json {len(data) / 1024:.1f} KB")


if __name__ == "__main__":
    default = Path(__file__).resolve().parent.parent / "assets" / "animations"
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else default)

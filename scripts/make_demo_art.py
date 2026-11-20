import argparse
from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    art = np.zeros((768, 768, 4), dtype=np.uint8)
    ivory = (238, 245, 250, 255)
    amber = (60, 170, 255, 255)
    for radius in [160, 130, 100]:
        cv2.circle(art, (384, 250), radius, ivory, 14, cv2.LINE_AA)
    cv2.line(art, (264, 370), (504, 130), amber, 26, cv2.LINE_AA)
    cv2.putText(art, "MAKE IT", (106, 515), cv2.FONT_HERSHEY_DUPLEX, 2.9, ivory, 8, cv2.LINE_AA)
    cv2.putText(art, "MOVE.", (164, 625), cv2.FONT_HERSHEY_DUPLEX, 3.1, amber, 8, cv2.LINE_AA)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(args.output), art):
        raise OSError(f"Could not write artwork: {args.output}")


if __name__ == "__main__":
    main()

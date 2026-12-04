"""Print head yaw values from two photos to calibrate YAW_SIGN by hand."""

import argparse

from src.services.face_encoder import get_encoder
from src.utils.images import to_rgb_array


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect yaw angles on two photos.")
    parser.add_argument("neutral", help="Path to neutral front-facing photo")
    parser.add_argument("turned", help="Path to photo with head turned left or right")
    args = parser.parse_args()

    encoder = get_encoder()
    f1 = encoder.detect(to_rgb_array(args.neutral))
    f2 = encoder.detect(to_rgb_array(args.turned))
    y1 = f1[0].yaw if f1 else None
    y2 = f2[0].yaw if f2 else None
    print(f"neutral yaw: {y1}")
    print(f"turned  yaw: {y2}")
    if y1 is not None and y2 is not None:
        print(f"delta (turned - neutral): {y2 - y1:.2f}")


if __name__ == "__main__":
    main()

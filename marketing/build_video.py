"""CLI entry for the Audelle promo renderer. See vidlib.py for the implementation."""
import sys
import vidlib as v

if __name__ == "__main__":
    v.save_timeline()
    args = sys.argv[1:]
    if "--preview" in args:
        v.preview()
    elif "--frame" in args:
        i = args.index("--frame")
        v.frame_at(int(args[i + 1]), float(args[i + 2]))
    elif "--render" in args:
        v.render_video()

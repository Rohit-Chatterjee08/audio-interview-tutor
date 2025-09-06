import argparse

from .video3d import convert_video_to_3d


def build_parser() -> argparse.ArgumentParser:
	p = argparse.ArgumentParser(description="2D to 3D video converter (MiDaS-based)")
	p.add_argument("--input", required=True, help="Path to input video")
	p.add_argument("--output", required=True, help="Path to output video")
	p.add_argument("--mode", choices=["sbs", "tb", "anaglyph"], default="sbs", help="Output 3D format")
	p.add_argument("--model", default="dpt_large", help="MiDaS model type (e.g., dpt_large, dpt_hybrid, midas_v21_small)")
	p.add_argument("--baseline", type=float, default=0.03, help="Stereo baseline ratio (fraction of width)")
	p.add_argument("--focus-plane", type=float, default=0.5, help="Disparity value for zero parallax (0..1)")
	p.add_argument("--width", type=int, default=None, help="Processing width (optional)")
	p.add_argument("--height", type=int, default=None, help="Processing height (optional)")
	p.add_argument("--device", default=None, help="torch device (cuda|cpu), default auto")
	p.add_argument("--half", action="store_true", help="Use half precision on CUDA")
	p.add_argument("--fps", type=float, default=None, help="Output FPS, defaults to input FPS")
	p.add_argument("--max-frames", type=int, default=None, help="Process only first N frames (debug)")
	return p


def main() -> None:
	args = build_parser().parse_args()
	convert_video_to_3d(
		input_path=args.input,
		output_path=args.output,
		output_mode=args.mode,
		model_type=args.model,
		baseline=args.baseline,
		focus_plane=args.focus_plane,
		width=args.width,
		height=args.height,
		device=args.device,
		use_half=args.half,
		fps=args.fps,
		max_frames=args.max_frames,
	)


if __name__ == "__main__":
	main()

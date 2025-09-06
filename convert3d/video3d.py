import os
import typing as t

import cv2
import numpy as np
from tqdm import tqdm

from .depth import DepthEstimator
from .stereo import StereoParams, synthesize_stereo


def _open_writer(path: str, width: int, height: int, fps: float) -> cv2.VideoWriter:
	fourcc = cv2.VideoWriter_fourcc(*"mp4v")
	writer = cv2.VideoWriter(path, fourcc, fps, (width, height))
	if writer is None or not writer.isOpened():
		# Fallback to MJPG in AVI
		alt_path = os.path.splitext(path)[0] + ".avi"
		fourcc = cv2.VideoWriter_fourcc(*"MJPG")
		writer = cv2.VideoWriter(alt_path, fourcc, fps, (width, height))
		if writer is None or not writer.isOpened():
			raise RuntimeError("Failed to open video writer for output")
		return writer
	return writer


def convert_video_to_3d(
	input_path: str,
	output_path: str,
	*,
	output_mode: str = "sbs",
	model_type: str = "dpt_large",
	baseline: float = 0.03,
	focus_plane: float = 0.5,
	width: t.Optional[int] = None,
	height: t.Optional[int] = None,
	device: t.Optional[str] = None,
	use_half: t.Optional[bool] = None,
	fps: t.Optional[float] = None,
	max_frames: t.Optional[int] = None,
) -> None:
	cap = cv2.VideoCapture(input_path)
	if not cap.isOpened():
		raise FileNotFoundError(f"Cannot open input video: {input_path}")

	in_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
	in_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
	in_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
	total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or None

	proc_w = width or in_w
	proc_h = height or in_h

	params = StereoParams(baseline_ratio=baseline, focus_plane=focus_plane, output_mode=output_mode)
	depth = DepthEstimator(model_type=model_type, device=device, use_half=use_half)

	if output_mode.lower() == "sbs":
		out_w, out_h = proc_w * 2, proc_h
	elif output_mode.lower() == "tb":
		out_w, out_h = proc_w, proc_h * 2
	elif output_mode.lower() == "anaglyph":
		out_w, out_h = proc_w, proc_h
	else:
		raise ValueError("output_mode must be one of: sbs, tb, anaglyph")

	writer = _open_writer(output_path, out_w, out_h, fps or in_fps)

	pbar_total = min(total_frames, max_frames) if (total_frames and max_frames) else (max_frames or total_frames)
	pbar = tqdm(total=pbar_total, desc="Converting", unit="frame")
	written = 0

	try:
		while True:
			ret, frame_bgr = cap.read()
			if not ret:
				break
			if width or height:
				frame_bgr = cv2.resize(frame_bgr, (proc_w, proc_h), interpolation=cv2.INTER_AREA)

			disparity01 = depth.estimate_disparity(frame_bgr)
			stereo_frame = synthesize_stereo(frame_bgr, disparity01, params)

			writer.write(stereo_frame)
			written += 1
			pbar.update(1)

			if max_frames is not None and written >= max_frames:
				break
	finally:
		pbar.close()
		cap.release()
		writer.release()

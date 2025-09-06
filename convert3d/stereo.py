from dataclasses import dataclass
import typing as t

import cv2
import numpy as np


@dataclass
class StereoParams:
	baseline_ratio: float = 0.03  # fraction of frame width
	focus_plane: float = 0.5      # disparity value where shift is zero (0..1)
	output_mode: str = "sbs"      # sbs | tb | anaglyph


def _compute_shift_pixels(disparity: np.ndarray, width: int, baseline_ratio: float, focus_plane: float) -> np.ndarray:
	baseline_pixels = baseline_ratio * float(width)
	shift = (disparity - float(focus_plane)) * float(baseline_pixels)
	return shift.astype(np.float32)


def _warp_horizontal(frame: np.ndarray, shift_map: np.ndarray, sign: int) -> np.ndarray:
	"""Warp an image horizontally according to shift_map and sign.

	Args:
		frame: HxWx3 BGR uint8
		shift_map: HxW float32 shift in pixels (positive means move right)
		sign: +1 for right eye, -1 for left eye
	"""
	h, w = frame.shape[:2]
	x_coords = np.tile(np.arange(w, dtype=np.float32), (h, 1))
	y_coords = np.tile(np.arange(h, dtype=np.float32).reshape(-1, 1), (1, w))

	map_x = x_coords + (sign * shift_map)
	map_y = y_coords

	# Clamp to valid range
	np.clip(map_x, 0.0, float(w - 1), out=map_x)

	warped = cv2.remap(
		frame,
		map_x,
		map_y,
		interpolation=cv2.INTER_LINEAR,
		borderMode=cv2.BORDER_REPLICATE,
	)
	return warped


def synthesize_stereo(
	frame_bgr: np.ndarray,
	disparity01: np.ndarray,
	params: StereoParams,
) -> np.ndarray:
	"""Create a stereo composite from a frame and a disparity map.

	Returns an image according to params.output_mode:
	- "sbs": concatenated horizontally [left | right]
	- "tb": concatenated vertically [top=left; bottom=right]
	- "anaglyph": red channel from left, green-blue from right
	"""
	h, w = frame_bgr.shape[:2]
	shift_map = _compute_shift_pixels(disparity01, w, params.baseline_ratio, params.focus_plane)

	left = _warp_horizontal(frame_bgr, shift_map, sign=-1)
	right = _warp_horizontal(frame_bgr, shift_map, sign=+1)

	mode = params.output_mode.lower()
	if mode == "sbs":
		return np.concatenate([left, right], axis=1)
	elif mode == "tb":
		return np.concatenate([left, right], axis=0)
	elif mode == "anaglyph":
		anaglyph = np.empty_like(frame_bgr)
		# BGR: put left into R, right into G and B
		anaglyph[:, :, 0] = right[:, :, 0]  # B
		anaglyph[:, :, 1] = right[:, :, 1]  # G
		anaglyph[:, :, 2] = left[:, :, 2]   # R
		return anaglyph
	else:
		raise ValueError(f"Unknown output_mode: {params.output_mode}")

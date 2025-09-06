import typing as t

import cv2
import numpy as np
import torch


class DepthEstimator:
	"""MiDaS-based depth estimator wrapper.

	Loads a MiDaS model via torch.hub and provides an API to estimate
	normalized inverse depth (disparity-like) maps in [0, 1].
	"""

	def __init__(
		self,
		model_type: str = "dpt_large",
		device: t.Optional[str] = None,
		use_half: t.Optional[bool] = None,
	):
		if device is None:
			device = "cuda" if torch.cuda.is_available() else "cpu"
		self.device = torch.device(device)

		# If use_half unspecified, enable for CUDA by default
		if use_half is None:
			use_half = self.device.type == "cuda"
		self.use_half = bool(use_half)

		# Load MiDaS model and transforms
		self.model_type = model_type
		self.model = torch.hub.load("intel-isl/MiDaS", model_type)
		self.model.to(self.device)
		self.model.eval()

		midas_transforms = torch.hub.load("intel-isl/MiDaS", "transforms")
		if model_type.lower().startswith("dpt") or model_type.lower().startswith("beit"):
			self.transform = midas_transforms.dpt_transform
		else:
			self.transform = midas_transforms.small_transform

		if self.use_half and self.device.type == "cuda":
			self.model = self.model.half()

	@torch.inference_mode()
	def estimate_disparity(self, frame_bgr: np.ndarray) -> np.ndarray:
		"""Estimate normalized inverse depth (disparity-like) in [0, 1].

		Parameters
		----------
		frame_bgr: np.ndarray
			Input image in BGR (OpenCV) with shape (H, W, 3), dtype uint8.

		Returns
		-------
		np.ndarray
			Disparity map in [0, 1], float32, same HxW as input.
		"""
		assert frame_bgr.ndim == 3 and frame_bgr.shape[2] == 3, "Expect HxWx3 BGR frame"
		# MiDaS expects RGB
		frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
		input_tensor = self.transform(frame_rgb)
		if self.use_half and self.device.type == "cuda":
			input_tensor = input_tensor.half()
		input_tensor = input_tensor.to(self.device)

		prediction = self.model(input_tensor)
		# Some models return 1xHxW, others Nx1xHxW. Squeeze safely.
		prediction = torch.nn.functional.interpolate(
			prediction.unsqueeze(1) if prediction.ndim == 3 else prediction,
			size=frame_bgr.shape[:2],
			mode="bicubic",
			align_corners=False,
		).squeeze()

		depth = prediction.detach().float().cpu().numpy()
		# Convert to normalized inverse depth (disparity-like). MiDaS produces relative depth;
		# normalize to [0, 1] and invert so nearer objects have larger values.
		depth_min = np.percentile(depth, 2.0)
		depth_max = np.percentile(depth, 98.0)
		depth = np.clip(depth, depth_min, depth_max)
		depth_norm = (depth - depth_min) / max(1e-6, (depth_max - depth_min))
		disparity = 1.0 - depth_norm
		return disparity.astype(np.float32)

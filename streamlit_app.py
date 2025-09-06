import os
import tempfile

import streamlit as st

from convert3d.video3d import convert_video_to_3d

st.set_page_config(page_title="2D to 3D Video Converter", layout="centered")

st.title("2D → 3D Video Converter")

uploaded = st.file_uploader("Upload a short video", type=["mp4", "avi", "mov", "mkv"])  # noqa: E501
input_path = st.text_input("Or path to input video", "")

col1, col2 = st.columns(2)
with col1:
	mode = st.selectbox("Output mode", ["sbs", "tb", "anaglyph"], index=0)
	baseline = st.slider("Baseline (fraction of width)", 0.0, 0.08, 0.03, 0.005)
	focus_plane = st.slider("Focus plane (0..1)", 0.0, 1.0, 0.5, 0.01)
with col2:
	model = st.selectbox("MiDaS model", ["dpt_large", "dpt_hybrid", "midas_v21_small"], index=0)
	width = st.number_input("Processing width (optional)", min_value=0, step=16)
	height = st.number_input("Processing height (optional)", min_value=0, step=16)

run = st.button("Convert")

if run:
	if uploaded is None and not input_path:
		st.error("Provide an input file or path")
		st.stop()

	# Prepare input file
	tmp_in = None
	if uploaded is not None:
		fd, tmp_in = tempfile.mkstemp(suffix=".mp4")
		with os.fdopen(fd, "wb") as f:
			f.write(uploaded.read())
		in_path = tmp_in
	else:
		in_path = input_path

	# Prepare output path
	fd, out_path = tempfile.mkstemp(suffix=".mp4")
	os.close(fd)

	st.info("Starting conversion. This may take a while...")
	try:
		convert_video_to_3d(
			input_path=in_path,
			output_path=out_path,
			output_mode=mode,
			model_type=model,
			baseline=float(baseline),
			focus_plane=float(focus_plane),
			width=int(width) if width else None,
			height=int(height) if height else None,
		)
		st.success("Done!")
		st.video(out_path)
		st.download_button("Download", data=open(out_path, "rb").read(), file_name=os.path.basename(out_path))
	finally:
		if tmp_in and os.path.exists(tmp_in):
			os.remove(tmp_in)

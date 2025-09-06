### 2D to 3D Video Converter (Depth-based)

This app converts a standard 2D video into a 3D video using monocular depth estimation (MiDaS) to synthesize stereo views.

- Depth estimation: MiDaS (DPT / small models via `intel-isl/MiDaS`)
- Output formats: side-by-side (SBS), top-bottom (TB), and anaglyph
- Runs on CPU or GPU (CUDA if available)

#### Quickstart (CLI)

```bash
# From the workspace root
pip install -r requirements.txt
python -m convert3d.cli \
  --input /path/to/input.mp4 \
  --output /path/to/output_sbs.mp4 \
  --mode sbs \
  --model dpt_large \
  --baseline 0.03 \
  --focus-plane 0.5
```

- `--mode`: `sbs` | `tb` | `anaglyph`
- `--baseline`: relative stereo baseline (fraction of frame width). Typical 0.02–0.06
- `--focus-plane`: [0..1], depth at which there is zero parallax (approx mid-depth)
- Optional: `--width`, `--height` to resize processing resolution (speed/quality trade-off)

#### Streamlit UI (optional)

```bash
streamlit run streamlit_app.py
```

Upload a short video (or provide a path), choose parameters, and download the processed 3D video.

#### Notes

- Depth is relative; results vary by scene. Tune `baseline` and `focus-plane`.
- For VR headsets, prefer SBS with appropriate aspect handling in your player.
- Performance depends heavily on model and resolution. `midas_v21_small` is fastest.

#### License

This project uses MiDaS models from Intel ISL (`intel-isl/MiDaS`), subject to their respective licenses.

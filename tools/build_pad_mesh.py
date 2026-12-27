"""Gövde ağını üretip dsstudio/ui/pad3d/body_data.py dosyasına yazar.

Yalnızca geliştirirken, ölçüler değişince çalıştırılır:
    pip install numpy scikit-image
    python tools/build_pad_mesh.py"""
import base64
import struct
import sys
import textwrap
import zlib
from pathlib import Path

import numpy as np
from skimage.measure import marching_cubes

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dsstudio" / "ui" / "pad3d"))
import shape as S  # noqa: E402

STEP = 3.2
SCALE = 64.0    # int16 nicemleme

xs = np.arange(-300, 300 + STEP, STEP)
vs = np.arange(70, 500 + STEP, STEP)
zs = np.arange(-135, 70 + STEP, STEP)
X, V = np.meshgrid(xs, vs, indexing="ij")

# siluete işaretli uzaklık (içeride pozitif)
best = np.full(X.shape, 1e18)
inside = np.zeros(X.shape, bool)
pts = S.OUTLINE
for (xi, vi), (xj, vj) in zip(pts, pts[-1:] + pts[:-1]):
    dx, dv = xj - xi, vj - vi
    ll = dx * dx + dv * dv or 1.0
    t = np.clip(((X - xi) * dx + (V - vi) * dv) / ll, 0, 1)
    best = np.minimum(best, (X - xi - t * dx) ** 2 + (V - vi - t * dv) ** 2)
    if dv:
        inside ^= ((vi > V) != (vj > V)) & (X < xi + (V - vi) * dx / dv)
dist = np.where(inside, 1, -1) * np.sqrt(best)

T = np.vectorize(S.half_thickness)(X, V)
ZC = np.vectorize(S.z_center)(V)
R = np.minimum(S.ROUND, T)
qx = (-dist + R)[..., None]
qy = np.abs(zs[None, None, :] - ZC[..., None]) - (T - R)[..., None]
field = (np.minimum(np.maximum(qx, qy), 0) + np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
         - R[..., None])

verts, faces, normals, _ = marching_cubes(field, 0.0, spacing=(STEP, STEP, STEP))
x = verts[:, 0] + xs[0]
y = S.V0 - (verts[:, 1] + vs[0])
z = verts[:, 2] + zs[0]
pos = np.stack([x, y, z], 1)
# normaller: alan artışı yönünde (dışarı); v ekseni ters çevrilir
grad = np.stack(np.gradient(field, STEP), -1)
idx = np.clip(np.rint(verts / STEP).astype(int), 0, np.array(field.shape) - 1)
nrm = grad[idx[:, 0], idx[:, 1], idx[:, 2]] * np.array([1, -1, 1])
nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9

blob = struct.pack("<II", len(pos), len(faces))
blob += np.rint(pos * SCALE).astype("<i2").tobytes()
blob += np.rint(nrm * 127).astype("i1").tobytes()
blob += faces.astype("<u2" if len(pos) < 65536 else "<u4").tobytes()
text = base64.b85encode(zlib.compress(blob, 9)).decode()
out = ROOT / "dsstudio" / "ui" / "pad3d" / "body_data.py"
out.write_text('"""tools/build_pad_mesh.py tarafından üretildi; elle düzenleme."""\n'
               f"SCALE = {SCALE}\nDATA = (\n"
               + "".join(f"    {line!r}\n" for line in textwrap.wrap(text, 100, break_on_hyphens=False))
               + ")\n", encoding="utf-8")
print(len(pos), "köşe,", len(faces), "üçgen,", out.stat().st_size // 1024, "KB")

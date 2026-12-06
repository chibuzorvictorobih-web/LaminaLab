"""Linear classical laminate theory in N, mm and MPa."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Material:
    e1: float
    e2: float
    g12: float
    nu12: float
    xt: float
    xc: float
    yt: float
    yc: float
    shear: float

    def stiffness(self):
        positive = (self.e1, self.e2, self.g12, self.xt, self.xc,
                    self.yt, self.yc, self.shear)
        if not np.all(np.isfinite((*positive, self.nu12))) or min(positive) <= 0:
            raise ValueError("Moduli and strength magnitudes must be finite and positive.")
        denominator = 1 - self.nu12**2 * self.e2 / self.e1
        if denominator <= 0:
            raise ValueError("The elastic constants violate 1 − ν₁₂ν₂₁ > 0.")
        return np.array([
            [self.e1 / denominator, self.nu12 * self.e2 / denominator, 0],
            [self.nu12 * self.e2 / denominator, self.e2 / denominator, 0],
            [0, 0, self.g12],
        ])


MATERIALS = {
    "Carbon / epoxy": Material(135000, 10000, 5000, 0.30, 1500, 1200, 45, 200, 75),
    "Glass / epoxy": Material(45000, 12000, 4500, 0.28, 1000, 600, 35, 120, 60),
    "Aramid / epoxy": Material(76000, 5500, 2300, 0.34, 1250, 250, 30, 110, 45),
}


def analyze(material, angles, thicknesses, loads):
    """Solve for strains, curvatures and local stresses at both faces of each ply."""
    angles = np.asarray(angles, dtype=float)
    thicknesses = np.asarray(thicknesses, dtype=float)
    loads = np.asarray(loads, dtype=float)
    if angles.ndim != 1 or not angles.size or angles.shape != thicknesses.shape:
        raise ValueError("Supply one angle and thickness for each ply.")
    if not np.all(np.isfinite(angles)) or np.any(np.abs(angles) > 360):
        raise ValueError("Ply angles must be finite and between −360° and 360°.")
    if not np.all(np.isfinite(thicknesses)) or np.any(thicknesses <= 0):
        raise ValueError("Ply thicknesses must be finite and positive.")
    if loads.shape != (6,) or not np.all(np.isfinite(loads)):
        raise ValueError("Supply six finite load resultants.")

    q = material.stiffness()
    height = thicknesses.sum()
    boundaries = np.r_[0.0, thicknesses.cumsum()] - height / 2
    a, b, d = np.zeros((3, 3, 3))
    transforms = []
    for angle, bottom, top in zip(angles, boundaries[:-1], boundaries[1:]):
        m, n = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
        transform = np.array([
            [m*m, n*n, m*n],
            [n*n, m*m, -m*n],
            [-2*m*n, 2*m*n, m*m-n*n],
        ])
        transforms.append(transform)
        qbar = transform.T @ q @ transform
        a += qbar * (top - bottom)
        b += qbar * (top**2 - bottom**2) / 2
        d += qbar * (top**3 - bottom**3) / 3

    abd = np.block([[a, b], [b, d]])
    # Scale curvature and moment by total thickness to improve conditioning.
    scale = np.array([1, 1, 1, 1/height, 1/height, 1/height])
    scaled_abd = scale[:, None] * abd * scale[None, :]
    if not np.all(np.isfinite(scaled_abd)) or np.linalg.cond(scaled_abd) > 1e12:
        raise ValueError("The laminate stiffness is ill-conditioned. Check the inputs.")
    response = scale * np.linalg.solve(scaled_abd, scale * loads)

    rows = []
    for i, transform in enumerate(transforms):
        for face, z in zip(("Bottom", "Top"), boundaries[i:i+2]):
            local = transform @ (response[:3] + z * response[3:])
            s1, s2, t12 = q @ local
            ratios = np.abs([s1, s2, t12]) / [
                material.xt if s1 >= 0 else material.xc,
                material.yt if s2 >= 0 else material.yc,
                material.shear,
            ]
            mode = (
                "Fiber tension" if s1 >= 0 else "Fiber compression",
                "Transverse tension" if s2 >= 0 else "Transverse compression",
                "In-plane shear",
            )[int(np.argmax(ratios))]
            rows.append({
                "Ply": i + 1, "Angle (°)": float(angles[i]), "Face": face,
                "z (mm)": float(z), "σ₁ (MPa)": float(s1), "σ₂ (MPa)": float(s2),
                "τ₁₂ (MPa)": float(t12), "Utilization": float(max(ratios)),
                "Governing mode": mode if max(ratios) > 0 else "—",
            })
    compliance = np.linalg.solve(scaled_abd, np.eye(6))
    ex, ey, gxy = 1 / (height * np.diag(compliance)[:3])
    return {
        "A": a, "B": b, "D": d, "height": height, "response": response,
        "rows": rows, "critical": max(rows, key=lambda row: row["Utilization"]),
        "moduli": np.array([ex, ey, gxy]) / 1000,
        "boundaries": boundaries, "angles": angles,
    }

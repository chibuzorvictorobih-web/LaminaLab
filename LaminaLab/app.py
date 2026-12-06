import json
from dataclasses import asdict, replace

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from laminate import MATERIALS, analyze


LAYUPS = {
    "Quasi-isotropic [0/+45/−45/90]s": [0, 45, -45, 90, 90, -45, 45, 0],
    "Cross-ply [0/90]s": [0, 90, 90, 0],
    "Angle-ply [+45/−45]s": [45, -45, -45, 45],
    "Unsymmetric [0/90]": [0, 90],
    "Unidirectional [0]": [0],
    "Custom stack": None,
}
COLORS = ["#007566", "#bf642c", "#435da8"]
LOADS = ("Nx", "Ny", "Nxy", "Mx", "My", "Mxy")
STRESSES = ("σ₁ (MPa)", "σ₂ (MPa)", "τ₁₂ (MPa)")


def parse_stack(text):
    return [float(value.strip()) for value in text.split(",")]


def stress_plot(rows):
    fig = go.Figure()
    for component, color in zip(STRESSES, COLORS):
        fig.add_scatter(
            x=[row[component] for row in rows], y=[row["z (mm)"] for row in rows],
            customdata=[[row["Ply"], row["Face"]] for row in rows],
            name=component, mode="lines+markers", line={"color": color},
            hovertemplate="Ply %{customdata[0]} · %{customdata[1]}<br>"
                          "%{x:.3f} MPa at z = %{y:.3f} mm",
        )
    fig.update_layout(
        xaxis_title="Local stress (MPa)", yaxis_title="Through-thickness position z (mm)",
        legend={"orientation": "h"}, height=380, margin={"l": 5, "r": 10, "t": 15, "b": 5},
    )
    return fig


def stack_plot(result):
    fig = go.Figure()
    angles = result["angles"]
    edges = result["boundaries"]
    palette = ["#007566", "#4965a0", "#b8663b", "#76578b", "#566b37"]
    colors = {angle: palette[i % len(palette)] for i, angle in enumerate(dict.fromkeys(angles))}
    fig.add_bar(
        x=["Layup"] * len(angles), y=np.diff(edges), base=edges[:-1], width=0.85,
        marker={"color": [colors[a] for a in angles], "line": {"width": 1, "color": "white"}},
        text=[f"{a:g}°" for a in angles], textposition="inside", insidetextanchor="middle",
        customdata=[[i + 1, a, t] for i, (a, t) in enumerate(zip(angles, np.diff(edges)))],
        hovertemplate="Ply %{customdata[0]} · %{customdata[1]}°<br>"
                      "Thickness %{customdata[2]:.3f} mm<extra></extra>",
    )
    fig.update_layout(
        xaxis={"visible": False}, yaxis_title="z (mm)", height=380,
        margin={"l": 5, "r": 10, "t": 15, "b": 5}, showlegend=False,
    )
    return fig


st.set_page_config(page_title="LaminaLab", page_icon="◈", layout="wide")
st.title("LaminaLab")
st.markdown("Analyze how fiber orientation and stacking sequence affect composite laminate stiffness and ply stresses.")

with st.sidebar:
    st.header("Analysis setup")
    material_name = st.selectbox("Material", list(MATERIALS))
    base = MATERIALS[material_name]
    st.caption("Presets use illustrative unidirectional properties. All plies share one material.")
    layup_name = st.selectbox("Layup", list(LAYUPS))
    st.caption("Each ply runs from the bottom surface toward the top. Angles are measured from +x to material axis 1.")
    with st.form("analysis"):
        if LAYUPS[layup_name] is None:
            angle_text = st.text_input("Ply angles (°), comma separated", "0, 45, -45, 90")
        thickness = st.number_input("Default ply thickness (mm)", 0.001, 100.0, 0.125, format="%.3f")
        thickness_text = st.text_input("Individual thicknesses (mm)", placeholder="Optional, one per ply")
        with st.expander("Material properties"):
            custom = st.checkbox("Use the values below")
            e1 = st.number_input("E₁ (GPa)", value=base.e1 / 1000, min_value=0.001, key=f"{material_name}_e1")
            e2 = st.number_input("E₂ (GPa)", value=base.e2 / 1000, min_value=0.001, key=f"{material_name}_e2")
            g12 = st.number_input("G₁₂ (GPa)", value=base.g12 / 1000, min_value=0.001, key=f"{material_name}_g")
            nu = st.number_input("ν₁₂", value=base.nu12, format="%.4f", key=f"{material_name}_nu")
            strengths = {}
            for field, label in zip(("xt", "xc", "yt", "yc", "shear"), ("X tension", "X compression", "Y tension", "Y compression", "Shear")):
                strengths[field] = st.number_input(f"{label} (MPa)", min_value=0.001, value=float(getattr(base, field)), key=f"{material_name}_{field}")
        st.markdown("**Load resultants**")
        loads = []
        for start in (0, 3):
            for offset, column in enumerate(st.columns(3)):
                i = start + offset
                units = "N/mm" if start == 0 else "N"
                loads.append(column.number_input(f"{LOADS[i]} ({units})", value=100.0 if i == 0 else 0.0, format="%.3f"))
        submitted = st.form_submit_button("Calculate laminate", type="primary", width="stretch")
    st.caption("Select Calculate laminate to apply your inputs.")

if submitted or "analysis_result" not in st.session_state:
    try:
        angles = LAYUPS[layup_name]
        if angles is None:
            angles = parse_stack(angle_text)
        if len(angles) > 64:
            raise ValueError("Use at most 64 plies.")
        thicknesses = parse_stack(thickness_text) if thickness_text.strip() else [thickness] * len(angles)
        material = replace(base, e1=e1*1000, e2=e2*1000, g12=g12*1000, nu12=nu, **strengths) if custom else base
        solved = analyze(material, angles, thicknesses, loads)
        st.session_state.analysis_result = solved, {
            "material": "Custom" if custom else material_name,
            "material_properties_N_mm_MPa": asdict(material),
            "layup": layup_name, "angles_deg_bottom_to_top": angles,
            "thicknesses_mm": thicknesses, "loads_N_per_mm_and_N": dict(zip(LOADS, loads)),
        }
    except (ValueError, np.linalg.LinAlgError) as error:
        st.error(f"Calculation failed. {error}")
        st.stop()

result, case = st.session_state.analysis_result
critical = result["critical"]
ratio = critical["Utilization"]
st.caption(f"Calculated case · {case['material']} · {case['layup']} · {len(result['angles'])} plies")
for column, label, value in zip(
    st.columns(4),
    ("Thickness", "Effective Eₓ", "Peak utilization", "First-ply load factor"),
    (f"{result['height']:.3g} mm", f"{result['moduli'][0]:.3g} GPa",
     f"{ratio:.1%}", f"{1/ratio:.3g}×" if ratio > 0 else "—"),
):
    column.metric(label, value)

overview, matrices, method = st.tabs(["Ply response", "Stiffness and deformation", "Model and assumptions"])
with overview:
    if ratio >= 1:
        st.warning("The applied load reaches or exceeds the first-ply maximum-stress limit.")
    if ratio > 0:
        st.markdown(f"**Critical ply {critical['Ply']}** · {critical['Face'].lower()} face · {critical['Governing mode']}")
    else:
        st.markdown("**Zero applied load.** All calculated ply stresses are zero.")
    stack, chart = st.columns([1, 3])
    with stack:
        st.markdown("**Stacking sequence**")
        st.plotly_chart(stack_plot(result), width="stretch")
    with chart:
        st.markdown("**Ply stresses through thickness**")
        st.plotly_chart(stress_plot(result["rows"]), width="stretch")
    table = pd.DataFrame(result["rows"])
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        "Utilization": st.column_config.NumberColumn(format="percent"),
    })
    st.download_button("Download ply stresses (CSV)", table.to_csv(index=False), "laminalab-ply-stresses.csv", "text/csv")
with matrices:
    st.markdown("**Effective engineering constants**")
    st.caption("Computed from the full ABD compliance under zero applied moments.")
    for column, label, value in zip(st.columns(3), ("Eₓ", "Eᵧ", "Gₓᵧ"), result["moduli"]):
        column.metric(label, f"{value:.3g} GPa")
    for column, matrix, units in zip(st.columns(3), ("A", "B", "D"), ("N/mm", "N", "N·mm")):
        column.markdown(f"**{matrix} ({units})**")
        column.dataframe(pd.DataFrame(result[matrix], index=["x", "y", "xy"], columns=["x", "y", "xy"]), width="stretch")
    st.markdown("**Mid-plane response**")
    response = pd.DataFrame({
        "Component": ["εₓ", "εᵧ", "γₓᵧ", "κₓ", "κᵧ", "κₓᵧ"],
        "Value": result["response"],
        "Unit": ["mm/mm"] * 3 + ["1/mm"] * 3,
    })
    st.dataframe(response, hide_index=True, width="stretch")
    payload = {
        "inputs": case,
        "ABD_blocks_N_per_mm_N_N_mm": {key: result[key].tolist() for key in ("A", "B", "D")},
        "midplane_strain_and_curvature": result["response"].tolist(),
        "effective_Ex_Ey_Gxy_GPa": result["moduli"].tolist(),
        "ply_faces": result["rows"],
    }
    st.download_button("Download full analysis (JSON)", json.dumps(payload, indent=2), "laminalab-analysis.json", "application/json")
with method:
    st.markdown("**Classical laminate theory**")
    st.latex(r"\begin{bmatrix}N\\M\end{bmatrix}=\begin{bmatrix}A&B\\B&D\end{bmatrix}\begin{bmatrix}\varepsilon^0\\\kappa\end{bmatrix}")
    st.markdown(
        "The mid-plane is at z = 0, and strain varies as ε(z) = ε⁰ + zκ. "
        "The model assumes thin, perfectly bonded, linearly elastic plies in plane stress. "
        "It models mechanical loads and uses engineering shear. Edge effects, interlaminar failure, "
        "buckling, thermal loads and progressive damage are outside its scope."
    )
    st.markdown(
        "**Maximum-stress screening**\n\n"
        "Utilization is the largest absolute local stress divided by its applicable strength, "
        "with separate tensile and compressive limits. The inverse of the largest utilization "
        "is the multiplier on the entire applied load vector at first-ply onset. "
        "Use this model for coursework and preliminary comparisons."
    )
    st.markdown("[Classical laminate theory reference · NASA RP-1351](https://ntrs.nasa.gov/citations/19950009349)")

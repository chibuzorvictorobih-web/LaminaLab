# LaminaLab

LaminaLab is an interactive classical laminate theory tool for unidirectional fiber-reinforced polymer laminates. Change the material, layup, or load resultants to see how the laminate stiffness and local ply stresses change.

## Run locally

Use Python 3.12. Open a terminal in the project directory.

```sh
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` in Windows PowerShell. Then run:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed in the terminal.

## Deploy to Streamlit Community Cloud

1. Extract the ZIP and upload the **contents** of the extracted folder to a GitHub repository. Keep `app.py`, `laminate.py`, and `requirements.txt` at the repository root. Include `.streamlit/config.toml` for the theme.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), select **Create app**, choose the repository and branch, and set the main file path to `app.py`.
3. Choose Python 3.12 in **Advanced settings**, then select **Deploy**.

See the [official deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) for screenshots.

## Try three cases

| Case | Inputs | Expected result |
| --- | --- | --- |
| Axial tension | Carbon / epoxy, unidirectional [0], 1 mm ply, Nx = 100 N/mm, other loads zero | σ₁ = 100 MPa on both faces, Eₓ = 135 GPa, utilization ≈ 6.7% |
| Pure bending | Carbon / epoxy, unidirectional [0], 2 mm ply, Mx = 10 N, other loads zero | σ₁ = −15 MPa at the bottom and +15 MPa at the top |
| Extension–bending coupling | Carbon / epoxy, unsymmetric [0/90], 0.125 mm per ply, Nx = 100 N/mm, other loads zero | Nonzero B matrix and curvature despite zero applied moments |

Select **Calculate laminate** after changing inputs. Export ply stresses as CSV or the complete input/output case as JSON. The automated checks can be run with `python -m unittest discover -s tests -v`.

## Modeling conventions

- Layups are entered bottom to top. The mid-plane is at z = 0. Positive ply angles rotate from global +x toward local fiber axis 1, positive counterclockwise in the x–y plane.
- The three membrane resultants are in N/mm. The three moment resultants are moments per unit width in N. Positive curvature produces positive tensile strain at positive z under the convention ε(z) = ε⁰ + zκ.
- The elastic input fields are in GPa, strengths and stresses are in MPa, and thickness is in mm. Internally, the solver uses N, mm and MPa.
- All plies use one orthotropic material. The material presets are illustrative examples. Enter measured or supplier data when comparing a specific laminate.
- The full ABD matrix determines the response, including extension–bending coupling. Effective in-plane moduli describe response with zero applied moments.
- Maximum-stress utilization uses separate tensile and compressive strengths, plus an in-plane shear strength. The load factor scales all applied resultants proportionally to first-ply onset. It is undefined for zero loading.
- The model assumes small deformation, plane stress and perfect bonding. Its scope is educational and preliminary analysis of thin laminates under mechanical loads. It omits buckling, interlaminar stresses, damage evolution and hygrothermal effects.

## Reference

A. T. Nettles, *Basic Mechanics of Laminated Composite Plates*, NASA RP-1351, 1994. [NASA Technical Reports Server](https://ntrs.nasa.gov/citations/19950009349).

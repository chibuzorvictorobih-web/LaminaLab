import unittest

import numpy as np

from laminate import MATERIALS, analyze


class LaminateTests(unittest.TestCase):
    material = MATERIALS["Carbon / epoxy"]

    def test_single_ply_axial_loading(self):
        result = analyze(self.material, [0], [1], [100, 0, 0, 0, 0, 0])
        np.testing.assert_allclose(result["response"], [100/135000, -30/135000, 0, 0, 0, 0])
        self.assertAlmostEqual(result["critical"]["σ₁ (MPa)"], 100)
        self.assertAlmostEqual(result["critical"]["Utilization"], 100/1500)

    def test_ninety_degree_ply_sees_transverse_compression(self):
        result = analyze(self.material, [90], [0.5], [-50, 0, 0, 0, 0, 0])
        self.assertAlmostEqual(result["critical"]["σ₂ (MPa)"], -100)
        self.assertAlmostEqual(result["critical"]["Utilization"], 0.5)
        self.assertEqual(result["critical"]["Governing mode"], "Transverse compression")

    def test_single_ply_pure_bending(self):
        result = analyze(self.material, [0], [2], [0, 0, 0, 10, 0, 0])
        self.assertAlmostEqual(result["rows"][0]["σ₁ (MPa)"], -15)
        self.assertAlmostEqual(result["rows"][1]["σ₁ (MPa)"], 15)

    def test_symmetric_balanced_quasi_isotropic_stack(self):
        result = analyze(self.material, [0, 45, -45, 90, 90, -45, 45, 0],
                         [0.125]*8, [0]*6)
        np.testing.assert_allclose(result["B"], 0, atol=1e-10)
        a = result["A"]
        self.assertAlmostEqual(a[0, 0], a[1, 1])
        self.assertAlmostEqual(a[0, 2], 0)
        self.assertAlmostEqual(a[2, 2], (a[0, 0] - a[0, 1]) / 2)
        self.assertEqual(result["critical"]["Utilization"], 0)

    def test_reversing_stack_reverses_coupling(self):
        one = analyze(self.material, [15, 90], [0.1, 0.3], [10, 20, -5, 2, 1, -1])
        two = analyze(self.material, [90, 15], [0.3, 0.1], [0]*6)
        np.testing.assert_allclose(one["A"], two["A"], atol=1e-10)
        np.testing.assert_allclose(one["B"], -two["B"], atol=1e-10)
        np.testing.assert_allclose(one["D"], two["D"], atol=1e-10)
        a, b, d = (one[key] for key in ("A", "B", "D"))
        np.testing.assert_allclose(np.block([[a, b], [b, d]]) @ one["response"],
                                   [10, 20, -5, 2, 1, -1])

    def test_rejects_invalid_geometry(self):
        with self.assertRaises(ValueError):
            analyze(self.material, [0, 90], [0.1], [0]*6)
        with self.assertRaises(ValueError):
            analyze(self.material, [0], [0], [0]*6)

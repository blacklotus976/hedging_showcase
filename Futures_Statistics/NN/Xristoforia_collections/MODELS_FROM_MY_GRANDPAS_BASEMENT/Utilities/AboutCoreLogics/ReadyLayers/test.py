"""
Symmetry checks for the structured linear layers.
Run: python test.py
"""
import torch
from torch import nn

from StiefelLinear import StiefelLinear
from LieMatrixExp import LieExpLinear
from SymplecticLinear import SymplecticLinear
from GrassmannLinear import GrassmannLinear
from KoopmanLinear import KoopmanLinear
from CliffordRotorComposition import CliffordRotorComposition


def check(label, err, tol=1e-5):
    ok = err < tol
    print(f"  [{'OK' if ok else 'FAIL'}] {label}: max err = {err:.3e}")
    return ok


def test_stiefel():
    print("StiefelLinear")
    ok = True
    for (inf, outf) in [(8, 4), (4, 8), (8, 8), (6, 3)]:
        layer = StiefelLinear(inf, outf)
        _ = layer(torch.randn(2, inf))
        V = layer.V
        if outf <= inf:
            err = (V.t() @ V - torch.eye(outf)).abs().max().item()
        else:
            err = (V.t() @ V - torch.eye(inf)).abs().max().item()
        ok &= check(f"in={inf} out={outf}", err)
    return ok


def test_lie():
    print("LieExpLinear")
    ok = True
    for f in [4, 8, 16]:
        layer = LieExpLinear(f)
        x = torch.randn(2, f)
        y = layer(x)
        y_inv = layer(y, inverse=True)
        ok &= check(f"f={f} inverse", (x - y_inv).abs().max().item())
    return ok


def test_symplectic():
    print("SymplecticLinear")
    ok = True
    for f in [4, 8, 16]:
        layer = SymplecticLinear(f)
        with torch.no_grad():
            layer.P.normal_(0, 0.1)
            layer.Q.normal_(0, 0.1)
            layer.R.normal_(0, 0.1)
        W = layer._build_W(torch.device('cpu'), torch.float32)
        J = layer._J(torch.device('cpu'), torch.float32)
        ok &= check(f"f={f} W^T J W = J", (W.t() @ J @ W - J).abs().max().item())
        x = torch.randn(2, f)
        y_inv = layer(layer(x), inverse=True)
        ok &= check(f"f={f} inverse", (x - y_inv).abs().max().item())
    return ok


def test_grassmann():
    print("GrassmannLinear")
    ok = True
    for (inf, outf) in [(8, 4), (4, 8), (8, 8)]:
        layer = GrassmannLinear(inf, outf)
        r = min(inf, outf)

        # 1) rank equals r
        S = torch.nn.functional.softplus(layer.log_s)
        W = (layer.U_out * S.unsqueeze(0)) @ layer.U_in.t()
        rank = torch.linalg.matrix_rank(W).item()
        ok &= check(f"in={inf} out={outf} rank={rank}", abs(rank - r))

        # 2) bases orthonormal after a training step
        opt = torch.optim.SGD(layer.parameters(), lr=0.1)
        x = torch.randn(4, inf)
        loss = (layer(x) ** 2).sum()
        opt.zero_grad(); loss.backward(); opt.step()

        err_in = (layer.U_in.t() @ layer.U_in - torch.eye(r)).abs().max().item()
        err_out = (layer.U_out.t() @ layer.U_out - torch.eye(r)).abs().max().item()
        ok &= check(f"in={inf} out={outf} U_in orthonormal after step", err_in)
        ok &= check(f"in={inf} out={outf} U_out orthonormal after step", err_out)
    return ok


def test_koopman():
    print("KoopmanLinear")
    ok = True
    for (inf, outf, lift) in [(4, 8, 16), (8, 4, 32), (8, 8, None)]:
        layer = KoopmanLinear(inf, outf, lifting_dim=lift)
        expected_lift = lift if lift is not None else max(inf, outf) * 2
        ok &= check(f"in={inf} out={outf} lift={expected_lift}",
                    abs(layer.lifting.out_features - expected_lift))
        ok &= check(f"in={inf} out={outf} K.in_features={expected_lift}",
                    abs(layer.K.in_features - expected_lift))
        x = torch.randn(2, inf)
        ok &= check(f"in={inf} out={outf} shape", abs(layer(x).shape[1] - outf))
    return ok


def test_clifford():
    print("CliffordRotorComposition")
    ok = True
    for f in [4, 6, 8]:
        layer = CliffordRotorComposition(f)
        with torch.no_grad():
            layer.angles.normal_(0, 0.5)
        R = layer._build_rotation()
        ok &= check(f"f={f} R^T R = I", (R.t() @ R - torch.eye(f)).abs().max().item())
        ok &= check(f"f={f} det(R) = +1", abs(torch.linalg.det(R).item() - 1.0))
    return ok


if __name__ == '__main__':
    results = [
        test_stiefel(),
        test_lie(),
        test_symplectic(),
        test_grassmann(),
        test_koopman(),
        test_clifford(),
    ]
    print()
    print("ALL CHECKS PASSED" if all(results) else "SOME CHECKS FAILED")
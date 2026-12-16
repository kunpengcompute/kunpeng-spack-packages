# Copyright (C) 2026 The ESPResSo project / Kunpeng aarch64 adaptation
#
# Charged Lennard-Jones liquid with P3M electrostatics.
# This exercises the FFT code path (heFFTe + KML FFTW3-compatible
# libraries) on which the P3M solver is built.
# Validation target: run with
#   pypresso p3m_electrostatics.py
#   mpirun -np <N> pypresso p3m_electrostatics.py
import numpy as np
import espressomd
import espressomd.electrostatics

required_features = ["P3M", "LENNARD_JONES"]
espressomd.assert_features(required_features)

# System parameters
box_l = 10.0
density = 0.3
wca_eps = 10.0
wca_sig = 1.0

system = espressomd.System(box_l=[box_l] * 3)
np.random.seed(seed=42)
system.time_step = 0.01
system.cell_system.skin = 0.4

# Interaction setup (repulsive WCA)
system.non_bonded_inter[0, 0].wca.set_params(epsilon=wca_eps, sigma=wca_sig)

# Particles with alternating charges
n_part = int(box_l**3 * density)
for i in range(n_part):
    part = system.part.add(pos=np.random.random(3) * system.box_l)
    part.q = -1.0 if i % 2 == 0 else 1.0

# Warmup: steepest descent until particles are separated
system.integrator.set_steepest_descent(
    f_max=0, gamma=1e-3, max_displacement=wca_sig / 100)
i = 0
while i < 10 and system.analysis.min_dist() < 0.9 * wca_sig:
    system.integrator.run(20)
    i += 1
system.integrator.set_vv()

# P3M with automatic tuning (runs FFTs!)
p3m = espressomd.electrostatics.P3M(prefactor=1.0, accuracy=1e-3)
system.electrostatics.solver = p3m
p3m_params = p3m.get_params()
print("P3M parameters: mesh = {}, cao = {}, alpha = {:.4f}, r_cut = {:.4f}".format(
    p3m_params["mesh"], p3m_params["cao"],
    p3m_params["alpha"], p3m_params["r_cut"]))

# Production: Langevin thermostat + short run with electrostatics
system.thermostat.set_langevin(kT=1.0, gamma=1.0, seed=42)
system.integrator.run(200)

e = system.analysis.energy()
temp = 2.0 * e["kinetic"] / (3.0 * n_part)
n_nodes = system.cell_system.get_state()["n_nodes"]

print("P3M electrostatics: n_part = {}, MPI ranks = {}".format(n_part, n_nodes))
print("P3M electrostatics: Coulomb energy = {:+.4f}".format(e["coulomb"]))
print("P3M electrostatics: kinetic temperature = {:.4f} (target 1.0)".format(temp))

assert n_part > 0
assert np.isfinite(e["coulomb"]), "Coulomb energy is not finite (FFT failure?)"
assert abs(e["coulomb"]) > 0.0, "Coulomb energy is zero"
assert np.isfinite(e["total"])
assert 0.3 < temp < 3.0, "temperature out of range: {}".format(temp)
print("P3M ELECTROSTATICS TEST PASSED")

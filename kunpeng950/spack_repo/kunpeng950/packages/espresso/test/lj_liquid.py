# Copyright (C) 2026 The ESPResSo project / Kunpeng aarch64 adaptation
#
# Minimal Lennard-Jones liquid test case: core MD integration,
# Langevin thermostat and observables (kinetic temperature).
# Validation target: run with
#   pypresso lj_liquid.py            (singleton MPI)
#   mpirun -np <N> pypresso lj_liquid.py   (parallel)
import numpy as np
import espressomd

required_features = ["LENNARD_JONES"]
espressomd.assert_features(required_features)

# System parameters
box_l = 10.7437
density = 0.7
lj_eps = 1.0
lj_sig = 1.0
lj_cut = 2.5 * lj_sig

system = espressomd.System(box_l=[box_l] * 3)
np.random.seed(seed=42)
system.time_step = 0.01
system.cell_system.skin = 0.4

# Interaction setup (repulsive Lennard-Jones)
system.non_bonded_inter[0, 0].lennard_jones.set_params(
    epsilon=lj_eps, sigma=lj_sig, cutoff=lj_cut, shift="auto")

# Particles
n_part = int(box_l**3 * density)
for i in range(n_part):
    system.part.add(pos=np.random.random(3) * system.box_l)

# Warmup: steepest descent until particles are separated
system.integrator.set_steepest_descent(
    f_max=0, gamma=1e-3, max_displacement=lj_sig / 100)
i = 0
while i < 10 and system.analysis.min_dist() < 0.9 * lj_sig:
    system.integrator.run(20)
    i += 1
system.integrator.set_vv()

# Production: Langevin thermostat at kT = 1
system.thermostat.set_langevin(kT=1.0, gamma=1.0, seed=42)
system.integrator.run(500)

e = system.analysis.energy()
temp = 2.0 * e["kinetic"] / (3.0 * n_part)
n_nodes = system.cell_system.get_state()["n_nodes"]

print("LJ liquid: n_part = {}, MPI ranks = {}".format(n_part, n_nodes))
print("LJ liquid: total energy = {:+.4f}".format(e["total"]))
print("LJ liquid: kinetic temperature = {:.4f} (target 1.0)".format(temp))

assert n_part > 0
assert np.isfinite(e["total"])
# loose sanity bound: thermostat keeps T within a factor of 2
assert 0.5 < temp < 2.0, "temperature out of range: {}".format(temp)
print("LJ LIQUID TEST PASSED")

"""
Grover's Algorithm vs Classical Search — Step Count Comparison
on Toy Hash Functions (Post-Quantum Context)

Requirements:
    pip install qiskit qiskit-aer matplotlib numpy

What this script does:
  1. Defines a toy n-bit hash (bitwise XOR-rotation mix) for n = 2..20
  2. Classically brute-forces a preimage (counts steps)
  3. Calculates Grover's theoretical step count = ceil(pi/4 * sqrt(N))
  4. Runs an actual Qiskit Grover circuit for small n (≤ 12) to verify
  5. Plots all three on a log-scale chart
"""

import math
import random
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

# ─── Toy Hash Function ───────────────────────────────────────────────────────
def toy_hash(x: int, n_bits: int) -> int:
    """
    Minimal n-bit hash: XOR with a constant + bit rotation.
    Not cryptographically secure — purely for oracle demonstration.
    """
    mask = (1 << n_bits) - 1
    h = x ^ (0b10110101 & mask)  # mix constant (clamped to n_bits)
    rotate = 3 % n_bits if n_bits > 0 else 0
    h = ((h << rotate) | (h >> (n_bits - rotate))) & mask  # rotate left
    h ^= (x >> 1)
    return h & mask


# ─── Classical Brute-Force ───────────────────────────────────────────────────
def classical_preimage_steps(target: int, n_bits: int) -> int:
    """
    Randomly shuffle the search space and count steps until target is found.
    Returns number of hash evaluations needed.
    """
    space = list(range(1 << n_bits))
    random.shuffle(space)
    for i, x in enumerate(space, 1):
        if toy_hash(x, n_bits) == target:
            return i
    return 1 << n_bits  # not found (shouldn't happen)


# ─── Grover Oracle Builder ────────────────────────────────────────────────────
def build_grover_oracle(target: int, n: int) -> QuantumCircuit:
    """
    Phase oracle: marks |target⟩ with a -1 phase.
    Uses a multi-controlled-Z pattern with X gates to select the target state.
    """
    qc = QuantumCircuit(n)
    # Flip qubits where target bit is 0
    for i in range(n):
        if not (target >> i) & 1:
            qc.x(i)
    # Multi-controlled Z (phase kickback on |target⟩)
    qc.h(n - 1)
    qc.mcx(list(range(n - 1)), n - 1)
    qc.h(n - 1)
    # Unflip
    for i in range(n):
        if not (target >> i) & 1:
            qc.x(i)
    return qc


def build_diffuser(n: int) -> QuantumCircuit:
    """Grover diffusion operator (inversion about average)."""
    qc = QuantumCircuit(n)
    qc.h(range(n))
    qc.x(range(n))
    qc.h(n - 1)
    qc.mcx(list(range(n - 1)), n - 1)
    qc.h(n - 1)
    qc.x(range(n))
    qc.h(range(n))
    return qc


def run_grover_simulation(target: int, n: int, shots: int = 1024) -> dict:
    """
    Build and run a full Grover circuit for n qubits targeting `target`.
    Returns measurement counts.
    """
    iterations = max(1, math.floor(math.pi / 4 * math.sqrt(1 << n)))
    qc = QuantumCircuit(n, n)
    qc.h(range(n))  # Equal superposition

    oracle = build_grover_oracle(target, n)
    diffuser = build_diffuser(n)

    for _ in range(iterations):
        qc.compose(oracle, inplace=True)
        qc.compose(diffuser, inplace=True)

    qc.measure(range(n), range(n))

    sim = AerSimulator()
    result = sim.run(qc, shots=shots).result()
    return result.get_counts()


# ─── Main Simulation ──────────────────────────────────────────────────────────
def run_comparison(
    n_range=range(2, 21),
    classical_trials=5,
    simulate_up_to_n=12,
    shots=1024
):
    n_bits_list = list(n_range)
    grover_steps = []
    classical_steps_mean = []
    classical_steps_std = []
    grover_success_rates = []

    print(f"{'n':>4} | {'N=2^n':>8} | {'Grover (theory)':>16} | {'Classical (mean)':>17} | {'Speedup':>8}")
    print("-" * 65)

    for n in n_bits_list:
        N = 1 << n
        g_steps = math.ceil(math.pi / 4 * math.sqrt(N))
        grover_steps.append(g_steps)

        # Classical: average over multiple trials
        target = toy_hash(random.randint(0, N - 1), n)
        trials = [classical_preimage_steps(target, n) for _ in range(classical_trials)]
        c_mean = np.mean(trials)
        c_std = np.std(trials)
        classical_steps_mean.append(c_mean)
        classical_steps_std.append(c_std)

        speedup = c_mean / g_steps

        # Run actual Qiskit circuit for small n
        success_rate = None
        if n <= simulate_up_to_n:
            target_val = random.randint(0, N - 1)
            counts = run_grover_simulation(target_val, n, shots=shots)
            target_key = format(target_val, f'0{n}b')[::-1]  # Qiskit bit order
            found = counts.get(target_key, 0)
            success_rate = found / shots * 100
            grover_success_rates.append((n, success_rate))

        print(f"{n:>4} | {N:>8,} | {g_steps:>16,} | {c_mean:>17,.1f} | {speedup:>7.1f}x"
              + (f"  [Qiskit: {success_rate:.1f}% success]" if success_rate is not None else ""))

    return n_bits_list, grover_steps, classical_steps_mean, classical_steps_std, grover_success_rates


# ─── Plot ─────────────────────────────────────────────────────────────────────
def plot_results(n_bits_list, grover_steps, classical_steps_mean, classical_steps_std, grover_success_rates):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    fig.patch.set_facecolor('#0d1117')
    for ax in (ax1, ax2):
        ax.set_facecolor('#161b22')
        ax.tick_params(colors='#c9d1d9')
        ax.spines['bottom'].set_color('#30363d')
        ax.spines['top'].set_color('#30363d')
        ax.spines['left'].set_color('#30363d')
        ax.spines['right'].set_color('#30363d')

    # ── Plot 1: Step Count Comparison ──
    N_values = [2**n for n in n_bits_list]

    ax1.fill_between(n_bits_list,
                     np.array(classical_steps_mean) - np.array(classical_steps_std),
                     np.array(classical_steps_mean) + np.array(classical_steps_std),
                     alpha=0.15, color='#f85149')

    ax1.plot(n_bits_list, classical_steps_mean, 'o-', color='#f85149',
             linewidth=2.5, markersize=5, label='Classical (avg steps)', zorder=3)
    ax1.plot(n_bits_list, grover_steps, 's--', color='#58a6ff',
             linewidth=2.5, markersize=5, label="Grover's (theory: π/4·√N)", zorder=3)

    # Reference lines
    ref_n = np.array(n_bits_list)
    ax1.plot(ref_n, [2**n for n in ref_n], ':', color='#f85149', alpha=0.3, linewidth=1, label='O(N)')
    ax1.plot(ref_n, [math.sqrt(2**n) for n in ref_n], ':', color='#58a6ff', alpha=0.3, linewidth=1, label='O(√N)')

    ax1.set_yscale('log')
    ax1.set_xlabel('Hash output size (bits)', color='#8b949e', fontsize=11)
    ax1.set_ylabel('Steps (hash evaluations)', color='#8b949e', fontsize=11)
    ax1.set_title("Classical vs Grover's Search\non Toy Hash Preimage", color='#e6edf3', fontsize=13, fontweight='bold')
    ax1.legend(facecolor='#21262d', edgecolor='#30363d', labelcolor='#c9d1d9', fontsize=9)
    ax1.grid(True, alpha=0.15, color='#8b949e')

    # Annotate SHA-256 position
    ax1.axvline(x=256, color='#3fb950', linestyle='--', alpha=0.5, linewidth=1)
    ax1.text(14, ax1.get_ylim()[0] * 3, '← SHA-256 is at 256 bits\n   (far off this chart)',
             color='#3fb950', fontsize=8, alpha=0.8)

    # ── Plot 2: Speedup Ratio ──
    speedup = np.array(classical_steps_mean) / np.array(grover_steps)
    ax2.bar(n_bits_list, speedup, color='#388bfd', alpha=0.8, edgecolor='#58a6ff', linewidth=0.5)
    ax2.plot(n_bits_list, [math.sqrt(2**n) / 2 for n in n_bits_list],
             'o--', color='#e3b341', linewidth=2, markersize=4, label='Expected √N/2 speedup')

    # Annotate Qiskit actual results
    if grover_success_rates:
        ax2_twin = ax2.twinx()
        ns, rates = zip(*grover_success_rates)
        ax2_twin.plot(ns, rates, '^-', color='#3fb950', linewidth=2, markersize=7,
                      label='Qiskit success rate (%)')
        ax2_twin.set_ylabel('Grover success rate (%)', color='#3fb950', fontsize=10)
        ax2_twin.tick_params(colors='#3fb950')
        ax2_twin.set_ylim(0, 110)
        ax2_twin.legend(loc='lower right', facecolor='#21262d', edgecolor='#30363d',
                        labelcolor='#c9d1d9', fontsize=9)

    ax2.set_xlabel('Hash output size (bits)', color='#8b949e', fontsize=11)
    ax2.set_ylabel('Speedup factor (Classical / Grover)', color='#8b949e', fontsize=11)
    ax2.set_title("Speedup Ratio + Qiskit Verification\n(green = actual quantum sim success rate)",
                  color='#e6edf3', fontsize=13, fontweight='bold')
    ax2.legend(facecolor='#21262d', edgecolor='#30363d', labelcolor='#c9d1d9', fontsize=9)
    ax2.grid(True, alpha=0.15, color='#8b949e')

    plt.tight_layout(pad=2.5)
    plt.savefig('grover_comparison.png', dpi=150, bbox_inches='tight', facecolor='#0d1117')
    print("\n✅ Chart saved as grover_comparison.png")
    plt.show()


# ─── Entry Point ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    random.seed(42)
    print("=" * 65)
    print("  Grover's Algorithm vs Classical Search on Toy Hash Functions")
    print("=" * 65)
    print("Running Qiskit simulations for n ≤ 12, theory for n ≤ 20...\n")

    n_bits_list, grover_steps, c_mean, c_std, success_rates = run_comparison(
        n_range=range(2, 21),
        classical_trials=5,
        simulate_up_to_n=12,
        shots=1024
    )

    plot_results(n_bits_list, grover_steps, c_mean, c_std, success_rates)

    # Post-quantum context summary
    print("\n" + "=" * 65)
    print("  Post-Quantum Security Implication")
    print("=" * 65)
    print("  SHA-256 preimage resistance:")
    print(f"    Classical:  2^256 ≈ {2**256:.2e} steps")
    print(f"    Grover:     2^128 ≈ {2**128:.2e} steps")
    print()
    print("  SHA3-256 preimage resistance:")
    print(f"    Classical:  2^256 ≈ {2**256:.2e} steps")
    print(f"    Grover:     2^128 ≈ {2**128:.2e} steps")
    print()
    print("=" * 65)

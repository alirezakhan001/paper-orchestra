"""Generates the SYNTHETIC dataset and figure for the demo (seeded, reproducible)."""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rng = np.random.default_rng(42)
n = 365
rain = rng.gamma(shape=0.4, scale=10.0, size=n)
k = 0.15
q = np.zeros(n)
for t in range(1, n):
    q[t] = (1 - k) * q[t - 1] + k * rain[t]
obs = q * rng.normal(1.0, 0.08, size=n)
df = pd.DataFrame({"day": np.arange(1, n + 1), "rain_mm": rain.round(3),
                   "q_sim_mm": q.round(3), "q_obs_mm": obs.round(3)})
df.to_csv("synthetic_streamflow.csv", index=False)

def nse(o, s):
    return 1 - np.sum((o - s) ** 2) / np.sum((o - o.mean()) ** 2)

def kge(o, s):
    r = np.corrcoef(o, s)[0, 1]
    return 1 - np.sqrt((r - 1) ** 2 + (s.std() / o.std() - 1) ** 2 + (s.mean() / o.mean() - 1) ** 2)

val = df.iloc[240:]
persist = val["q_obs_mm"].shift(1).bfill()
with open("experiment_log.txt", "w") as f:
    f.write("SYNTHETIC DEMO RUN (seed=42)\n")
    f.write("Calibration days 1-240, validation days 241-365, k=0.15\n")
    f.write(f"Validation NSE linear reservoir: {nse(val.q_obs_mm, val.q_sim_mm):.3f}\n")
    f.write(f"Validation KGE linear reservoir: {kge(val.q_obs_mm, val.q_sim_mm):.3f}\n")
    f.write(f"Validation NSE persistence baseline: {nse(val.q_obs_mm, persist):.3f}\n")
    f.write(f"Validation KGE persistence baseline: {kge(val.q_obs_mm, persist):.3f}\n")

plt.figure(figsize=(6, 3))
plt.plot(df.day, df.q_obs_mm, lw=0.8, label="synthetic observed")
plt.plot(df.day, df.q_sim_mm, lw=0.8, label="linear reservoir")
plt.axvline(240, color="k", ls="--", lw=0.7)
plt.xlabel("Day"); plt.ylabel("Runoff (mm/day)"); plt.legend(); plt.tight_layout()
plt.savefig("figures/hydrograph.png", dpi=150)

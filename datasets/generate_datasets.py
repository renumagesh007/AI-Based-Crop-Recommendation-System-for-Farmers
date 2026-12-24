"""
Agricultural Dataset Builder
Generates structured agronomic datasets for:
1. Crop Recommendation (22 crops x 100 samples = 2,200 rows; N, P, K, temperature, humidity, ph, rainfall -> label)
2. Crop Yield Estimation (multi-crop, season, state/region, area, annual_rainfall, fertilizer, pesticide -> yield_tonnes_per_ha)

Users or Admins can replace these CSVs with external datasets (e.g., Kaggle Crop Recommendation / India Agriculture Crop Production)
from the Admin Dataset Manager and retrain the ML models at any time.
"""

from pathlib import Path
import numpy as np
import pandas as pd

DATASETS_DIR = Path(__file__).resolve().parent

# Agronomic crop feature distributions: (N, P, K, temp_C, humidity_pct, ph, rainfall_mm) -> (mean, std)
CROP_AGRONOMIC_PROFILES = {
    "rice":        ((80, 12), (48, 8),  (40, 6),  (23.7, 2.0), (82.3, 4.0), (6.4, 0.5), (236.0, 35.0)),
    "maize":       ((78, 12), (48, 8),  (20, 4),  (22.4, 2.5), (65.0, 6.0), (6.2, 0.5), (84.8, 14.0)),
    "chickpea":    ((40, 8),  (68, 8),  (80, 7),  (18.9, 2.2), (16.9, 3.0), (7.3, 0.6), (80.1, 12.0)),
    "kidneybeans": ((21, 6),  (68, 8),  (20, 4),  (20.1, 2.0), (21.6, 3.0), (5.7, 0.3), (105.9, 18.0)),
    "pigeonpeas":  ((21, 6),  (68, 8),  (20, 4),  (27.7, 3.0), (48.1, 8.0), (5.8, 0.6), (149.5, 25.0)),
    "mothbeans":   ((21, 6),  (48, 7),  (20, 4),  (28.2, 2.5), (53.2, 7.0), (6.8, 0.7), (51.2, 10.0)),
    "mungbean":    ((21, 6),  (48, 7),  (20, 4),  (28.5, 1.8), (85.5, 4.0), (6.7, 0.4), (48.4, 8.0)),
    "blackgram":   ((40, 8),  (67, 8),  (19, 4),  (29.9, 2.0), (65.1, 5.0), (7.1, 0.4), (67.9, 10.0)),
    "lentil":      ((19, 6),  (68, 8),  (19, 4),  (24.5, 2.8), (64.8, 5.0), (6.9, 0.5), (45.7, 8.0)),
    "pomegranate": ((19, 6),  (19, 6),  (40, 6),  (21.8, 2.5), (90.1, 3.5), (6.4, 0.5), (107.5, 14.0)),
    "banana":      ((100, 12),(82, 9),  (50, 7),  (27.4, 1.8), (80.4, 4.0), (5.9, 0.4), (104.6, 15.0)),
    "mango":       ((20, 6),  (27, 6),  (30, 5),  (31.2, 2.2), (50.2, 5.0), (5.8, 0.5), (94.7, 12.0)),
    "grapes":      ((23, 7),  (132, 10),(200, 10), (23.8, 3.5), (81.9, 3.5), (6.0, 0.5), (69.6, 10.0)),
    "watermelon":  ((99, 11), (17, 5),  (50, 6),  (25.6, 1.8), (85.2, 4.0), (6.5, 0.4), (50.8, 8.0)),
    "muskmelon":   ((100, 11),(18, 5),  (50, 6),  (28.7, 1.6), (92.3, 2.5), (6.4, 0.4), (24.7, 5.0)),
    "apple":       ((21, 6),  (134, 10),(200, 10), (22.6, 1.8), (92.3, 2.5), (5.9, 0.4), (112.7, 14.0)),
    "orange":      ((20, 6),  (17, 5),  (10, 3),  (22.8, 2.8), (92.2, 2.5), (7.0, 0.5), (110.5, 14.0)),
    "papaya":      ((50, 10), (59, 8),  (50, 6),  (33.7, 3.0), (92.4, 2.5), (6.7, 0.4), (142.6, 28.0)),
    "coconut":     ((22, 6),  (17, 5),  (30, 5),  (27.4, 1.6), (94.8, 2.0), (5.9, 0.4), (175.7, 25.0)),
    "cotton":      ((118, 12),(46, 7),  (20, 4),  (24.0, 1.8), (79.8, 4.0), (6.9, 0.5), (80.4, 12.0)),
    "jute":        ((78, 11), (47, 7),  (40, 5),  (24.9, 1.6), (79.6, 4.5), (6.7, 0.4), (174.8, 22.0)),
    "coffee":      ((101, 12),(29, 6),  (30, 5),  (25.5, 1.8), (58.9, 5.0), (6.8, 0.5), (158.1, 22.0)),
}

YIELD_BASELINES = {
    "rice":        (3.8, 950, 130, 1.8),
    "maize":       (3.4, 720, 110, 1.4),
    "chickpea":    (1.3, 520, 65,  0.9),
    "cotton":      (2.1, 700, 140, 2.4),
    "banana":      (34.0, 1200, 240, 2.0),
    "mango":       (9.5, 900, 100, 1.5),
    "coconut":     (11.0, 1500, 120, 0.8),
    "coffee":      (1.1, 1550, 130, 1.6),
    "jute":        (2.5, 1500, 95,  1.0),
    "watermelon":  (24.0, 550, 130, 1.2),
    "papaya":      (38.0, 1350, 180, 1.6),
    "pomegranate": (11.5, 750, 115, 1.5),
    "grapes":      (21.0, 680, 175, 2.6),
    "orange":      (13.0, 1050, 120, 1.3),
    "apple":       (14.5, 1000, 140, 2.1),
    "mungbean":    (0.95, 500, 55, 0.8),
    "blackgram":   (0.90, 550, 55, 0.8),
    "lentil":      (1.05, 480, 60, 0.7),
    "pigeonpeas":  (1.15, 850, 70, 1.1),
    "kidneybeans": (1.40, 820, 85, 1.0),
    "muskmelon":   (19.0, 400, 110, 1.1),
    "mothbeans":   (0.75, 420, 45, 0.6),
}

SEASONS = {
    "Kharif": 1.04,
    "Rabi": 1.00,
    "Summer": 0.94,
    "Whole Year": 1.08,
}

STATES = {
    "Tamil Nadu": 1.05,
    "Punjab": 1.12,
    "Maharashtra": 0.98,
    "Karnataka": 1.01,
    "Andhra Pradesh": 1.04,
    "Uttar Pradesh": 1.03,
    "Kerala": 1.02,
    "Gujarat": 0.99,
}


def generate_crop_recommendation_dataset(seed: int = 42, samples_per_crop: int = 100) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for crop, params in CROP_AGRONOMIC_PROFILES.items():
        (n_m, n_s), (p_m, p_s), (k_m, k_s), (t_m, t_s), (h_m, h_s), (ph_m, ph_s), (r_m, r_s) = params
        for _ in range(samples_per_crop):
            rows.append({
                "N": round(float(np.clip(rng.normal(n_m, n_s), 0, 160)), 1),
                "P": round(float(np.clip(rng.normal(p_m, p_s), 5, 150)), 1),
                "K": round(float(np.clip(rng.normal(k_m, k_s), 5, 220)), 1),
                "temperature": round(float(np.clip(rng.normal(t_m, t_s), 8.0, 45.0)), 2),
                "humidity": round(float(np.clip(rng.normal(h_m, h_s), 10.0, 99.0)), 2),
                "ph": round(float(np.clip(rng.normal(ph_m, ph_s), 3.5, 9.5)), 2),
                "rainfall": round(float(np.clip(rng.normal(r_m, r_s), 18.0, 320.0)), 2),
                "label": crop,
            })
    df = pd.DataFrame(rows).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return df


def generate_crop_yield_dataset(seed: int = 42, total_rows: int = 2400) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    crops = list(YIELD_BASELINES.keys())
    seasons = list(SEASONS.keys())
    states = list(STATES.keys())
    rows = []
    for _ in range(total_rows):
        crop = rng.choice(crops)
        season = rng.choice(seasons)
        state = rng.choice(states)
        base_yield, opt_rain, opt_fert, opt_pest = YIELD_BASELINES[crop]
        area = round(float(rng.uniform(0.5, 25.0)), 2)
        rainfall = round(float(np.clip(rng.normal(opt_rain, opt_rain * 0.25), 180.0, 2800.0)), 1)
        fert = round(float(np.clip(rng.normal(opt_fert, opt_fert * 0.30), 15.0, 400.0)), 1)
        pest = round(float(np.clip(rng.normal(opt_pest, opt_pest * 0.35), 0.1, 8.0)), 2)

        rain_factor = max(0.65, 1.0 - 0.35 * abs(rainfall - opt_rain) / max(opt_rain, 1.0))
        fert_factor = 0.78 + 0.32 * min(fert / max(opt_fert, 1.0), 1.3)
        pest_factor = 0.88 + 0.16 * min(pest / max(opt_pest, 0.2), 1.2)
        noise = rng.normal(1.0, 0.05)

        yield_t_ha = max(
            0.25,
            base_yield * SEASONS[season] * STATES[state] * rain_factor * fert_factor * pest_factor * noise,
        )
        rows.append({
            "crop": crop,
            "season": season,
            "state": state,
            "area_hectares": area,
            "annual_rainfall_mm": rainfall,
            "fertilizer_kg_per_ha": fert,
            "pesticide_kg_per_ha": pest,
            "yield_tonnes_per_ha": round(float(yield_t_ha), 3),
        })
    return pd.DataFrame(rows)


def main() -> None:
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    crop_df = generate_crop_recommendation_dataset()
    yield_df = generate_crop_yield_dataset()
    crop_path = DATASETS_DIR / "crop_recommendation.csv"
    yield_path = DATASETS_DIR / "crop_yield.csv"
    crop_df.to_csv(crop_path, index=False)
    yield_df.to_csv(yield_path, index=False)
    print(f"Generated {crop_path} ({len(crop_df)} rows, {crop_df['label'].nunique()} crops)")
    print(f"Generated {yield_path} ({len(yield_df)} rows, {yield_df['crop'].nunique()} crops)")


if __name__ == "__main__":
    main()

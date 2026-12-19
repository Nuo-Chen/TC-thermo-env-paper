# TC-DROPS thermo-environment paper: figure and table reproduction

This archive contains the processed data and Jupyter notebooks needed to reproduce
the paper figures and tables **without the raw TC-DROPS NetCDF file**.

## Included files

### Processed model outputs / analysis tables
- `TC_DROP_DCIN_200km.csv`
- `TC_DROP_SF_II_200km.csv`
- `TC_DROP_extended_info.csv`
- `sonde_status.csv`, `sonde_status.npy`
- `sonde_meta.csv` — compact per-sonde metadata, keyed by `sonde_idx`
  (0–32268): `flight_id`, `program_name`, `aircraft_type`, `storm_name`.
  Generated from `all_storms_height_dropsonde_dataset_ver1.2.nc` and used by
  the figure/table notebooks in place of the raw file.
- `quad_idx_200km.json`, `quad_idx_ds_TS_200km.json`

### Processed NetCDF subsets
- `ds_TS_200km_for_skewT.nc`
- `ds_TS_deep_200km_for_skewT.nc`
- `ds_TS_200km_thetas.nc`
- `ds_TS_200km_ventilation_primes.nc`
- `ds_10m_sflx.nc`

### Supporting files
- `sondeqc.py`
- `environment.yml`
- `storm_id_to_name_mapping.json`, `storm_name_to_sid_mapping.json`
- `storm_name_list.csv`, `storm_sid_overrides.csv`, `wave_storms.json`
- `sonde_by_program.csv`

The raw dataset `all_storms_height_dropsonde_dataset_ver1.2.nc` is **not
required** to run the figure and table notebooks and is not included in this
release.

## Environment

```bash
conda env create -f environment.yml
conda activate tc
jupyter lab
```

## Reproducing the figures and tables

1. Open a terminal in this directory and start Jupyter (`jupyter lab`).
2. At the top of each notebook, set the path variables to your local copy:
   - `FILE_DIR` → this directory
   - `FIG_DIR` → the directory where figure files should be written
   (The archived notebooks may still contain absolute paths from the original
   author machine; update them before running.)
3. Run the notebooks below. They read only the processed files included here;
   preprocessing steps 1–6 are **not** needed.

| Notebook | Reproduces |
|---|---|
| `Fig1_sonde_location.ipynb` | Fig. 1 — sonde locations |
| `Fig2_histogram.ipynb` | Fig. 2 — environmental histograms |
| `Fig3_II-SF_full.ipynb` | Fig. 3 — regime skew-T |
| `Fig4_sstar_RH_profiles.ipynb` | Fig. 4 — s*, RH profiles |
| `Fig5_II_SF.ipynb` | Fig. 5 — SF–II plane |
| `Fig6_ventilation_profiles.ipynb` | Fig. 6 — ventilation profiles |
| `Fig78_ventilation_quads.ipynb` | Figs. 7 & 8 — quadrant ventilation |
| `Fig9_enthalpy_flux.ipynb` | Fig. 9 — enthalpy flux |
| `Fig 10_DCIN.ipynb` | Fig. 10 — DCIN quadrants |
| `Table2_stats_revision.ipynb` | summary statistics table |
| `tables_and_counts.ipynb` | sonde counts and supporting tables |

Notes:
- In several figure notebooks the `plt.savefig(...)` calls are commented out.
  Uncomment them if you want to write figure files to `FIG_DIR`.
- `Table2_stats_revision.ipynb` compares the revised outputs with earlier
  results from the original analysis repository; check its `OLD_REPO` path
  before running. `tables_and_counts.ipynb` uses only files in this archive.

## Preprocessing code and data availability

- The preprocessing notebooks `step1_QC.ipynb` through
  `step6_construct_surface_flux_dataset.ipynb` are retained here for
  transparency, but they require the raw TC-DROPS NetCDF and intermediate QC
  files and are not needed to reproduce the figures or tables.
- Code that runs directly on the TC-DROPS raw dataset
  (`all_storms_height_dropsonde_dataset_ver1.2.nc`) — including the full QC and
  preprocessing pipeline — is archived in **Release 1**:
  <https://doi.org/10.5281/zenodo.24893790>.
- The TC-DROPS dropsonde dataset will be available from AOML at
  <https://www.aoml.noaa.gov/ftp/pub/hrd/data/dropsonde> once the archive
  maintenance is finished in early 2027.

"""Single entry point for the TC-DROP revision.

Every analysis notebook loads through TCDropData so the QC corrections are
applied identically, and the raw netCDF is never modified.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr

FILL = -999.0
REFZ = np.concatenate((np.arange(0, 2000, 25), np.arange(2000, 20050, 50)))

# variables that live on the vertical axis and must move together
TIER1 = ("pressure", "temperature", "rh", "wvmr",
         "theta", "theta_e", "theta_es", "theta_v")

VALID_ACTIONS = {"NONE", "REGRID_P", "EXCLUDE", "FLAG_ONLY"}


def regrid_on_pressure(p, v, p_target):
    """Interpolate v(p) onto p_target in log-pressure; NaN outside the data."""
    ok = np.isfinite(p) & (p > 0) & np.isfinite(v)
    out = np.full(np.shape(p_target), np.nan, dtype=np.float64)
    if ok.sum() < 2:
        return out
    lp, vv = np.log(p[ok]), v[ok]
    o = np.argsort(lp)
    lp, vv = lp[o], vv[o]
    lp, first = np.unique(lp, return_index=True)
    vv = vv[first]
    tv = np.isfinite(p_target) & (p_target > 0)
    out[tv] = np.interp(np.log(p_target[tv]), lp, vv,
                        left=np.nan, right=np.nan)
    return out


class TCDropData:
    def __init__(self, nc_path, decisions_csv=None, p_ref_npy=None,
                 exclude_npy=None, drop_excluded=False,
                 correct_vars=TIER1, verbose=True):
        self.raw = xr.open_dataset(nc_path)          # untouched reference
        self.variables = tuple(correct_vars)
        self.decisions = self._read_decisions(decisions_csv,
                                              self.raw.sizes["xdim"])

        self.p_ref = (np.load(p_ref_npy)
                      if p_ref_npy and Path(p_ref_npy).exists() else None)
        self.excluded = self._excluded_mask() | self._read_exclude(exclude_npy)
        self.keep     = ~self.excluded
        self.keep_idx = np.where(self.keep)[0]
        self.regridded = (self.decisions.loc[self.decisions.action == "REGRID_P",
                                             "sonde_idx"].astype(int).to_numpy())
        self.ds = self._build_corrected(correct_vars)
        if drop_excluded:                                  
            self.ds = self.ds.isel(xdim=self.keep, xdim2=self.keep)

        if verbose:
            print(f"{Path(nc_path).name}: {self.raw.sizes['xdim']} sondes | "
                  f"{len(self.regridded)} pressure-regridded | "
                  f"{int(self.excluded.sum())} excluded | "
                  f"{int(self.keep.sum())} kept")


    # ---- reading -------------------------------------------------------
    def _read(self):
        var = {}
        for name in self.variables:
            a = self.ds[name].values.astype(np.float64, copy=True)
            a[a == FILL] = np.nan
            var[name] = a
        h = self.ds["height"].values.astype(np.float64, copy=True)
        h[h == FILL] = np.nan
        var["height"] = h
        return var

    def _read_decisions(self, decisions_csv, n_sonde):
        """Full-length decisions table; CSV rows override the NONE default."""
        dec = pd.DataFrame({
            "sonde_idx": np.arange(n_sonde, dtype=int),
            "action":    "NONE",
            "method":    "",
            "reason":    "not flagged by step1",
        })
        if decisions_csv is None or not Path(decisions_csv).exists():
            return dec

        upd = pd.read_csv(decisions_csv).dropna(subset=["sonde_idx"])
        idx = upd["sonde_idx"].astype(int).to_numpy()
        if not np.all((idx >= 0) & (idx < n_sonde)):
            raise ValueError("qc_decisions CSV has sonde_idx outside the netCDF")
        bad = set(upd["action"]) - VALID_ACTIONS
        if bad:
            raise ValueError(f"unknown action(s): {sorted(bad)}")

        dec.loc[idx, ["action", "method", "reason"]] = \
            upd[["action", "method", "reason"]].to_numpy()
        return dec

    # ---- correction ----------------------------------------------------
    # def _correct(self):
    #     regrid = (self.decisions.loc[self.decisions.action == "REGRID_P",
    #                                  "sonde_idx"].astype(int).to_numpy())

    #     for i in regrid:
    #         p_orig = self.var["pressure"][:, i].copy()   # keep before overwrite
    #         for name in self.variables:
    #             src = p_orig if name == "pressure" else self.var[name][:, i]
    #             self.var[name][:, i] = regrid_on_pressure(p_orig, src, self.p_ref)
    #         ok = np.isfinite(self.var["pressure"][:, i])
    #         self.var["height"][:, i] = np.where(ok, REFZ, np.nan)
    #     return regrid

    def _build_corrected(self, names):
        ds = self.raw.copy()                     # shallow; other vars stay lazy
        if self.regridded.size == 0 or self.p_ref is None:
            return ds

        # source coordinate: the ORIGINAL pressure, not the corrected one
        p_raw = self.raw["pressure"].values.astype(np.float64)
        p_raw[p_raw == FILL] = np.nan

        # one variable at a time -> peak memory ~2 arrays, not 2*len(names)
        for name in names:
            a = self.raw[name].values.astype(np.float64)
            a[a == FILL] = np.nan
            for i in self.regridded:
                a[:, i] = regrid_on_pressure(p_raw[:, i], a[:, i], self.p_ref)
            ds[name] = ds[name].copy(data=a.astype(np.float32))

        # height is replaced by the nominal grid on the corrected sondes
        h = self.raw["height"].values.astype(np.float64)
        h[h == FILL] = np.nan
        p_corr = ds["pressure"].values
        for i in self.regridded:
            ok = np.isfinite(p_corr[:, i])
            h[:, i] = np.where(ok, REFZ, np.nan)
        ds["height"] = ds["height"].copy(data=h.astype(np.float32))

        return ds

    def _excluded_mask(self):
        n = self.raw.sizes["xdim"]
        m = np.zeros(n, dtype=bool)
        m[self.decisions.loc[self.decisions.action == "EXCLUDE",
                             "sonde_idx"].astype(int)] = True
        return m

    def _read_exclude(self, exclude_npy):
        """Mask of sondes dropped by the status screen (npy written by step1 QC)."""
        n = self.raw.sizes["xdim"]
        m = np.zeros(n, dtype=bool)
        if exclude_npy is None or not Path(exclude_npy).exists():
            return m
        idx = np.load(exclude_npy).astype(int).ravel()
        if not np.all((idx >= 0) & (idx < n)):
            raise ValueError("exclude npy has sonde_idx outside the netCDF")
        m[idx] = True
        return m

    # ---- convenience ---------------------------------------------------
    @property
    def var(self):
        if getattr(self, "_var", None) is None:
            self._var = self._read()
        return self._var
    
    def __getitem__(self, key):
        return self.var[key]

    def __contains__(self, key):
        return key in self.var

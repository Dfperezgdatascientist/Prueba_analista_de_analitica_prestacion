"""Transformación WOE (Weight of Evidence) con binning, compatible con scikit-learn.

Definiciones (evento = hospitalización = 1):
    WOE_bin = ln( %eventos_bin / %no_eventos_bin )   -> positivo = más riesgo que el promedio
    IV      = Σ (%eventos_bin - %no_eventos_bin) · WOE_bin
Binning:
    * variables con <= max_unique_cat valores distintos (binarias/categóricas): un bin por valor;
    * numéricas: cuantiles iniciales (max_bins) -> se fusionan bins pequeños (< min_bin_pct) y se
      fuerza tendencia MONÓTONA del WOE (fusión de bins vecinos que violan la tendencia).
    * suavizado de 0,5 en conteos para evitar ln(0); faltantes (NaN) en bin propio.
Se ajusta SOLO con el conjunto de entrenamiento (dentro de cada fold si se usa en validación cruzada).
Selección: IV >= iv_min y poda de colinealidad (|corr| WOE > corr_max, se conserva la de mayor IV).
IV > 0,5 se MARCA como sospechosa (posible fuga), no se elimina automáticamente.
"""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


def _poder(iv):
    return ("Inútil (<0,02)" if iv < .02 else "Débil (0,02-0,1)" if iv < .1 else "Media (0,1-0,3)" if iv < .3
            else "Fuerte (0,3-0,5)" if iv <= .5 else "Sospechosa (>0,5)")


class WOEBinner(BaseEstimator, TransformerMixin):
    def __init__(self, max_bins=10, min_bin_pct=0.05, iv_min=0.02, corr_max=0.8, max_unique_cat=8, monotonic=True):
        self.max_bins = max_bins; self.min_bin_pct = min_bin_pct; self.iv_min = iv_min
        self.corr_max = corr_max; self.max_unique_cat = max_unique_cat; self.monotonic = monotonic

    # ---------------- ajuste por variable ----------------
    def _fit_col(self, x, y, E, NE):
        m = ~np.isnan(x); xs, ys = x[m], y[m]
        nan_ev, nan_n = float(y[~m].sum()), int((~m).sum())
        uniq = np.unique(xs)
        if len(uniq) <= self.max_unique_cat:
            kind, edges = "cat", uniq
            idx = np.searchsorted(uniq, xs)
        else:
            kind = "num"
            edges = np.unique(np.quantile(xs, np.linspace(0, 1, self.max_bins + 1)[1:-1]))
            idx = np.searchsorted(edges, xs, side="left")
        nb = len(edges) + (0 if kind == "num" else 0) + (1 if kind == "num" else 0)
        if kind == "cat": nb = len(edges)
        n = np.bincount(idx, minlength=nb).astype(float); ev = np.bincount(idx, weights=ys, minlength=nb).astype(float)
        if kind == "num":
            edges = list(edges)
            while len(n) > 1 and n.min() < self.min_bin_pct * len(xs):              # 1) bins pequeños
                i = int(n.argmin())
                j = i + 1 if (i == 0 or (i < len(n) - 1 and n[i + 1] <= n[i - 1])) else i - 1
                a, b = min(i, j), max(i, j)
                n[a] += n[b]; ev[a] += ev[b]; n = np.delete(n, b); ev = np.delete(ev, b); del edges[a]
            if self.monotonic and len(n) > 2:                                       # 2) tendencia monótona
                r = ev / n; sign = np.sign(np.corrcoef(r, np.arange(len(r)))[0, 1]) or 1.0
                while len(n) > 2:
                    r = ev / n; d = np.diff(r) * sign
                    bad = np.where(d < 0)[0]
                    if len(bad) == 0: break
                    a = int(bad[0]); n[a] += n[a + 1]; ev[a] += ev[a + 1]; n = np.delete(n, a + 1); ev = np.delete(ev, a + 1); del edges[a]
            edges = np.array(edges)
        nev = n - ev
        woe = np.log(((ev + .5) / E) / ((nev + .5) / NE))
        iv = float(np.sum((ev / E - nev / NE) * woe))
        nan_woe = float(np.log(((nan_ev + .5) / E) / ((nan_n - nan_ev + .5) / NE))) if nan_n else 0.0
        if nan_n: iv += float((nan_ev / E - (nan_n - nan_ev) / NE) * nan_woe)
        if kind == "cat": labels = [str(v) for v in edges]
        else:
            e = list(edges); labels = ([f"(-inf, {e[0]:.4g}]"] if e else ["todos"]) + [f"({e[i-1]:.4g}, {e[i]:.4g}]" for i in range(1, len(e))] + ([f"({e[-1]:.4g}, inf)"] if e else [])
        return dict(kind=kind, edges=edges, woe=woe, nan_woe=nan_woe, iv=iv, n=n, ev=ev, labels=labels, nan_n=nan_n)

    def _apply(self, x, st):
        if st["kind"] == "cat":
            idx = np.clip(np.searchsorted(st["edges"], x), 0, len(st["edges"]) - 1)
            out = np.where(st["edges"][idx] == x, st["woe"][idx], 0.0)
        else:
            out = st["woe"][np.searchsorted(st["edges"], x, side="left")]
        return np.where(np.isnan(x), st["nan_woe"], out)

    # ---------------- API sklearn ----------------
    def fit(self, X, y):
        X = pd.DataFrame(X); y = np.asarray(y).astype(float)
        E = y.sum(); NE = len(y) - E
        self.stats_ = {c: self._fit_col(X[c].to_numpy(float), y, E, NE) for c in X.columns}
        iv = pd.Series({c: s["iv"] for c, s in self.stats_.items()}).sort_values(ascending=False)
        cand = iv[iv >= self.iv_min].index.tolist()
        W = pd.DataFrame({c: self._apply(X[c].to_numpy(float), self.stats_[c]) for c in cand})
        kept, dropped = [], {}
        for c in cand:                                                              # poda de colinealidad
            if all(abs(np.corrcoef(W[c], W[k])[0, 1]) <= self.corr_max for k in kept): kept.append(c)
            else: dropped[c] = "colineal"
        self.selected_ = kept
        self.iv_table_ = pd.DataFrame({"variable": iv.index, "IV": iv.values,
            "n_bins": [len(self.stats_[c]["woe"]) for c in iv.index], "tipo": [self.stats_[c]["kind"] for c in iv.index]})
        self.iv_table_["poder_predictivo"] = self.iv_table_.IV.map(_poder)
        self.iv_table_["estado"] = [("seleccionada" if c in kept else dropped.get(c, "IV < umbral")) for c in iv.index]
        rows = []
        for c in iv.index:
            s = self.stats_[c]
            for lab, n_, e_, w_ in zip(s["labels"], s["n"], s["ev"], s["woe"]):
                rows.append((c, lab, int(n_), n_ / len(y), e_ / n_ if n_ else np.nan, w_))
        self.bins_table_ = pd.DataFrame(rows, columns=["variable", "bin", "n", "pct", "tasa_evento", "woe"])
        return self

    def transform(self, X):
        X = pd.DataFrame(X)
        return pd.DataFrame({f"{c}_woe": self._apply(X[c].to_numpy(float), self.stats_[c]) for c in self.selected_}, index=X.index)

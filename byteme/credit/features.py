"""Point-in-time credit features from the f3ee4f7 handover."""

import numpy as np
import pandas as pd

from ..io import read

WINDOW = 6
CREDIT_CATS = ["product", "employer_type", "segment"]


class CreditData:
    """Wide month-by-account arrays, built once; features(t) / labels(t) slice them at a snapshot index."""

    def __init__(self, data):
        am = read(data, "account_months")
        acc = read(data, "accounts")
        cust = read(data, "customers")
        cm = read(data, "customer_months")
        self.months = sorted(am["month_end"].unique())
        idx = pd.Index(sorted(am["account_id"].unique()), name="account_id")
        piv = lambda col: (
            am.pivot(index="account_id", columns="month_end", values=col)
            .reindex(index=idx, columns=self.months)
            .to_numpy(float)
        )
        self.D, self.B, self.DUE, self.PAID, self.SPEND = (
            piv(c) for c in ("dpd", "balance", "due", "paid", "spend")
        )
        self.ids = idx.to_numpy()
        a = acc.set_index("account_id").reindex(idx)
        self.acc = a
        self.cust_of = a["customer_id"].to_numpy()
        self.limit = a["principal_or_limit"].to_numpy(float)
        self.open_month = pd.to_datetime(a["open_date"]).dt.to_period("M")
        c = cust.set_index("customer_id").reindex(a["customer_id"])
        self.cust = c.reset_index(drop=True)
        cidx = pd.Index(sorted(cm["customer_id"].unique()))
        cpiv = lambda col: (
            cm.pivot(index="customer_id", columns="month_end", values=col)
            .reindex(index=cidx, columns=self.months)
            .to_numpy(float)
        )
        rows = cidx.get_indexer(self.cust_of)  # -1 = customer without monthly data
        self._crow = rows
        self.SAL, self.EB, self.DS, self.CASH, self.DC = (
            cpiv(c)
            for c in ("salary_credit", "end_balance", "debit_spend", "cash_withdrawn", "debit_count")
        )

    def t(self, snap):
        return self.months.index(snap)

    def _cust_mat(self, M):
        out = np.full((len(self.ids), M.shape[1]), np.nan)
        ok = self._crow >= 0
        out[ok] = M[self._crow[ok]]
        return out

    def alive(self, t):
        d = self.D[:, t]
        return ~np.isnan(d) & (d < 90)

    def labels(self, t):
        """Official rule (kit.credit_labels): 90+ at any of the next six month-ends; a missing month counts as not late."""
        if t + WINDOW > len(self.months) - 1:
            raise ValueError("snapshot has fewer than six month-ends of follow-up")
        ahead = np.nan_to_num(self.D[:, t + 1 : t + 1 + WINDOW], nan=0.0)
        return (ahead.max(axis=1) >= 90).astype(int)

    def features(self, t, *, cashflow=True):
        D, B, DUE, PAID, SP = self.D, self.B, self.DUE, self.PAID, self.SPEND
        w = lambda M, k: M[:, max(0, t - k + 1) : t + 1]
        with np.errstate(all="ignore"):
            f = {}
            f["dpd"] = D[:, t]
            for k in (3, 6, 12):
                f[f"dpd_max_{k}"] = np.nanmax(np.where(np.isnan(w(D, k)), -1, w(D, k)), axis=1)
            for k in (6, 12):
                f[f"late_cnt_{k}"] = np.nansum(w(D, k) > 0, axis=1)
            f["dpd_d1"] = D[:, t] - (D[:, t - 1] if t >= 1 else np.nan)
            f["dpd_d3"] = D[:, t] - (D[:, t - 3] if t >= 3 else np.nan)
            hist = D[:, : t + 1]
            f["ever_90"] = (np.nan_to_num(hist, nan=0) >= 90).any(axis=1).astype(float)
            late = np.nan_to_num(hist, nan=0) > 0
            f["months_since_late"] = np.where(late.any(axis=1), np.argmax(late[:, ::-1], axis=1), 99)
            f["months_on_book"] = (~np.isnan(hist)).sum(axis=1)
            lim = np.where(self.limit > 0, self.limit, np.nan)
            f["balance"] = B[:, t]
            f["limit"] = self.limit
            util = B / lim[:, None]
            f["util"] = util[:, t]
            f["util_d3"] = util[:, t] - (util[:, t - 3] if t >= 3 else np.nan)
            f["util_mean_6"] = np.nanmean(w(util, 6), axis=1)
            f["bal_ratio_3"] = B[:, t] / (B[:, t - 3] if t >= 3 else np.nan)
            pr = np.clip(PAID / np.where(DUE > 0, DUE, np.nan), 0, 5)
            f["pay_ratio"] = pr[:, t]
            f["pay_ratio_mean_3"] = np.nanmean(w(pr, 3), axis=1)
            f["pay_ratio_min_6"] = np.nanmin(np.where(np.isnan(w(pr, 6)), 9, w(pr, 6)), axis=1)
            f["short_pay_cnt_6"] = np.nansum(w(pr, 6) < 0.99, axis=1)
            f["due_to_limit"] = DUE[:, t] / lim
            f["spend_mean_3"] = np.nanmean(w(SP, 3), axis=1)
            f["spend_to_limit"] = f["spend_mean_3"] / lim
            f["spend_trend"] = f["spend_mean_3"] - np.nanmean(
                SP[:, max(0, t - 5) : max(1, t - 2)], axis=1
            )
            a = self.acc
            f["annual_rate"] = a["annual_rate"].to_numpy(float)
            f["tenor_months"] = a["tenor_months"].to_numpy(float)
            f["installment_to_limit"] = a["installment"].to_numpy(float) / lim
            snap = pd.Period(self.months[t], "M")
            f["months_open"] = np.array(
                [(snap - m).n if pd.notna(m) else np.nan for m in self.open_month], float
            )
            c = self.cust
            for col in ("age", "monthly_salary", "tenure_years"):
                f[col] = c[col].to_numpy(float)
            # customer's own monthly banking (debit account)
            SAL, EB, DSP, CASH, DC = (
                self._cust_mat(M) for M in (self.SAL, self.EB, self.DS, self.CASH, self.DC)
            )
            prev_sal = (
                np.nanmean(SAL[:, max(0, t - 6) : t], axis=1)
                if t >= 1
                else np.full(len(self.ids), np.nan)
            )
            f["salary_now"] = SAL[:, t]
            f["salary_drop"] = SAL[:, t] / prev_sal
            f["no_salary_3"] = np.nansum(w(SAL, 3) <= 0, axis=1)
            f["end_balance"] = EB[:, t]
            f["end_balance_d3"] = EB[:, t] - (EB[:, t - 3] if t >= 3 else np.nan)
            f["cash_to_salary_3"] = np.nanmean(w(CASH, 3), axis=1) / np.where(
                prev_sal > 0, prev_sal, np.nan
            )
            f["debit_spend_3"] = np.nanmean(w(DSP, 3), axis=1)
            f["debit_count_trend"] = (
                DC[:, t] - np.nanmean(DC[:, max(0, t - 6) : t], axis=1) if t >= 1 else np.nan
            )
            f["installment_to_salary"] = a["installment"].to_numpy(float) / c["monthly_salary"].to_numpy(
                float
            )
        # Six-month risk depends on how long the loan remains exposed and whether
        # recent payment stress is unusual for this particular account.
        with np.errstate(divide="ignore", invalid="ignore"):
            f["early_months_remaining"] = f["tenor_months"] - f["months_open"]
            installment = a["installment"].to_numpy(float)
            f["early_installments_left"] = B[:, t] / np.where(installment > 0, installment, np.nan)
            salary = np.where(f["monthly_salary"] > 0, f["monthly_salary"], np.nan)
            sal_hist = w(SAL, 6) / salary[:, None]
            f["early_salary_fraction"] = sal_hist[:, -1]
            f["early_salary_fraction_3"] = np.nanmean(sal_hist[:, -3:], axis=1)
            f["early_deposit_to_salary"] = EB[:, t] / salary
            f["early_due_to_salary"] = DUE[:, t] / salary
            f["early_pay_ratio_previous"] = pr[:, t - 1] if t else np.nan
            f["early_pay_ratio_mean_6"] = np.nanmean(w(pr, 6), axis=1)
            f["early_util_peak_6"] = np.nanmax(w(util, 6), axis=1)
            observed = np.isfinite(hist).sum(axis=1)
            f["early_prior_late_rate"] = late.sum(axis=1) / np.where(observed > 0, observed, np.nan)
        if cashflow:
            # Compare current behavior with this customer's own preceding months.
            with np.errstate(divide="ignore", invalid="ignore"):
                for name, matrix in (
                    ("cash", CASH),
                    ("debit", DSP),
                    ("activity", DC),
                    ("deposit", EB),
                    ("salary", SAL),
                    ("card_spend", SP),
                ):
                    recent = np.nanmean(w(matrix, 2), axis=1)
                    past = matrix[:, max(0, t - 7) : max(0, t - 1)]
                    usual = np.nanmean(past, axis=1) if past.shape[1] else np.full(len(self.ids), np.nan)
                    f[f"flow_{name}_change"] = recent / np.where(usual > 0, usual, np.nan)
                f["flow_cash_fraction"] = CASH[:, t] / np.where(
                    CASH[:, t] + DSP[:, t] > 0, CASH[:, t] + DSP[:, t], np.nan
                )
                f["flow_net_income"] = (SAL[:, t] - CASH[:, t] - DSP[:, t]) / salary
                f["flow_debit_ticket"] = DSP[:, t] / np.where(DC[:, t] > 0, DC[:, t], np.nan) / salary
                f["flow_cash_income"] = CASH[:, t] / salary
                f["flow_debit_income"] = DSP[:, t] / salary
                f["flow_liquidity_change"] = f["end_balance_d3"] / salary
                due_now = DUE[:, t]
                f["flow_reserve_to_due"] = EB[:, t] / np.where(due_now > 0, due_now, np.nan)
                f["flow_spend_limit_now"] = SP[:, t] / lim
                last_six = w(pr, 6)
                for threshold in (0.05, 0.8):
                    f[f"flow_underpaid_{threshold}"] = np.sum(last_six < threshold, axis=1)
                f["flow_salary_low_count"] = np.sum(sal_hist < 0.8, axis=1)
                f["flow_recovered"] = np.sum((hist[:, :-1] > 0) & (hist[:, 1:] == 0), axis=1)
                f["flow_late_starts"] = np.sum((hist[:, :-1] == 0) & (hist[:, 1:] > 0), axis=1)
        df = pd.DataFrame(f)
        # same customer, same month: other accounts' lateness and total utilisation
        cur = pd.DataFrame(
            {
                "c": self.cust_of,
                "dpd": np.nan_to_num(D[:, t], nan=np.nan),
                "bal": B[:, t],
                "lim": self.limit,
                "late": (np.nan_to_num(D[:, t], nan=0) > 0).astype(float),
                "alive": ~np.isnan(D[:, t]),
            }
        )
        cur = cur[cur["alive"]]
        g = cur.groupby("c")
        agg = pd.DataFrame(
            {
                "cust_n_accounts": g.size(),
                "cust_max_dpd": g["dpd"].max(),
                "cust_late_all": g["late"].sum(),
                "cust_util": g["bal"].sum() / g["lim"].sum().where(lambda s: s > 0),
            }
        )
        df = pd.concat([df, agg.reindex(self.cust_of).reset_index(drop=True)], axis=1)
        df["cust_late_other"] = df["cust_late_all"] - (np.nan_to_num(D[:, t], nan=0) > 0)
        df = df.drop(columns="cust_late_all")
        df["product"] = self.acc["product"].astype(str).to_numpy()
        for col in ("employer_type", "segment"):
            df[col] = c[col].astype(str).to_numpy()
        df.insert(0, "account_id", self.ids)
        return df


def model_columns(df):
    drop = {"account_id", "txn_id", "ts", "is_fraud", "default_6m", "exposure_kwd", "snapshot"}
    return [c for c in df.columns if c not in drop]


def to_matrix(df, cols, cats, levels):
    """Categoricals as fixed integer codes (levels learned in training; unseen -> -1 -> treated as missing)."""
    X = df[cols].copy()
    for c in cats:
        if c in X:
            X[c] = pd.Categorical(X[c].astype(str), categories=levels[c]).codes.astype(float)
            X.loc[X[c] < 0, c] = np.nan
    return X.astype(float)

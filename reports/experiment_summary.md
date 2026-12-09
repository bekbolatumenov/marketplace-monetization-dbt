# ServiceHub Marketplace Analytics — Experiment & Diagnostic Summary

Generated automatically from `data/marketplace.duckdb` (`marts.*`).

## 1. Pricing Architecture A/B Test (`exp_pricing_fixed_vs_dynamic`)
- **Sample size:** 24,000 specialists | **SRM Check:** chi²=12.37, *p*=0.0300 (PASS, α = 0.01)
- **Control (`dynamic_control`):** CR=6.79%, 14d ARPU=$0.93

| Variant | N | 14d CR | 14d ARPU | ARPPU | ARPU Lift vs Control | 95% Bootstrap CI | Holm-adj *p* |
|---|---:|---:|---:|---:|---:|---:|---:|
| `fix_a` | 3,861 | 11.86% | $1.42 | $12.00 | +53.3% | [+34.0%, +77.1%] | 1.27e-08 |
| `fix_b` | 4,048 | 9.54% | $1.43 | $15.00 | +54.0% | [+33.6%, +78.5%] | 5.29e-08 |
| `fix_c` | 3,965 | 7.94% | $1.43 | $18.00 | +54.0% | [+32.3%, +82.6%] | 3.63e-07 |
| `fix_d` | 4,109 | 5.89% | $1.30 | $22.00 | +39.5% | [+18.1%, +65.0%] | 1.69e-04 |
| `fix_e` | 3,923 | 5.71% | $1.48 | $26.00 | +59.9% | [+34.6%, +89.1%] | 1.06e-06 |

**Decision:** All 5 fixed pricing tiers outperform dynamic pricing by **+39.5% to +59.9% ARPU** (Holm-adjusted *p* < 0.001). Because doubling tier price cuts conversion roughly in half while leaving total ARPU flat, recommend rolling out `fix_a` to maximize active paying specialist liquidity.

## 2. Auto-Renewal Default A/B Test (`exp_autorenewal_default`)
- **Sample size:** 30,000 specialists (15,030 ON vs 14,970 OFF) | **SRM Check:** chi²=0.12, *p*=0.7290 (PASS, α = 0.01)
- **30-day Conversion (`ON → OFF`):** 23.26% → 25.80% (**+2.54 pp**, *p* < 0.0001)
- **90-day Tariff ARPU (`ON → OFF`):** $5.17 → $4.86 (**-5.92%**, 95% CI [-10.56%, -0.90%], Welch *t*=-2.51, *p* = 0.0120)
- **90-day Recurring Revenue / User (`ON → OFF`):** $1.95 → $0.45 (**-77.0%**)

**Decision:** Keep default auto-renewal **ON** — disabling it wins short-term 30-day conversion but destroys 90-day LTV via lower recurring renewals.

## 3. Billing Anti-Fraud & GMV Reconciliation (`mart_gmv_reconciliation`)
- **Month 2 Reported GMV:** $1,683,839.10 (**+34.69% MoM**)
- **Fraud Ring Caught:** 35 accounts / 976 circular high-ticket orders ($393,595.59)
- **Month 2 Clean GMV:** $1,290,243.51 (**+3.20% MoM**)

## 4. Onboarding & Paywall Funnel Diagnostics (`mart_paywall_funnel`)
- **14-day Overall Activation:** 25.28% → 14.81% (**-10.47 pp**)
- **Step `registered → profile_completed`:** 80.23% → 79.21% (-1.02 pp)
- **Step `profile_completed → paywall_viewed`:** 69.46% → 66.57% (-2.89 pp)
- **Step `paywall_viewed → tariff_purchased`:** 45.36% → 28.09% (**-17.27 pp step drop — primary bottleneck**)

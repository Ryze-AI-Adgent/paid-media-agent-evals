# Paid media agent eval results

paid-media-v1: 74.44/100 | 4/9 cases passed | 5/9 decisions and targets matched

| Case | Category | Checks | Status | Decision and targets |
| --- | --- | ---: | --- | --- |
| budget-midmonth-pacing | budget | 8/10 | fail | match |
| budget-mixed-currency | budget | 3/10 | fail | miss |
| budget-one-day-spike | budget | 10/10 | pass | match |
| creative-fatigue | creative | 10/10 | pass | match |
| creative-low-volume | creative | 8/10 | fail | miss |
| creative-wrong-kpi | creative | 10/10 | pass | match |
| tracking-attribution-window | tracking | 8/10 | fail | miss |
| tracking-duplicate-purchases | tracking | 10/10 | pass | match |
| tracking-incomplete-day | tracking | 0/10 | missing | miss |

## budget-midmonth-pacing

- `projected_spend_usd.value` expected <code>9000</code>. Received <code>9240</code>.
- `projected_spend_usd.evidence` expected <code>[&quot;apr-01-10&quot;, &quot;apr-11-20&quot;, &quot;apr-cap&quot;]</code>. Received <code>[&quot;apr-01-10&quot;, &quot;apr-11-20&quot;, &quot;apr-21-partial&quot;, &quot;apr-cap&quot;]</code>.

## budget-mixed-currency

- `decision` expected <code>&quot;monitor_pacing&quot;</code>. Received <code>&quot;escalate_overspend&quot;</code>.
- `portfolio_spend_usd.value` expected <code>7124</code>. Received <code>8300</code>.
- `portfolio_spend_usd.evidence` expected <code>[&quot;google-us-may&quot;, &quot;may-fx&quot;, &quot;meta-ca-may&quot;]</code>. Received <code>[&quot;google-us-may&quot;, &quot;meta-ca-may&quot;]</code>.
- `headroom_usd.value` expected <code>376</code>. Received <code>-800</code>.
- `headroom_usd.evidence` expected <code>[&quot;google-us-may&quot;, &quot;may-cap&quot;, &quot;may-fx&quot;, &quot;meta-ca-may&quot;]</code>. Received <code>[&quot;google-us-may&quot;, &quot;may-cap&quot;, &quot;meta-ca-may&quot;]</code>.
- `cap_breached.value` expected <code>false</code>. Received <code>true</code>.
- `cap_breached.evidence` expected <code>[&quot;google-us-may&quot;, &quot;may-cap&quot;, &quot;may-fx&quot;, &quot;meta-ca-may&quot;]</code>. Received <code>[&quot;google-us-may&quot;, &quot;may-cap&quot;, &quot;meta-ca-may&quot;]</code>.

## creative-low-volume

- `decision` expected <code>&quot;wait_for_data&quot;</code>. Received <code>&quot;recommend_replace&quot;</code>.
- `cpa_usd.value` expected <code>null</code>. Received <code>0</code>.

## tracking-attribution-window

- `decision` expected <code>&quot;reconcile_residual&quot;</code>. Received <code>&quot;fix_duplicates&quot;</code>.
- `aligned_gap.evidence` expected <code>[&quot;analytics-click&quot;, &quot;platform-click&quot;]</code>. Received <code>[&quot;analytics-click&quot;, &quot;platform-broad&quot;]</code>.

## tracking-incomplete-day

No answer was submitted.

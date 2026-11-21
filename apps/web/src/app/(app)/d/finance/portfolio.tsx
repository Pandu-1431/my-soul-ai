"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { deptApi } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import { DISCLAIMER, formatMoney, formatPercent } from "./finance";
import { checkTxn, financialYear, formatDay, isStale, show, type TxnForm, txnData, txnTitle } from "./invest";

const finance = deptApi("finance");

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function money(value: string | null | undefined): string {
  return value === null || value === undefined ? "—" : formatMoney(value);
}

const EMPTY_TXN: TxnForm = {
  asset_type: "equity",
  side: "buy",
  symbol: "",
  scheme_code: "",
  units: "",
  price: "",
  charges: "",
  trade_date: "",
  account: "",
};

function AddTxn({ onSaved }: { onSaved: () => void }) {
  const [form, setForm] = useState<TxnForm>(EMPTY_TXN);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (changes: Partial<TxnForm>) => setForm({ ...form, ...changes });

  async function submit(event: FormEvent) {
    event.preventDefault();
    const problem = checkTxn(form);
    if (problem) {
      setError(problem);
      return;
    }
    setBusy(true);
    setError("");
    try {
      await finance.create({ kind: "txn", title: txnTitle(form), data: txnData(form) });
      setForm({ ...EMPTY_TXN, asset_type: form.asset_type, account: form.account });
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <div className="grid grid-cols-2 gap-3">
        <Field label="Asset type">
          <select
            className={inputClass}
            value={form.asset_type}
            onChange={(e) => set({ asset_type: e.target.value as TxnForm["asset_type"] })}
          >
            <option value="equity">Equity (NSE)</option>
            <option value="etf">ETF (NSE)</option>
            <option value="mf">Mutual fund (AMFI)</option>
            <option value="gold">Gold</option>
            <option value="fd">FD</option>
            <option value="other">Other</option>
          </select>
        </Field>
        <Field label="Side">
          <select className={inputClass} value={form.side} onChange={(e) => set({ side: e.target.value as TxnForm["side"] })}>
            <option value="buy">Buy</option>
            <option value="sell">Sell</option>
            <option value="dividend">Dividend</option>
            <option value="charge">Charge</option>
          </select>
        </Field>
        {form.asset_type === "mf" ? (
          <Field label="AMFI scheme code">
            <Input inputMode="numeric" value={form.scheme_code} onChange={(e) => set({ scheme_code: e.target.value })} placeholder="120503" />
          </Field>
        ) : (
          <Field label={form.asset_type === "equity" || form.asset_type === "etf" ? "NSE symbol" : "Label"}>
            <Input maxLength={20} value={form.symbol} onChange={(e) => set({ symbol: e.target.value })} placeholder="INFY" />
          </Field>
        )}
        <Field label="Trade date">
          <Input type="date" value={form.trade_date} onChange={(e) => set({ trade_date: e.target.value })} />
        </Field>
        <Field label="Units">
          <Input inputMode="decimal" value={form.units} onChange={(e) => set({ units: e.target.value })} />
        </Field>
        <Field label="Price per unit (₹)">
          <Input inputMode="decimal" value={form.price} onChange={(e) => set({ price: e.target.value })} />
        </Field>
        <Field label="Charges (₹)">
          <Input inputMode="decimal" value={form.charges} onChange={(e) => set({ charges: e.target.value })} placeholder="0" />
        </Field>
        <Field label="Account">
          <Input maxLength={200} value={form.account} onChange={(e) => set({ account: e.target.value })} placeholder="Demat / folio" />
        </Field>
      </div>
      <p className="text-xs text-muted">
        Dividend or charge: amount = units × price (e.g. units 1, price = the amount). Splits and bonuses are not automatic:
        record an adjusting transaction.
      </p>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Add transaction"}
      </Button>
    </form>
  );
}

type TxnData = { side: string; units: string; price: string; trade_date: string; symbol?: string; scheme_code?: number };

function Ledger({ version, onChange }: { version: number; onChange: () => void }) {
  const list = useApi(() => finance.list<TxnData>({ kind: "txn" }), String(version));
  const [error, setError] = useState("");
  async function remove(id: number, title: string) {
    if (!window.confirm(`Delete the transaction "${title}"?`)) return;
    try {
      await finance.remove(id);
      onChange();
    } catch (err) {
      setError(message(err, "Could not delete"));
    }
  }
  return (
    <details className="mt-3">
      <summary className="cursor-pointer text-sm text-muted">Transactions ({list.data?.length ?? 0})</summary>
      <ErrorText>{list.error || error}</ErrorText>
      <ul className="mt-2 flex flex-col divide-y divide-border">
        {list.data?.map((t) => (
          <li key={t.id} className="flex items-center gap-2 py-2 text-sm">
            <span className="min-w-0 flex-1 break-words">
              {formatDay(t.data.trade_date)} · {t.title} @ {formatMoney(t.data.price)}
            </span>
            <Button variant="ghost" onClick={() => void remove(t.id, t.title)} aria-label={`Delete ${t.title}`}>
              Delete
            </Button>
          </li>
        ))}
      </ul>
    </details>
  );
}

function Realised({ version }: { version: number }) {
  const [fy, setFy] = useState(() => financialYear(new Date()));
  const data = useApi(
    () => unwrap(api.GET("/api/d/finance/portfolio/realised", { params: { query: { fy } } })),
    `${fy}#${version}`,
  );
  return (
    <details className="mt-3">
      <summary className="cursor-pointer text-sm text-muted">Realised gains (FIFO) by financial year</summary>
      <div className="mt-2 flex items-center gap-2">
        <Input aria-label="Financial year" value={fy} onChange={(e) => setFy(e.target.value)} className="w-28" placeholder="2026-27" />
      </div>
      <ErrorText>{data.error}</ErrorText>
      {data.data && (
        <div className="mt-2 flex flex-col gap-2 text-sm">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Stat label="Short term" value={money(data.data.short_term_gain)} />
            <Stat label="Long term" value={money(data.data.long_term_gain)} />
            <Stat label="Other assets" value={money(data.data.other_gain)} />
            <Stat label="Dividends" value={money(data.data.dividends)} />
          </div>
          {data.data.lots.length === 0 ? (
            <Empty>No sales in {data.data.fy}.</Empty>
          ) : (
            <ul className="flex flex-col divide-y divide-border">
              {data.data.lots.map((lot, i) => (
                <li key={i} className="py-1">
                  {lot.label}: {lot.units} units, bought {formatDay(lot.buy_date)}, sold {formatDay(lot.sell_date)} ({lot.held_days}{" "}
                  days{lot.term ? `, ${lot.term} term` : ""}) → gain {formatMoney(lot.gain)}
                </li>
              ))}
            </ul>
          )}
          <p className="text-xs text-warning">{data.data.note}</p>
        </div>
      )}
    </details>
  );
}

export function Portfolio() {
  const [version, setVersion] = useState(0);
  const reload = () => setVersion((v) => v + 1);
  const data = useApi(() => unwrap(api.GET("/api/d/finance/portfolio")), String(version));
  const [refresh, setRefresh] = useState<Schemas["RefreshOut"] | null>(null);
  const [refreshError, setRefreshError] = useState("");
  const [busy, setBusy] = useState(false);
  const p = data.data;

  async function doRefresh(force: boolean) {
    setBusy(true);
    setRefreshError("");
    try {
      setRefresh(await unwrap(api.POST("/api/d/finance/prices/refresh", { params: { query: { force } } })));
      reload();
    } catch (err) {
      setRefreshError(message(err, "Could not refresh prices"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card
      title="Portfolio"
      action={
        <Button variant="ghost" onClick={() => void doRefresh(false)} disabled={busy}>
          {busy ? "Refreshing…" : "Refresh prices"}
        </Button>
      }
    >
      <ErrorText>{data.error || refreshError}</ErrorText>
      {refresh && (
        <div className="mb-3 rounded-lg bg-background p-3 text-xs">
          <p>{refresh.message}</p>
          {!refresh.refreshed && refresh.message.includes("Weekly") && (
            <Button variant="ghost" className="mt-1" onClick={() => void doRefresh(true)} disabled={busy}>
              Refresh anyway
            </Button>
          )}
        </div>
      )}
      {data.loading && !p && <Spinner />}
      {p && (
        <>
          <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
            <Stat label="Market value" value={<span className="break-all">{formatMoney(p.totals.market_value)}</span>} />
            <Stat label="Cost (priced)" value={<span className="break-all">{formatMoney(p.totals.priced_cost)}</span>} />
            <Stat label="Unrealised" value={<span className="break-all">{formatMoney(p.totals.unrealised)}</span>} />
            <Stat
              label="XIRR"
              value={p.xirr_percent === null ? "—" : formatPercent(p.xirr_percent)}
              hint={p.xirr_percent === null ? p.xirr_note : undefined}
            />
          </div>
          <p className={cx("mt-2 text-xs", isStale(p.stale_days) ? "font-semibold text-warning" : "text-muted")}>
            {p.prices_as_of
              ? `Prices as of ${formatDay(p.prices_as_of)} (end of day, AMFI/NSE).`
              : "No prices yet: press Refresh prices (weekly is plenty)."}
            {isStale(p.stale_days) && ` Stale: ${p.stale_days} days old.`}
          </p>
          {p.unpriced.length > 0 && (
            <p className="text-xs text-muted">No price for: {p.unpriced.join(", ")} (left out of value and XIRR).</p>
          )}
          {p.holdings.length === 0 ? (
            <Empty>No holdings yet. Add your first transaction below.</Empty>
          ) : (
            <>
              {/* Phone: cards. Wider screens: a table. */}
              <ul className="mt-3 flex flex-col gap-2 md:hidden">
                {p.holdings.map((h) => (
                  <li key={h.key} className="rounded-lg border border-border p-3 text-sm">
                    <div className="flex justify-between gap-2">
                      <span className="font-mono font-semibold break-all">{h.label}</span>
                      <span className="text-muted">{show(h.weight_percent, "%")}</span>
                    </div>
                    <div className="mt-1 grid grid-cols-2 gap-x-2 text-xs">
                      <span className="text-muted">Units</span>
                      <span>{h.units}</span>
                      <span className="text-muted">Avg cost</span>
                      <span>{formatMoney(h.avg_cost)}</span>
                      <span className="text-muted">Last ({formatDay(h.price_as_of)})</span>
                      <span>{money(h.last_price)}</span>
                      <span className="text-muted">Value</span>
                      <span>{money(h.market_value)}</span>
                      <span className="text-muted">Unrealised</span>
                      <span>{money(h.unrealised)}</span>
                    </div>
                  </li>
                ))}
              </ul>
              <table className="mt-3 hidden w-full text-sm md:table">
                <thead className="text-left text-xs text-muted">
                  <tr>
                    <th className="py-1">Holding</th>
                    <th>Units</th>
                    <th>Avg cost</th>
                    <th>Last close</th>
                    <th>Value</th>
                    <th>Unrealised</th>
                    <th>Weight</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {p.holdings.map((h) => (
                    <tr key={h.key}>
                      <td className="py-1 font-mono">{h.label}</td>
                      <td>{h.units}</td>
                      <td>{formatMoney(h.avg_cost)}</td>
                      <td>
                        {money(h.last_price)} <span className="text-xs text-muted">{formatDay(h.price_as_of)}</span>
                      </td>
                      <td>{money(h.market_value)}</td>
                      <td>{money(h.unrealised)}</td>
                      <td>{show(h.weight_percent, "%")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
          <div className="mt-2 text-xs text-muted">
            Realised {formatMoney(p.totals.realised)} · Dividends {formatMoney(p.totals.dividends)} · Charges{" "}
            {formatMoney(p.totals.charges)}
          </div>
          <details className="mt-2 text-xs text-muted">
            <summary className="cursor-pointer">Formulas</summary>
            <ul className="mt-1 list-disc pl-5">
              {Object.entries(p.formulas).map(([name, formula]) => (
                <li key={name}>
                  {name}: {formula}
                </li>
              ))}
            </ul>
          </details>
        </>
      )}
      <Ledger version={version} onChange={reload} />
      <Realised version={version} />
      <details className="mt-3">
        <summary className="cursor-pointer text-sm font-medium">Add transaction</summary>
        <div className="mt-3">
          <AddTxn onSaved={reload} />
        </div>
      </details>
      <p className="mt-3 text-xs text-warning">{DISCLAIMER} Record keeping only: no trading, no intraday prices.</p>
    </Card>
  );
}

export function MarketTile() {
  const [gsec, setGsec] = useState("");
  const valid = /^\d{1,2}(\.\d{1,4})?$/.test(gsec.trim());
  const query = valid ? { gsec_yield: gsec.trim() } : {};
  const data = useApi(
    () => unwrap(api.GET("/api/d/finance/market", { params: { query } })),
    valid ? gsec.trim() : "",
  );
  const m = data.data;

  return (
    <Card title={`Market context · ${m?.index ?? "Nifty 50"}`}>
      <ErrorText>{data.error}</ErrorText>
      {m && (
        <>
          <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
            <Stat label="P/E" value={show(m.pe)} hint={m.as_of ? `as of ${formatDay(m.as_of)}` : undefined} />
            <Stat label="Earnings yield" value={show(m.earnings_yield_percent, "%")} hint="100 / PE" />
            <Stat label="Yield gap vs G-Sec" value={show(m.yield_gap, " pp")} hint="earnings yield − G-Sec" />
            <Stat
              label="P/E percentile"
              value={show(m.pe_percentile, "%")}
              hint={`within ${m.history_n} stored reading${m.history_n === 1 ? "" : "s"}`}
            />
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted">
            <label htmlFor="gsec">10-year G-Sec yield (%), from RBI:</label>
            <Input id="gsec" inputMode="decimal" className="w-24" value={gsec} onChange={(e) => setGsec(e.target.value)} placeholder="6.5" />
          </div>
          <p className="mt-2 text-xs font-medium text-warning">{m.caption}</p>
          <p className="text-xs text-muted">P/B {show(m.pb)} · Dividend yield {show(m.div_yield, "%")}</p>
        </>
      )}
    </Card>
  );
}

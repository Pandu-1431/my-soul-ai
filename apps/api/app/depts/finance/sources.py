"""Free, keyless end-of-day price files (AMFI NAVs, NSE bhavcopy, Nifty index close).

Checked with real requests on 2026-11-20 (docs/professional/investor-founder.md §6).
Rules: end-of-day only (no intraday), every download is capped at 10 MB with a 20 s
timeout, missing files (holidays, weekends) walk back day by day, and parsers fail
loudly on a changed format instead of guessing. Exchange data is for personal use
only: it is cached as the owner's own price items and never republished.
Callers must not hold a DB transaction while calling these functions (commit first).
"""

import csv
import io
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

import httpx

AMFI_NAV_URL = "https://portal.amfiindia.com/spages/NAVAll.txt"
NSE_BHAVCOPY_URL = (
    "https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{ymd}_F_0000.csv.zip"
)
NSE_INDEX_URL = "https://nsearchives.nseindia.com/content/indices/ind_close_all_{dmy}.csv"
TIMEOUT_SECONDS = 20.0
MAX_BYTES = 10_000_000
WALK_BACK_DAYS = 5  # a holiday or weekend: try up to 5 earlier days
# NSE refuses requests without a browser-like User-Agent.
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) MySoulAI/1.0 personal learning"
INDEXES = ("Nifty 50",)


class SourceError(Exception):
    """A price file could not be fetched or parsed; the message is safe to show."""


@dataclass(frozen=True)
class Quote:
    close: Decimal
    as_of: date


@dataclass(frozen=True)
class IndexRow:
    close: Decimal
    as_of: date
    pe: Decimal | None
    pb: Decimal | None
    div_yield: Decimal | None


def http_client() -> httpx.Client:
    """Separate function so tests can swap in a simulated network."""
    return httpx.Client(follow_redirects=True, headers={"User-Agent": USER_AGENT})


def _number(text: str) -> Decimal | None:
    """'1,234.50' -> Decimal; 'N.A.', '-', '' -> None."""
    cleaned = text.strip().replace(",", "")
    if not cleaned:
        return None
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def fetch(url: str) -> bytes | None:
    """GET with a timeout and size cap. None for 404 (no file that day)."""
    try:
        with http_client() as http, http.stream("GET", url, timeout=TIMEOUT_SECONDS) as response:
            if response.status_code == 404:
                return None
            if response.status_code != 200:
                raise SourceError(f"{url} returned {response.status_code}")
            chunks: list[bytes] = []
            size = 0
            for chunk in response.iter_bytes():
                size += len(chunk)
                if size > MAX_BYTES:
                    raise SourceError(f"{url} is larger than {MAX_BYTES} bytes")
                chunks.append(chunk)
    except httpx.HTTPError as error:
        raise SourceError(f"{url} could not be fetched") from error
    return b"".join(chunks)


# AMFI


def parse_amfi_navall(text: str) -> dict[int, Quote]:
    """NAVAll.txt: ';'-separated rows under a header naming 'Scheme Code', 'Net Asset
    Value' and 'Date' (dd-Mon-yyyy); category and AMC lines in between are skipped,
    as are NAVs of 'N.A.'."""
    lines = text.splitlines()
    header_at = next((i for i, line in enumerate(lines) if line.startswith("Scheme Code")), None)
    if header_at is None:
        raise SourceError("AMFI file has no 'Scheme Code' header: format changed?")
    header = [h.strip() for h in lines[header_at].split(";")]
    try:
        code_i = header.index("Scheme Code")
        nav_i = header.index("Net Asset Value")
        date_i = header.index("Date")
    except ValueError as error:
        raise SourceError("AMFI header is missing a column: format changed?") from error
    quotes: dict[int, Quote] = {}
    for line in lines[header_at + 1 :]:
        cells = line.split(";")
        if len(cells) != len(header) or not cells[code_i].strip().isdigit():
            continue  # blank, category or AMC line
        nav = _number(cells[nav_i])
        try:
            day = datetime.strptime(cells[date_i].strip(), "%d-%b-%Y").date()
        except ValueError:
            continue
        if nav is not None and nav > 0:
            quotes[int(cells[code_i])] = Quote(nav, day)
    if not quotes:
        raise SourceError("AMFI file had no readable NAVs: format changed?")
    return quotes


def fetch_amfi() -> dict[int, Quote]:
    raw = fetch(AMFI_NAV_URL)
    if raw is None:
        raise SourceError("AMFI NAV file not found")
    return parse_amfi_navall(raw.decode("utf-8", errors="replace"))


# NSE equity bhavcopy (UDiFF)

SERIES_PREFERENCE = ("EQ", "BE", "BZ", "SM", "ST")


def _unzip_csv(raw: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if not names:
                raise SourceError("NSE bhavcopy zip has no CSV")
            info = archive.getinfo(names[0])
            if info.file_size > MAX_BYTES:
                raise SourceError("NSE bhavcopy CSV is too large")
            return archive.read(names[0]).decode("utf-8", errors="replace")
    except zipfile.BadZipFile as error:
        raise SourceError("NSE bhavcopy is not a valid zip") from error


def parse_nse_bhavcopy(text: str) -> dict[str, Quote]:
    """UDiFF CSV: TradDt (yyyy-mm-dd), TckrSymb, SctySrs, ClsPric. Where a symbol trades
    in several series, EQ wins over BE and the others."""
    reader = csv.DictReader(io.StringIO(text))
    needed = {"TradDt", "TckrSymb", "SctySrs", "ClsPric"}
    if not reader.fieldnames or not needed <= {f.strip() for f in reader.fieldnames}:
        raise SourceError("NSE bhavcopy columns changed")
    best: dict[str, tuple[int, Quote]] = {}
    for row in reader:
        row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        close = _number(row["ClsPric"])
        try:
            day = date.fromisoformat(row["TradDt"])
        except ValueError:
            continue
        if close is None or close <= 0:
            continue
        series = row["SctySrs"]
        rank = SERIES_PREFERENCE.index(series) if series in SERIES_PREFERENCE else 99
        symbol = row["TckrSymb"].upper()
        if symbol not in best or rank < best[symbol][0]:
            best[symbol] = (rank, Quote(close, day))
    if not best:
        raise SourceError("NSE bhavcopy had no readable prices")
    return {symbol: quote for symbol, (_, quote) in best.items()}


def fetch_nse(today: date) -> tuple[dict[str, Quote], date] | None:
    """The latest bhavcopy on or before `today`, walking back up to 5 days."""
    for back in range(WALK_BACK_DAYS + 1):
        day = today - timedelta(days=back)
        raw = fetch(NSE_BHAVCOPY_URL.format(ymd=day.strftime("%Y%m%d")))
        if raw is not None:
            return parse_nse_bhavcopy(_unzip_csv(raw)), day
    return None


# Nifty indices (close, P/E, P/B, dividend yield)


def parse_index_close(text: str) -> dict[str, IndexRow]:
    """ind_close_all CSV: Index Name, Index Date (dd-mm-yyyy), Closing Index Value,
    P/E, P/B, Div Yield."""
    reader = csv.DictReader(io.StringIO(text))
    needed = {"Index Name", "Index Date", "Closing Index Value", "P/E", "P/B", "Div Yield"}
    if not reader.fieldnames or not needed <= {f.strip() for f in reader.fieldnames}:
        raise SourceError("Index file columns changed")
    rows: dict[str, IndexRow] = {}
    for raw_row in reader:
        row = {k.strip(): (v or "").strip() for k, v in raw_row.items() if k}
        close = _number(row["Closing Index Value"])
        try:
            day = datetime.strptime(row["Index Date"], "%d-%m-%Y").date()
        except ValueError:
            continue
        if close is None or close <= 0:
            continue
        rows[row["Index Name"]] = IndexRow(
            close, day, _number(row["P/E"]), _number(row["P/B"]), _number(row["Div Yield"])
        )
    return rows


def fetch_indices(today: date) -> tuple[dict[str, IndexRow], date] | None:
    for back in range(WALK_BACK_DAYS + 1):
        day = today - timedelta(days=back)
        raw = fetch(NSE_INDEX_URL.format(dmy=day.strftime("%d%m%Y")))
        if raw is not None:
            return parse_index_close(raw.decode("utf-8", errors="replace")), day
    return None

"""Read-only Aalto ZIP inspection. Run with python -m ml.preprocessing.inspect_dataset."""
import hashlib
import json
import random
import re
import resource
import sys
import zipfile
import zlib
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

import psutil
from tqdm import tqdm

from ml import config as cfg

BASE = "Keystrokes/files/"
REPORT = cfg.REPORTS / "dataset_inspection.json"
PROCESS = psutil.Process()


def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)


def guard():
    if max(peak(), PROCESS.memory_info().rss) > cfg.MEMORY_LIMIT_BYTES:
        raise MemoryError("Inspection exceeded memory budget")


def inventory(z):
    files = {}
    other = []
    for member in z.infolist():
        match = re.fullmatch(BASE + r"(\d+)_keystrokes\.txt", member.filename)
        if match:
            uid = int(match[1])
            if uid in files:
                raise ValueError("Duplicate participant filename ID")
            files[uid] = member
        elif not member.is_dir():
            other.append(member.filename)
    return files, other


def integrity(z):
    start = perf_counter()
    digest = hashlib.sha256()
    size = cfg.ARCHIVE.stat().st_size
    with cfg.ARCHIVE.open("rb") as source, tqdm(total=size, unit="B", unit_scale=True,
                                                desc="SHA-256", mininterval=3) as bar:
        while block := source.read(2**20):
            digest.update(block)
            bar.update(len(block))
    errors = []
    members = z.infolist()
    for index, info in enumerate(tqdm(members, desc="CRC", mininterval=5)):
        try:
            with z.open(info) as stream:
                length = 0
                while chunk := stream.read(2**20):
                    length += len(chunk)
                if length != info.file_size:
                    raise EOFError
        except (OSError, EOFError, RuntimeError, zipfile.BadZipFile, zlib.error) as exc:
            errors.append(dict(index=index, error=type(exc).__name__))
        if index % 500 == 0:
            guard()
    files, other = inventory(z)
    return dict(sha256=digest.hexdigest(), archive_bytes=size, entries=len(members),
                compressed_payload_bytes=sum(m.compress_size for m in members),
                uncompressed_bytes=sum(m.file_size for m in members),
                directories=[m.filename for m in members if m.is_dir()],
                participant_files=len(files), supporting_files=other, errors=errors,
                checked=len(members), elapsed_s=perf_counter()-start)


def save(result):
    REPORT.parent.mkdir(exist_ok=True)
    temp = REPORT.with_suffix(".tmp")
    temp.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    temp.replace(REPORT)


def metadata(z, files):
    with z.open(BASE + "metadata_participants.txt") as stream:
        names = stream.readline().decode().strip().split("\t")
        ids = set()
        rows = bad = duplicates = 0
        for line in stream:
            rows += 1
            fields = line.rstrip(b"\r\n").split(b"\t")
            if len(fields) != len(names) or not fields[0].isdigit():
                bad += 1
                continue
            uid = int(fields[0])
            duplicates += uid in ids
            ids.add(uid)
    return dict(columns=names, rows=rows, malformed=bad, duplicate_ids=duplicates,
                files_without_metadata=len(files.keys()-ids), metadata_without_file=len(ids-files.keys()))


def describe(values):
    import numpy as np
    if not values:
        return {"n": 0}
    percentiles = [0, 1, 5, 25, 50, 75, 95, 99, 100]
    labels = "min p01 p05 p25 median p75 p95 p99 max".split()
    return dict(n=len(values), mean=float(np.mean(values)), std=float(np.std(values)),
                **dict(zip(labels, map(float, np.percentile(values, percentiles)))))


def sample(z, files):
    import pyarrow as pa
    import pyarrow.parquet as pq

    columns = "PARTICIPANT_ID TEST_SECTION_ID SENTENCE USER_INPUT KEYSTROKE_ID PRESS_TIME RELEASE_TIME LETTER KEYCODE".split()
    numeric = (0, 1, 4, 5, 6, 8)
    types = {name: "int64" if i in numeric else "text" for i, name in enumerate(columns)}
    missing = dict.fromkeys(columns, 0)
    counts = Counter(dict.fromkeys("""rows malformed bad_utf8_files bad_utf8_rows duplicates
        repeated_key_ids invalid_numeric invalid_timestamp negative_hold zero_hold hold_gt_1000
        iki_gt_2000 overlap press_ties press_reversals owner_mismatch repeated_prompt_sections
        files_with_repeated_prompt empty_files""".split(), 0))
    values = defaultdict(list)
    selected = random.Random(cfg.RANDOM_SEED).sample(sorted(files), min(1000, len(files)))
    buffer = []
    parquet_bytes = 0

    def flush():
        table = pa.table({columns[i]: pa.array(v, type=pa.int64())
                          for i, v in zip(numeric, zip(*buffer))})
        sink = pa.BufferOutputStream()
        pq.write_table(table, sink, compression="zstd")
        buffer.clear()
        return sink.tell()

    start = perf_counter()
    for uid in tqdm(selected, desc="Participant EDA", mininterval=1):
        guard()
        sections = defaultdict(list)
        prompts = {}
        seen, keys = set(), set()
        bad_encoding = False
        with z.open(files[uid]) as stream:
            if stream.readline().decode().rstrip("\r\n").split("\t") != columns:
                raise ValueError("Unexpected event header")
            for raw in stream:
                counts["rows"] += 1
                try:
                    raw.decode("utf8")
                except UnicodeDecodeError:
                    counts["bad_utf8_rows"] += 1
                    bad_encoding = True
                row = raw.rstrip(b"\r\n").split(b"\t")
                if len(row) != len(columns):
                    counts["malformed"] += 1
                    continue
                for name, field in zip(columns, row):
                    if field in (b"", b"NULL", b"\\N"):
                        missing[name] += 1
                record = tuple(row)
                counts["duplicates"] += record in seen
                seen.add(record)
                try:
                    event = tuple(int(row[i]) for i in numeric)
                except ValueError:
                    counts["invalid_numeric"] += 1
                    counts["invalid_timestamp"] += any(not row[i].isdigit() for i in (5, 6))
                    continue
                owner, section, key, down, up, code = event
                if owner != uid:
                    counts["owner_mismatch"] += 1
                    continue
                counts["repeated_key_ids"] += key in keys
                keys.add(key)
                if min(down, up) <= 0:
                    counts["invalid_timestamp"] += 1
                    continue
                if up < down:
                    counts["negative_hold"] += 1
                    continue
                hold = up-down
                counts["zero_hold"] += hold == 0
                counts["hold_gt_1000"] += hold > 1000
                values["hold_ms"].append(hold)
                sections[section].append((down, up))
                prompts.setdefault(section, row[2])
                buffer.append(event)
                if len(buffer) >= cfg.EVENT_BATCH_SIZE:
                    parquet_bytes += flush()
        counts["bad_utf8_files"] += bad_encoding
        counts["empty_files"] += not sections
        repeats = len(prompts)-len(set(prompts.values()))
        counts["repeated_prompt_sections"] += repeats
        counts["files_with_repeated_prompt"] += repeats > 0
        values["sections_per_file"].append(len(sections))
        values["events_per_file"].append(sum(map(len, sections.values())))
        for section, events in sections.items():
            values["events_per_section"].append(len(events))
            values["prompt_chars"].append(len(prompts[section].decode("utf8", "replace")))
            counts["press_reversals"] += sum(b[0]<a[0] for a,b in zip(events, events[1:]))
            events.sort(key=lambda e: e[0])
            duration = max(up for _, up in events)-events[0][0]
            if duration > 0:
                values["keys_per_min"].append(len(events)*60000/duration)
            for (down, up), (next_down, _) in zip(events, events[1:]):
                iki = next_down-down
                values["iki_ms"].append(iki)
                values["flight_ms"].append(next_down-up)
                counts["press_ties"] += iki == 0
                counts["iki_gt_2000"] += iki > 2000
                counts["overlap"] += next_down < up
    if buffer:
        parquet_bytes += flush()
    elapsed = perf_counter()-start
    stats = {name: describe(data) for name, data in values.items()}
    guard()
    factor = len(files)/len(selected)
    charts(dict(values=values, stats=stats, files=len(selected), missing=missing))
    return dict(seed=cfg.RANDOM_SEED, files=len(selected), types=types, missing=missing,
                quality=counts, stats=stats, benchmark=dict(seconds=elapsed, peak_rss_bytes=peak(),
                files_s=len(selected)/elapsed, events_s=len(values["hold_ms"])/elapsed,
                parquet_bytes=parquet_bytes, projected_seconds=elapsed*factor,
                projected_parquet_bytes=round(parquet_bytes*factor)))


def charts(sample_data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out = cfg.REPORTS / "eda"
    out.mkdir(exist_ok=True)
    plots = [
        ("hold_ms", "Key hold duration", "Milliseconds", 350),
        ("iki_ms", "Consecutive key presses", "Milliseconds between presses", 800),
        ("keys_per_min", "Typing speed by sentence", "Recorded keystrokes per minute", 700),
        ("events_per_file", "Keystrokes per participant", "Usable events", None),
        ("prompt_chars", "Presented sentence length", "Characters", None),
        ("missing", "Missing values by field", "Missing cells", None)]
    for name, title, label, limit in plots:
        fig, ax = plt.subplots(figsize=(9, 5.3))
        fig.subplots_adjust(left=.24 if name == "missing" else .11, bottom=.19, top=.80, right=.95)
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="x" if name == "missing" else "y", color="#e2e8f0")
        if name == "missing":
            data = sample_data["missing"]
            bars = ax.barh(list(data), list(data.values()), color="#087e83")
            ax.bar_label(bars, padding=4)
            ax.set_xlim(0, max(1, max(data.values())*1.2))
            note = "Nine-field rows only  •  Empty, NULL or backslash-N"
        else:
            data = sample_data["values"][name]
            shown = [x for x in data if limit is None or x <= limit]
            ax.hist(shown, bins=52, color="#087e83", edgecolor="white", linewidth=.45)
            median = sample_data["stats"][name]["median"]
            ax.axvline(median, color="#d35628", lw=2, label=f"Median {median:,.1f}")
            ax.legend(frameon=False)
            ax.set_ylabel("Count")
            note = f"{len(data):,} observations  •  {len(data)-len(shown):,} above displayed range"
        ax.set_xlabel(label)
        fig.text(.055,.9,title,fontsize=19,weight="bold",color="#142941")
        fig.text(.055,.84,note,fontsize=10,color="#42566a")
        fig.text(.055,.035,f"BEHAVIOR X    /    Aalto 136M    /    {sample_data['files']:,} files    /    Seed {cfg.RANDOM_SEED}",color="#42566a")
        fig.savefig(out / (name+".png"), dpi=160)
        plt.close(fig)
        guard()


def analyze(z, result):
    files, _ = inventory(z)
    result["metadata"] = metadata(z, files)
    result["sample"] = sample(z, files)
    result["peak_rss_bytes"] = peak()
    save(result)


def main():
    with zipfile.ZipFile(cfg.ARCHIVE) as z:
        result = {"archive": integrity(z)}
        save(result)
        if result["archive"]["errors"]:
            raise SystemExit("Archive failed CRC inspection. See report.")
        analyze(z, result)


if __name__ == "__main__":
    main()

"""Read-only postflight. No scoring and no model fitting."""
from PIL import Image
from .final import (artifacts,read,RUN,TEST,DEST,SOURCE,sha,MODEL,HASH,FINAL,
                    check,PROTOCOL,cached,REPORT,save,peak,guard)


def main():
    check(artifacts()==read(RUN/"before.json"))
    check(sha(MODEL)==HASH==read(FINAL)["model_sha256"])
    check(sha(PROTOCOL)==read(FINAL)["protocol_sha256"])
    current = [sha(TEST/k/f"{i:04}.parquet") for i in range(169) for k in ("features","audit")]
    check(current==read(RUN/"hashes.json"))
    inputs = read(REPORT/"inputs.json")
    for split in ("train","validation"):
        check(all(sha(SOURCE/split/f)==h for f,h in inputs[split]["hashes"].items()))
    check(len(cached()[0])==495636)
    images = list(DEST.glob("*.png"))
    check(len(images)==9)
    for f in images:
        with Image.open(f) as image:
            image.verify()
    guard()
    result = dict(frozen_hash=HASH,training_unchanged=True,source_files_checked=1014,
                  score_shards=169,images=len(images),metrics_sha256=sha(FINAL),peak_bytes=peak())
    print(result)
    if not (DEST/"integrity.json").exists():
        save(DEST/"integrity.json",result)


if __name__=="__main__":
    main()

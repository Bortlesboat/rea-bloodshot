"""Export the measured editable project and untouched first attempts privately."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo


def sha(data):
    return hashlib.sha256(data).hexdigest()


def archive(dest, entries):
    checks = "".join(f"{sha(v)}  {k}\n" for k, v in entries.items())
    with ZipFile(dest, "x") as z:
        for name, data in entries.items():
            z.writestr(ZipInfo(name), data)
        z.writestr(ZipInfo("SHA256SUMS"), checks)
    with ZipFile(dest) as z:
        for name, data in entries.items():
            with z.open(name) as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != sha(data):
                    raise ValueError("archive differs from measured data")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("take", type=Path)
    cli.add_argument("film", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    attempts = json.loads((args.film / "runs.json").read_text())
    table = json.loads((args.film / "comparison.json").read_text())
    race = json.loads((args.film / "race.json").read_text())
    if race["rehearsal"] is not False or table["harness"] != attempts["cels-1"]["revision"]:
        raise ValueError("use a verified cut")
    previews = {}
    for name in ("video", "cels"):
        data = (args.film / (name + ".mp4")).read_bytes()
        if sha(data) != table["runs"][name]["sha256"]:
            raise ValueError("wrong first render")
        previews[name + ".mp4"] = data
    previews["comparison.json"] = (args.film / "comparison.json").read_bytes()
    previews["README.txt"] = (
        "The Jump Test  /  Unmodified first renders\n\n"
        "video.mp4    Rea Video, offline decompose and code-remake\n"
        "cels.mp4     Rea Bloodshot, cels and draw-cels\n\n"
        "Both are silent. See comparison.json for all four times per tool.\n"
        "Compare their SHA-256 hashes with runs.video.sha256 and runs.cels.sha256.\n"
    ).encode()
    archive(args.output / "First-Renders.zip", previews)

    receipt = attempts["cels-1"]
    if any(table[k] != receipt[k] for k in ("harness", "engine", "input_sha256")):
        raise ValueError("project belongs to a different series")
    project(args.take, receipt, args.output / "Cels-Project.zip")


def project(take, receipt, dest):
    """Only the two measured drawing files and replay instructions are needed."""
    if (receipt["tool"] != "cels" or receipt["status"] != "complete" or not receipt["clean"]
            or receipt["evidence"]["frames"] != 766 or receipt["evidence"]["mode"] != "cels"):
        raise ValueError("invalid project receipt")
    data = (take / "fills.bin").read_bytes()
    sheet = (take / "sheet.json").read_bytes()
    plan = json.loads(sheet)
    evidence = receipt["evidence"]
    if (evidence["edits"] or plan["source_sha256"] != receipt["input_sha256"] or
            plan["exposures"] != [1] * 766 or plan["inks"] or
            sha(data) != plan["geometry_sha256"] or sha(data) != evidence["geometry_sha256"]):
        raise ValueError("the take differs from the timed original")
    guide = (
        "The Jump Test  /  Editable 4K drawing\n\n"
        "Keep these two project files together inside take/. No movie required.\n"
        "Unpack next to a checkout of https://github.com/blooplabs-ai/rea-bloodshot\n"
        f"Tested at {receipt['harness']} with Bloodshot {receipt['engine']}.\n\n"
        "From that checkout after ./rea setup, use a new destination for each render.\n"
        "./rea draw-cels ../take -o proof\n"
        "./rea cel-svg ../take 213 -o flight.svg\n\n"
        "Open proof/drawing.mp4. The timed movie has no soundtrack.\n"
        "Edit inks or exposures in take/sheet.json. See docs/cels.md.\n"
    )
    archive(dest, {
        "take/sheet.json": sheet, "take/fills.bin": data, "README.txt": guide.encode(),
    })


if __name__ == "__main__":
    main()

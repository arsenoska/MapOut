"""Local V4 snapshot. Keep the original V3 data and experimental inputs separate."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "data/versions/v4"
NAME = "attractions_v4_enriched.csv"
PREPARED = ROOT / "evaluation/recommendation/week12/attractions_v4_experiment.csv"
RESEARCH_OPS = ROOT / "MapOut_V4_research/data/operations"
HASHES = {
    NAME: "971cb652e28c5e899f195a34f15807eb6acbb6788b4dae129957296470aaf613",
    "operations/admission_prices.csv": "c748b3af02e711c2ae388fa58c4981033e7567fb39f27812cd6ff659c6d53f62",
    "operations/attraction_operations.csv": "1d509da5f6f0ded93abadebef5ffec0c41be3557a63f2efd2a895ecf77ead472",
    "operations/opening_schedule.csv": "8b0437e9a2abe8eb1e8ee90f050ecf8be5c3f87a55338d441f67c9d91a3a5415",
    "operations/schedule_exceptions.csv": "bb2fac857e032a570a764bdce6eba8d4f4e9e2023c123928ffa9d6c8dd889186",
    "operations/source_register.csv": "48cd37c7f0df696d580dc305715dfca664e056c5a6e443c7d8da634e27ba4a40",
}


def verify(folder):
    for relative, expected in HASHES.items():
        path = folder / relative
        if not path.is_file() or sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Missing or changed V4 file: {path}")
    return folder / NAME


def install():
    if BUNDLE.exists():
        return verify(BUNDLE)
    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=BUNDLE.parent) as temp:
        staged = Path(temp) / "v4"
        (staged / "operations").mkdir(parents=True)
        for relative in HASHES:
            source = PREPARED if relative == NAME else RESEARCH_OPS / Path(relative).name
            copyfile(source, staged / relative)
        verify(staged)
        staged.rename(BUNDLE)
    return BUNDLE / NAME


if __name__ == "__main__":
    print("V4 ready:", install())

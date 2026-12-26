"""Read-only structural check for the AgriLeaf submission. Python 3.11, standard library."""
import sys, re, hashlib, json, zipfile, argparse
from pathlib import Path, PurePosixPath

REF = {"golden_ref.png":"d4519ad70efc78a92a76c3cbfba5e0286df7e0d3afb34665611f450b2df7d205",
       "template.png":"62266f0efef7a4e6613b270b65cb1abc5fcb0b08cbf472c4e2d739d813561579"}
MOD = "m01_quality m02_point_piecewise m03_histogram m04_spatial_filter m05_frequency m06_edge_sharpen m07_compression".split()
OUT = "01_gray.npy qa_baseline.json 02_photo.npy 02_roi_mask.png 03_norm_local.npy 04_spatial_clean.npy 05_freq_clean.npy spectrum.png 06_sharpened.npy 06_edges.png 07_archive.bin".split()

def check(z, stem):
    errors, notes = [], []
    group = re.fullmatch(r"(Nhom[0-9]+)_.+",stem)
    if not group:
        errors.append("Use NhomXX_TenDeTai.zip with the actual numeric group ID")
    root = stem + "/"
    files = {}
    for i in z.infolist():
        name = i.filename
        parts = PurePosixPath(name).parts
        if not name.startswith(root) or ".." in parts or chr(92) in name or ":" in name:
            errors.append("Invalid root or path: "+name)
            continue
        if i.is_dir(): continue
        if any(p.lower() in (".git",".venv",".env","id_rsa","id_ed25519") or p.lower().endswith((".key",".pem")) for p in parts):
            errors.append("Review private file: "+name)
        p = name[len(root):]
        if p in files: errors.append("Duplicate: "+p)
        files[p] = i
    if len({p.casefold() for p in files})!=len(files): errors.append("Case-insensitive name collision")
    def require(p):
        if p not in files or not files[p].file_size:
            errors.append("Missing or empty: "+p)
            return False
        return True
    for p in ["main_pipeline.py","requirements.txt"]+["modules/"+m+".py" for m in MOD]:
        require(p)
    if group:
        p="BaoCao_"+group[1]+".pdf"
        if require(p) and z.open(files[p]).read(5)!=b"%PDF-": errors.append("Invalid PDF header")
    for key,digest in REF.items():
        p="data/"+key
        if require(p):
            with z.open(files[p]) as f:
                if hashlib.file_digest(f,"sha256").hexdigest()!=digest:
                    notes.append("Different from documented reference, check version: "+p)
    raw=[p for p in files if p.startswith("data/raw/") and Path(p).suffix.lower() in (".jpg",".jpeg",".png",".bmp",".tif",".tiff",".webp")]
    if not 3<=len(raw)<=5: errors.append(f"Expected 3-5 input images, got {len(raw)}")
    seen=set()
    for p in raw:
        if require(p):
            with z.open(files[p]) as f: seen.add(hashlib.file_digest(f,"sha256").digest())
    if len(seen)<len(raw): notes.append("Check duplicate or empty input images")
    folders={p.rsplit("/",1)[0] for p in files if p.startswith("outputs/") and p.split("/")[-1] in OUT}
    if not folders: errors.append("No named output artifacts")
    complete=0
    for folder in sorted(folders):
        if not all(folder+"/"+f in files for f in OUT):
            notes.append("Incomplete artifact set: "+folder)
            continue
        complete+=1
        for f in OUT:
            p=folder+"/"+f
            if not require(p): continue
            if f.endswith(".json"):
                try: json.loads(z.read(files[p]))
                except (ValueError,UnicodeError): errors.append("Invalid JSON: "+p)
            if f.endswith((".png",".npy")):
                magic=b"\x89PNG\r\n\x1a\n" if f.endswith(".png") else b"\x93NUMPY"
                if z.open(files[p]).read(len(magic))!=magic: errors.append("Bad header: "+p)
    if folders and not complete: errors.append("No complete output folder under the agreed layout")
    if complete<len(raw): notes.append("Verify outputs for every raw input")
    for msg in notes: print("REVIEW",msg)
    for msg in errors: print("FAIL",msg)
    print(f"Structure only: {len(errors)} errors, {len(notes)} review items, {complete} output sets. Runtime and pixel checks pending.")
    return 1 if errors else (2 if notes else 0)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    args=parser.parse_args()
    try:
        with zipfile.ZipFile(args.archive) as z: sys.exit(check(z,args.archive.stem))
    except (OSError,zipfile.BadZipFile,RuntimeError,NotImplementedError) as err:
        sys.exit("Cannot check ZIP: "+str(err))

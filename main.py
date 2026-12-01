"""Create and verify a digest inventory for offline handoff attachments."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

def is_link(path):
    return path.is_symlink() or getattr(path,"is_junction",lambda:False)()

def contents(directory):
    if not directory.is_dir() or is_link(directory):
        raise ValueError("Use a real local attachment directory")
    result={}
    spellings=set()
    pending=[directory]
    while pending:
        for path in sorted(pending.pop().iterdir()):
            relative=path.relative_to(directory).as_posix()
            if is_link(path):
                raise ValueError(f"Linked entries are excluded: {relative}")
            if path.is_dir():
                pending.append(path)
                continue
            if not path.is_file():
                continue
            if relative.casefold() in spellings:
                raise ValueError(f"Case-insensitive filename collision: {relative}")
            spellings.add(relative.casefold())
            with path.open("rb") as handle:
                digest=sha256()
                for chunk in iter(lambda:handle.read(65536),b""):
                    digest.update(chunk)
            result[relative]=digest.hexdigest()
    return dict(sorted(result.items()))

def compare(reference,found):
    return {
        "missing":sorted(reference.keys()-found.keys()),
        "unexpected":sorted(found.keys()-reference.keys()),
        "modified":sorted(name for name in reference.keys()&found.keys() if reference[name]!=found[name]),
    }

def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["create","check"])
    parser.add_argument("directory",type=Path)
    parser.add_argument("manifest",type=Path)
    args=parser.parse_args()
    directory=args.directory.resolve()
    if args.manifest.resolve().is_relative_to(directory):
        parser.error("Keep the manifest outside the attachment directory")
    inventory=contents(args.directory)
    if args.command=="create":
        # Do not overwrite previously accepted evidence.
        with args.manifest.open("x",encoding="utf-8") as handle:
            json.dump(inventory,handle,ensure_ascii=False,indent=2)
            handle.write("\n")
        print(f"Recorded {len(inventory)} files")
        return 0
    ref=json.loads(args.manifest.read_text(encoding="utf-8"))
    report=compare(ref,inventory)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return int(any(report.values()))

if __name__=="__main__":
    raise SystemExit(cli())

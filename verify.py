from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from main import compare, contents
import subprocess
import sys

root=Path(__file__).resolve().parent
with TemporaryDirectory() as directory:
    temp=Path(directory)
    staged=temp/"attachments"
    copytree(root/"样例附件",staged)
    manifest=temp/"manifest.json"
    script=root/"main.py"
    cmd=[sys.executable,str(script)]
    assert subprocess.run(cmd+["create",str(staged),str(manifest)],check=False,capture_output=True).returncode==0
    assert subprocess.run(cmd+["check",str(staged),str(manifest)],check=False,capture_output=True).returncode==0
    assert subprocess.run(cmd+["create",str(staged),str(manifest)],check=False,capture_output=True).returncode==1
    expected=contents(staged)
    (staged/"摘要.txt").write_text("edited demo",encoding="utf-8")
    (staged/"复验记录.csv").unlink()
    (staged/"补充.txt").write_text("unexpected",encoding="utf-8")
    assert compare(expected,contents(staged))=={
        "missing":["复验记录.csv"],"unexpected":["补充.txt"],"modified":["摘要.txt"]}
    assert subprocess.run(cmd+["check",str(staged),str(manifest)],check=False,capture_output=True).returncode==1
print("PASS: CLI verifies clean set, prevents replacement, detects missing, unexpected, and modified evidence")

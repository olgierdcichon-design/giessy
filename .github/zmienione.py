"""Uruchamia GitHub. Wybiera to, co zmienilo sie od ostatniego udanego wgrania.
python3 .github/zmienione.py COMMIT FOLDER KATALOG_NA_SERWERZE
FOLDER/nowe = pliki do wyslania, FOLDER/usun = polecenia lftp usuwajace zdjete pliki (tylko z pl, en, img).
Kod wyjscia 3 = nieznany commit, trzeba wgrac calosc."""
import re, shutil, subprocess, sys
from pathlib import Path

ostatni, cel, serwer = sys.argv[1].strip(), Path(sys.argv[2]), sys.argv[3].rstrip("/")

def git(*a):
    return subprocess.run(["git", *a], capture_output=True)
def lista(filtr):
    w = git("diff", "--name-only", "--no-renames", f"--diff-filter={filtr}", "-z", ostatni, "HEAD")
    if w.returncode: sys.exit(w.stderr.decode())
    return sorted(f for f in w.stdout.decode("utf-8").split("\0") if f)

if not re.fullmatch(r"[0-9a-f]{40}", ostatni) or git("cat-file", "-e", ostatni + "^{commit}").returncode: sys.exit(3)
nowe = [f for f in lista("d") if not f.startswith(".git") and f != "README.md"]
usun = [f for f in lista("D") if f.startswith(("pl/", "en/", "img/"))]
(cel / "nowe").mkdir(parents=True)
for f in nowe:
    (cel / "nowe" / f).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, cel / "nowe" / f)
# foldery, w ktorych nic nie zostalo; rmdir usuwa tylko puste
puste = {str(p.as_posix()) for f in usun for p in Path(f).parents if len(p.parts) > 1 and not p.exists()}
polecenia = [f'rm -f "{serwer}/{f}"' for f in usun] + [f'rmdir -f "{serwer}/{p}"' for p in sorted(puste, key=len, reverse=True)]
(cel / "usun").write_text("".join(p + "\n" for p in polecenia), encoding="utf-8")
print("Do wyslania:", len(nowe), "Do usuniecia:", len(usun), *(nowe + usun)[:20], sep="\n")

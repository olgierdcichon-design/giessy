"""Uruchamia GitHub po kazdym wypchnieciu main albo kolejka: python3 .github/kolejka-na-serwer.py https://giessy.com
Wgrywa z wyprzedzeniem teksty z galezi kolejka (main + jeden commit "Kolejka <czas unix> <plik>" na tekst) do _kolejka/ID/CZAS/
i dopisuje do .htaccess reguly: od CZASU serwer podaje pliki z tej paczki zamiast plikow strony. Godziny pilnuje sam serwer, bez crona.
Nowe reguly zastepuja stare jednym plikiem, dopiero gdy cala paczka jest rozpakowana. Gdy main poszedl inna droga, regul nie ma."""
import os, re, subprocess, sys, tempfile, urllib.request, zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo


def git(*a, cwd=None):
    return subprocess.run(["git", "-c", "core.quotepath=off", *a], cwd=cwd, check=True, capture_output=True).stdout.decode("utf-8")


def paczki(kolejka):
    if subprocess.run(["git", "merge-base", "--is-ancestor", "HEAD", kolejka], capture_output=True).returncode:
        return []
    w = []
    for x in git("log", "--reverse", "--format=%H %s", f"HEAD..{kolejka}").splitlines():
        m = re.fullmatch(r"(\w+) Kolejka (\d+) \S+", x)
        if not m:
            break
        w.append((m[1], int(m[2])))
    return w


def zbuduj(kolejka, przedrostek, cel):
    """zwraca ID i tresc .htaccess; w folderze cel zostawia ID.zip"""
    p = paczki(kolejka)
    podstawa = git("show", "HEAD:.htaccess").rstrip("\n") + "\n"
    ident = git("rev-parse", "HEAD")[:10] + p[-1][0][:10] if p else ""
    r = [f"# kolejka {ident or 'pusta'}", r"RewriteCond %{THE_REQUEST} \s" + re.escape(przedrostek) + "/_kolejka/", "RewriteRule ^ - [R=404,L]"]
    for _, czas in reversed(p):  # najnowsza paczka, ktorej czas minal, ma pierwszenstwo
        od = datetime.fromtimestamp(czas - 1, ZoneInfo("Europe/Warsaw")).strftime("%Y%m%d%H%M%S")  # zegar serwera jest polski
        k = f"{przedrostek}/_kolejka/{ident}/{czas}/"
        for warunek, regula in ((f"{k}$1 -f", f"^(.+[^/])$ {k}$1 [L]"), (f"{k}$1index.html -f", f"^(|.*/)$ {k}$1index.html [L]"), (f"{k}$1 -d", f"^(.+[^/])$ {przedrostek}/$1/ [R=301,L]")):
            r += [f"RewriteCond %{{TIME}} >{od}", f"RewriteCond %{{DOCUMENT_ROOT}}{warunek}", f"RewriteRule {regula}"]
    if p:
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(Path(cel) / f"{ident}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            d = Path(tmp) / "d"
            git("worktree", "add", "-q", "--detach", str(d), "HEAD")
            try:
                for c, czas in p:
                    git("checkout", "-q", "--detach", c, cwd=d)
                    for f in git("diff", "--name-only", "--no-renames", "--diff-filter=d", "-z", f"{c}~", c).split("\0"):
                        if f and not f.startswith(".") and f != "README.md":
                            z.write(d / f, f"{czas}/{f}")
            finally:
                git("worktree", "remove", "--force", str(d))
    return ident, podstawa + "\n".join(r) + "\n"


def pobierz(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "giessy-kolejka"}), timeout=120) as r:
        return r.read().decode("utf-8", "replace")


def main():
    url = sys.argv[1].rstrip("/")
    s, u, k = ("".join(os.environ[x].split()) for x in "SUK")
    srodowisko = {**os.environ, "LFTP_PASSWORD": os.environ["P"].strip("\r\n")}

    def lftp(polecenia):
        subprocess.run(["lftp", "--env-password", "-u", u, s, "-e", "set ftp:ssl-force true; set ftp:ssl-protect-data true; set net:max-retries 2; "
                        "set net:timeout 30; set xfer:use-temp-file yes; set xfer:clobber yes; " + polecenia + "; bye"], env=srodowisko, check=True)

    with tempfile.TemporaryDirectory() as t:
        ident, nowy = zbuduj(os.environ.get("KOLEJKA", "origin/kolejka"), urlparse(url).path, t)
        Path(t, "nowy").write_bytes(nowy.encode())
        Path(t, "sam").write_bytes(git("show", "HEAD:.htaccess").encode())
        lftp(f"get {k}/.htaccess -o {t}/zywy || exit 1")
        if Path(t, "zywy").read_bytes() == nowy.encode():
            return print("Kolejka na serwerze bez zmian:", ident or "pusta")
        if ident:
            print("Paczka", ident, Path(t, ident + ".zip").stat().st_size // 1024, "KB")
            lftp(f"mkdir -p -f {k}/_kolejka; put {t}/{ident}.zip -o {k}/_kolejka/{ident}.zip || exit 1")
            odp = pobierz(f"{url}/kolejka.php?id={ident}")
            if odp != f"OK {ident}":
                sys.exit("STOP: serwer nie rozpakowal paczki: " + odp[:300])
        lftp(f"put {t}/nowy -o {k}/.htaccess || exit 1")
        try:
            pobierz(url + "/")
        except Exception as x:
            lftp(f"put {t}/sam -o {k}/.htaccess || exit 1")
            sys.exit(f"STOP: strona nie odpowiada po zmianie regul ({x}), przywrocony zwykly .htaccess")
        print("Kolejka na serwerze:", ident or "pusta")


if __name__ == "__main__":
    main()

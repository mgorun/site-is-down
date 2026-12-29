"""Verifica site-urile din site-uri.txt.

Cand un site cade, deschide un issue in repository. Cand isi revine, il inchide.
GitHub trimite email pentru fiecare dintre ele.

  python3 verifica.py           verifica site-urile
  python3 verifica.py --test    deschide si inchide un issue de proba

Ruleaza in GitHub Actions, care pune singur GITHUB_TOKEN si GITHUB_REPOSITORY.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo

FOLDER = Path(__file__).resolve().parent
INCERCARI = 3                      # cate incercari facem inainte sa spunem ca e cazut
PAUZA = 10                         # secunde intre incercari
TIMP_MAXIM = 20                    # cate secunde asteptam un raspuns
ROBOT = "github-actions[bot]"      # contul sub care GitHub Actions deschide issue-uri


# --- Verificarea site-urilor ---

def citeste_site_uri():
    linii = (FOLDER / "site-uri.txt").read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in linii if l.strip() and not l.strip().startswith("#")]


def cere_status(url):
    """Deschide pagina o data. Intoarce (e_ok, descriere)."""
    cerere = urllib.request.Request(url, headers={"User-Agent": "site-is-down/1.0"})
    try:
        with urllib.request.urlopen(cerere, timeout=TIMP_MAXIM) as raspuns:
            return raspuns.status == 200, f"status {raspuns.status}"
    except urllib.error.HTTPError as e:
        return False, f"status {e.code}"
    except Exception as e:
        return False, f"nu răspunde ({getattr(e, 'reason', None) or e})"


def verifica(url):
    for incercare in range(1, INCERCARI + 1):
        ok, detaliu = cere_status(url)
        print(f"{url}: {detaliu} (încercarea {incercare})")
        if ok:
            break
        if incercare < INCERCARI:
            time.sleep(PAUZA)
    return ok, detaliu


# --- Issue-urile din GitHub ---

def github(metoda, cale, date=None):
    """Trimite o cerere catre GitHub pentru repository-ul curent."""
    baza = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    cerere = urllib.request.Request(
        f"{baza}/repos/{os.environ['GITHUB_REPOSITORY']}{cale}",
        method=metoda,
        data=json.dumps(date).encode() if date is not None else None,
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "site-is-down/1.0",
        },
    )
    with urllib.request.urlopen(cerere, timeout=30) as raspuns:
        return json.load(raspuns)


def proprietar():
    return os.environ["GITHUB_REPOSITORY"].split("/")[0]


def text_din_sablon(nume, url, detaliu):
    sablon = Template((FOLDER / "sabloane" / nume).read_text(encoding="utf-8"))
    ora = datetime.now(ZoneInfo("Europe/Bucharest")).strftime("%d.%m.%Y, %H:%M")
    return sablon.substitute(proprietar=proprietar(), site=url, detaliu=detaliu, ora=ora)


def titlu(url):
    return f"🔴 {url.split('//')[-1].strip('/')} nu merge"


def issue_uri_deschise():
    """Site-urile stiute ca fiind cazute: {titlu: numarul issue-ului}."""
    lista = github("GET", "/issues?state=open&creator=github-actions%5Bbot%5D&per_page=100")
    return {i["title"]: i["number"] for i in lista if i["user"]["login"] == ROBOT}


def anunta_cadere(titlul, url, detaliu):
    issue = github("POST", "/issues", {
        "title": titlul,
        "body": text_din_sablon("cazut.md", url, detaliu),
        "assignees": [proprietar()],
    })
    print(f"Am deschis issue #{issue['number']}: {titlul}")
    return issue["number"]


def anunta_revenire(numar, url, detaliu):
    github("POST", f"/issues/{numar}/comments", {"body": text_din_sablon("revenit.md", url, detaliu)})
    github("PATCH", f"/issues/{numar}", {"state": "closed"})
    print(f"Am închis issue #{numar}")


# --- Programul ---

def ruleaza():
    deschise = issue_uri_deschise()
    for url in citeste_site_uri():
        ok, detaliu = verifica(url)
        numar = deschise.get(titlu(url))
        if not ok and numar is None:
            anunta_cadere(titlu(url), url, detaliu)
        elif ok and numar is not None:
            anunta_revenire(numar, url, detaliu)


def test():
    url = citeste_site_uri()[0]
    numar = anunta_cadere("[TEST] " + titlu(url), url, "acesta este un test")
    anunta_revenire(numar, url, "acesta este un test")


if __name__ == "__main__":
    test() if "--test" in sys.argv else ruleaza()

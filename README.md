# Site is down

Verifică la 15 minute, din GitHub Actions, dacă site-urile din `site-uri.txt` răspund cu status 200.

- Când un site cade, deschide un issue, iar GitHub îl trimite pe email.
- Când site-ul își revine, adaugă un comentariu și închide issue-ul.
- Cât timp site-ul rămâne căzut, nu trimite nimic în plus.

Folosește doar Python. Nu are nevoie de parole sau de alte conturi.

## Fișiere

- `site-uri.txt`: lista de site-uri, unul pe linie
- `verifica.py`: verificarea și issue-urile
- `sabloane/`: textele mesajelor
- `teste/`: testele
- `.github/workflows/verifica.yml`: programarea în GitHub Actions

## Mesaj de probă

Actions > Verifica site-uri > Run workflow > bifează „Trimite doar un mesaj de proba”.

Dacă nu primești email: github.com/settings/notifications > Participating > Email.

## Teste

    python3 -m unittest discover teste

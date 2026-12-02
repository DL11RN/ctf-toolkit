# WEB — Recon e recupero del codice sorgente

Keyword per `./search.sh`: git exposed, .git, git-dumper, source code, robots, sitemap, backup, .bak, source map, js map, dirsearch, gobuster, wayback, file leak, recon web.

Prima di attaccare, **leggi il codice**: metà delle web di training si risolve trovando sorgenti, commenti o endpoint nascosti.

## File e percorsi da provare sempre
```
/robots.txt   /sitemap.xml   /.well-known/
/.git/        /.svn/   /.hg/        (repo esposto)
/.env  /config.php.bak  /index.php~  /app.py  /backup.zip  /.DS_Store
/server-status  /phpinfo.php  /admin  /debug
```
Commenti HTML/JS, `view-source:`, e i **source map** (`*.js.map`) che ricostruiscono il sorgente JS originale.

## .git esposto → ricostruisci la repo
Se `/.git/` è accessibile (anche solo `/.git/HEAD` risponde):
```bash
python3 -m venv .venv && source .venv/bin/activate && pip install git-dumper
git-dumper http://target/.git/ out_repo/
cd out_repo && git log --all --oneline && git show   # cerca segreti nei commit
```
Senza git-dumper, a mano: scarichi `/.git/HEAD`, `/.git/config`, `/.git/index`, gli oggetti sotto `/.git/objects/..`. Poi `git cat-file -p <hash>`. Controlla sempre la **history** (`git log -p`): le flag/credenziali spesso sono in un commit rimosso.

## Fuzzing di contenuti/endpoint (offline con wordlist del repo)
```bash
ffuf -u http://target/FUZZ -w vendor/seclists/Discovery/Web-Content/common.txt -mc 200,301,302,403
gobuster dir -u http://target -w vendor/seclists/Discovery/Web-Content/raft-small-words.txt -x php,bak,zip,txt
```

## Backup e versioning
`file.php` → prova `file.php.bak`, `file.php~`, `file.php.swp` (`vim -r`), `.file.php.swp`, `file.php.save`, `.orig`, `.old`, `copy of file.php`, `file.zip`, `file.tar.gz`.

## Spider / estrazione
```bash
# tutti i link, commenti, risorse esterne di una pagina
curl -s URL | grep -oE 'href="[^"]*"|src="[^"]*"|<!--.*-->'
```
Classiche "estrarre contenuti/commenti/risorse/spider" (Web 12-16): `curl` + `grep`, o un piccolo requests+BeautifulSoup.

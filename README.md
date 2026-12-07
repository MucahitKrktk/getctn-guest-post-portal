# GetCTN guest-post campaign: plan and tracker

A password-protected portal for the getctn.com guest-post work: where the USD 200 goes, the status of every site, the messages sent and received, the ready articles, and the sites the weekly crawler finds.

Portal: **https://mucahitkrktk.github.io/getctn-guest-post-portal/** (password needed)

## How the password works

All campaign data (plan, messages, screenshots, articles, crawler finds) lives only in `vault.json`, encrypted with the portal password: PBKDF2-SHA256 key, AES-256-CBC and an HMAC check. The page asks for the password and decrypts the data in the browser with Web Crypto. Nothing readable is in this repository; the password is not stored here.

| Path | What it is |
|---|---|
| `index.html` | The portal: password screen and the page (static, no build step) |
| `vault.json` | All campaign data, encrypted |
| `tools/vault.py` | `seal` locks `private/` into `vault.json`, `open` unlocks it (standard library and openssl) |
| `crawler/find_sites.py` | Weekly crawler (standard library only) |
| `.github/workflows/weekly-finder.yml` | Every Monday 06:00 UTC: tests, open the vault, run the crawler, seal, commit |

## Updating

```bash
git pull
```

```bash
python3 tools/vault.py open
```

Edit the files in `private/` (git ignores the folder): a step's date in `private/data/pipeline.json` under `steps` (`sent`, `replied`, `terms`, `approved`, `submitted`, `live`), a message in `private/data/messages.json`, a screenshot in `private/evidence/`.

```bash
python3 tools/vault.py seal
```

Then commit and push `vault.json`. The weekly workflow reads the password from the `VAULT_PASSWORD` repository secret.

## Tests

```bash
python3 -m unittest discover -s crawler && python3 -m unittest discover -s tools
```

The crawler waits 3 seconds between requests, respects robots.txt, identifies itself, and checks at most 25 new domains per run.

## AI tools used

Claude (Anthropic) helped with research, the first drafts of the articles and the code. I checked the site choice, the scoring rules and every fact in the articles against the sources linked in each article.

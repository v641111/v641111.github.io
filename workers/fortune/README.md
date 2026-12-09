# 蚶江问卜 API (Cloudflare Worker)

The page `/fortune/` (built by `scripts/gen_fortune.py`) posts raw birth data here.
The Worker computes the Four Pillars itself (`assets/fortune/bazi.js`), builds the
prompt, calls Claude (`claude-opus-5-5`, low effort, JSON output) and caches the
reading per chart + gender + topic + language in KV.

Spend guards: cache first, then 2 requests/minute per IP, `PER_IP_PER_DAY` per IP,
`DAILY_CAP` for the whole site (see `wrangler.toml`). Also set a monthly spend
limit on the API key's workspace in the Claude Console.

## First-time setup (run in this folder, PowerShell)

1. `npm install`
2. `npx wrangler login`  (browser sign-in to Cloudflare)
3. `npx wrangler kv namespace create FORTUNE_KV`  -> paste the printed id into `wrangler.toml`
4. `npx wrangler secret put ANTHROPIC_API_KEY`  (paste the key when prompted; it is never stored in the repo)
5. `npx wrangler deploy`

`fortune-api.zxcapitalgroup.com` is attached as a custom domain on deploy.

After the first good reading, apply `links.patch` from the repo root
(`git apply workers/fortune/links.patch`) to list the page on the homepage and
the tools hub, then run `scripts/gen_home.py` and `scripts/gen_tools.py`.

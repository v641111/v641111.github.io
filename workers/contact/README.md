# Contact form (Cloudflare Worker)

`/contact.html` and `/zh/contact.html` (built by `scripts/gen_contact.py`) post to
`https://zxcapitalgroup.com/api/contact`. The Worker stores the message, then mails it
to the owner through Cloudflare Email Sending. Free plan: mail goes only to verified
destination addresses, at no cost.

Setup, once:

1. `npx wrangler email sending enable zxcapitalgroup.com` (adds the DNS records)
2. `npx wrangler email routing addresses create <mailbox>`, then open the link in the mail Cloudflare sends
3. `npx wrangler deploy`
4. `npx wrangler secret put CONTACT_TO` (the mailbox; a secret because this repository is public)

Limits: 3 messages a minute and 5 a day per visitor, 60 a day for the site. A mail that
fails is retried after 2, 8 and 32 minutes, then every hour. Mailed messages are deleted after 90 days.

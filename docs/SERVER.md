# Running apmatch for several people

## Users

Without users, the server only answers on its own computer and believes every name. Once there is a user, everyone has to sign in:

```bash
apmatch user add "Ada Keller" --role acme=cfo --role other=viewer
apmatch user list
```

The command asks for a password of at least 12 characters. A role is one of your approval levels or one of these two:

- `clerk` adds, corrects, holds, returns and rejects invoices, and can undo a decision, but approves nothing.
- `viewer` changes nothing.

Users see only the companies they have a role for. To change a role or password, run `user add` again with the same name. That also
signs the person out. After five wrong passwords a name is locked for 15 minutes.

A program that uses the API gets a key instead of a password. It is valid for a year:

```bash
apmatch user add "Mail import" --role acme=clerk --no-password
apmatch user token "Mail import"
```

## Docker

```bash
docker compose run --rm apmatch user add "Your Name" --role nordwerk=cfo
docker compose up -d
```

Then open http://localhost:8000. The settings in `companies/` are read from your disk, everything else is kept in the volume `data`.
Other computers cannot reach it until you change `ports` in `compose.yaml` and add `--allow-host`.

## Other computers and HTTPS

```bash
apmatch serve --host 0.0.0.0 --allow-host invoices.example.com
```

Both options need at least one user, otherwise the server does not start. apmatch speaks plain HTTP, so put a proxy with HTTPS in
front of it. With [Caddy](https://caddyserver.com) this is the whole configuration:

```
invoices.example.com {
    reverse_proxy localhost:8000
}
```

Other proxies must pass on the `Host` header and set `X-Forwarded-Proto`. If the proxy runs on another machine or in another
container, put its address into the environment variable `FORWARDED_ALLOW_IPS`. Otherwise the login cookie is not limited to HTTPS.

## Backups and records

Back up the `var` folder, or the volume `data` with Docker. It holds the invoices, all decisions and the users.

`apmatch verify-audit` shows whether an entry in the history was changed later. Someone with access to the file and the code could
rebuild the whole history, so keep the backups where nobody can change them.

How long invoices must be kept differs by country. Ask your tax adviser.

---
title: "Kairos Deployment - Interview Story"
tags: [kairos, deployment, docker, aws, cloudflare, interview-prep]
created: 2026-12-25
status: reference
verified: 2026-12-25
updated_at: 2026-12-25
aliases: ["Kairos deploy", "EC2 deployment", "Caddy and Cloudflare Pages"]
---

# Kairos Deployment - Interview Story

> [!note] How to use this note
> - **§1** is what you say first. **§2** is the whiteboard diagram.
> - **§3–§7** are the story beats, in the order the work happened.
> - **§8** onward: concepts, choices, gaps and curveballs.

> [!warning] State on 2026-12-25
> **Working:** the site reaches the API on EC2 through the Pages function and Caddy. GitHub Actions publishes the API image to Docker Hub.
> **Not yet confirmed:** sign-up with a real email code, and saving a note on the live site.
> The server step is still manual.

---

## 1. The 30-second pitch

> [!example] Say this first
> "Kairos is a notes app with a React frontend and a FastAPI and PostgreSQL backend. The frontend is on Cloudflare Pages. GitHub Actions builds the backend image and pushes it to Docker Hub. I deploy it by hand: pull it on one small EC2 server, run migrations, then restart.
>
> The interesting part is keeping the browser on **one origin**. A Pages function forwards `/api` to EC2 over HTTPS, where Caddy checks a shared secret before passing the request to the API. So I needed no domain, and the session cookie stays first-party."

Numbers to remember:

| Thing | Value |
|---|---|
| Server | EC2 `t8i.small`, about 2 GB RAM, Mumbai region |
| Memory cap | 300 MB each for API and database |
| Session lifetime | 7 days |
| Email code | 6 digits, 10 minutes, 5 tries |
| Login limit | 10 per minute per address, 10 per 15 minutes per email |
| Register limit | 5 per minute per address |
| Request body limit | 64 KB |
| Backend tests | 96 passed before release |

---

## 2. The big picture

This is the target design.

```mermaid
flowchart LR
    U["Browser"] -->|HTTPS| P["Cloudflare Pages"]
    P -->|"api calls"| F["Pages function"]
    F -->|HTTPS with secret| C["Caddy on EC2"]
    C -->|HTTP inside Docker| A["FastAPI"]
    A --> D["PostgreSQL volume"]
    A -->|TLS| S["SMTP relay"]
```

> [!example] Say it in one line
> "Cloudflare serves the pages and forwards the API, Caddy terminates HTTPS on my server, and only Caddy is reachable from the web."

---

## 3. Packaging: images and Docker Hub

**The story:** "The repo had a Compose setup for local use. For the server I only needed the API image and the official Postgres image. Docker Hub is my registry. I pushed the first image by hand, and GitHub Actions now does it on each merge. The image tag is the commit hash."

```mermaid
flowchart LR
    L["GitHub Actions build"] --> H["Docker Hub"]
    H --> E["EC2 pull"]
    E --> M["Migrate"]
    M --> R["Restart API"]
```

**Q: Why tag with the commit hash?**
> "I can tell exactly which code is running, and I can go back to the previous tag."

**Q: Is it safe to push an image?**
> "The `.dockerignore` only lets listed source files in, so `.env` files are not copied. The image still contains my source, so the repository should be private."

I also tried a **single image** with nginx, the built frontend and the API together. It passed a local test, but I did not use it for EC2 because Cloudflare already serves the frontend.

---

## 4. First start on EC2 (your best story)

The server already ran another container, so I checked memory, disk, container names and ports first.

> [!example] Problem → fix → result
> **Problem:** migrations failed twice. First, the settings check rejected the sender email, because `docker run --env-file` does not strip inline comments, so the comment became part of the address. Then the database connection was refused, because `DATABASE_URL` pointed to `127.0.0.1`, which inside a container is the container itself.
> **Fix:** I rebuilt the settings file with one plain value per line, used the database container name `db` as the host, and recreated the empty database volume.
> **Result:** migrations ran and `/health` returned ok.

A second lesson came from the same step: I pasted the settings file, with real passwords, into a chat while debugging. The right response is to treat every value as exposed and rotate it.

**Q: Why did the API refuse to start instead of failing later?**
> "It validates settings at startup and checks that the database is at the latest migration. A bad configuration fails at once, with a clear message."

**Q: Why was deleting the volume safe?**
> "No migration had succeeded, so there was no data. With users on it, I would never do that."

> [!example] Line for the interview
> "Inside a container, localhost is the container. Services find each other by name on a shared network."

---

## 5. Migrations on each release

**The story:** "Migrations run as a one-off container from the new image, before the API starts."

1. Back up with `pg_dump`.
2. Pull the new tag.
3. Run `alembic upgrade head`.
4. Replace the API container.

**Q: What if a migration fails?**
> "I stop there and keep the old container running. I check the database state before trying again."

**Q: Can you roll back?**
> "Only if the old code accepts the new schema. My API refuses to start when the database revision differs, so after a migration a rollback needs a downgrade or a restore."

---

## 6. HTTPS and one origin

**The story:** "The session cookie is `__Host-`, `Secure`, `HttpOnly` and `SameSite=Lax`, and write requests must carry the allowed `Origin`. So the browser has to see the pages and `/api` on the same HTTPS address."

```mermaid
sequenceDiagram
    participant B as ["Browser"]
    participant F as ["Pages function"]
    participant C as ["Caddy"]
    participant A as ["API"]
    B->>F: POST login on the pages site
    F->>C: forward with secret and visitor address
    C->>C: refuse if secret is wrong
    C->>A: forward with visitor address
    A->>B: session cookie returned back through the chain
```

**Q: Cloudflare already gives HTTPS. Why Caddy?**
> "That only covers browser to Cloudflare. The hop to my server is separate. Without TLS there, passwords would cross the internet readable."

**Q: Why the shared secret?**
> "My server has a public address. The secret stops people from skipping Cloudflare and faking their visitor address to dodge rate limits."

**Q: Why not Cloudflare Tunnel?**
> "A permanent tunnel needs a domain on Cloudflare and I did not have one. I use a free `sslip.io` hostname that resolves to my Elastic IP."

---

## 7. AWS changes

I ran the AWS CLI from its Docker image, so nothing was installed on the laptop. I looked things up read-only first. Ports 80 and 443 were already open, and an unused Elastic IP existed, so the only change was attaching it.

**Q: Why an Elastic IP?**
> "The normal public address can change after a stop and start, and my hostname is built from the address."

---

## 8. Concepts you must be able to explain

| Concept | One-line explanation |
|---|---|
| Image and container | The image is the packaged app, the container is a running copy |
| Volume | Storage that survives replacing a container |
| Docker network | Containers on it reach each other by name |
| Reverse proxy | A server that receives requests and passes them to another |
| TLS termination | HTTPS ends at the proxy, plain HTTP stays inside the server |
| Same origin | Same scheme, host and port |
| Migration | A versioned change to the database structure |
| Elastic IP | A fixed public address you can attach to a server |

---

## 9. Design decisions — why this, not that

| Choice | Why | When I'd change it |
|---|---|---|
| Manual server deploy | One person, rare releases | More people or frequent releases |
| One EC2 server | Cheap and simple | Real users who need uptime |
| Postgres in a container | No extra cost | Data matters, use a managed database |
| Pages function proxy | Keeps one origin without a domain | With a domain, consider a tunnel |
| In-memory rate limits | One API process | A second instance, use a shared store |

---

## 10. Honest gaps (raise them before they find them)

> [!warning] Know these cold
> 1. **Worst: backups are manual and on the same server.** Losing the instance loses the data. *Fix:* a scheduled dump copied to S3, and a tested restore.
> 2. **Sign-up and email are not yet verified live.** *Fix:* test sign-up, email, sign-in and saving a note.
> 3. **The AWS CLI was signed in as root.** *Fix:* log out, then use an IAM user with limited rights and MFA on root.
> 4. **SSH is open to the whole internet.** *Fix:* allow only my IP, or use Session Manager.
> 5. **Releases can drift.** The frontend deploys on merge to `main`, the backend is by hand. *Fix:* release the backend first and keep API changes backward compatible.
> 6. **Brief downtime on each release**, because the old container is removed first. *Fix:* start the new one, then switch the proxy.
> 7. **Emails are sent inside the request,** so timing can hint whether an account exists. *Fix:* send after responding.

> [!example] Line for the interview
> "It is a small, honest deployment. The first thing I would add is automatic off-server backups."

---

## 11. Curveball questions

**The server reboots. What happens?**
> "Containers restart on their own because of the restart policy, and the database volume remains. Rate-limit counts reset."

**Traffic grows ten times. What breaks?**
> "The single small server, which is shared with another app. I would give Kairos its own instance and a managed database, then move rate limits to a shared store before adding API instances."

**How would you automate the deploy?**
> "Actions already tests, builds and pushes. I would add a step that backs up, migrates and restarts over SSH, stopping on any failure."

**Someone finds your server address. What can they do?**
> "Over the web they get a 403 without the secret. SSH is still exposed, which is one of my gaps."

---

## 12. Rapid-fire answers

- **Where are secrets?** In an environment file on the server with owner-only permissions, and in Cloudflare's secret settings.
- **Is the database public?** No. Its port is not published on the server.
- **How is the API port exposed?** Bound to the server's loopback only, for local checks.
- **How do you check health?** `GET /health` on the API.
- **How do you see errors?** `docker logs` for the container.

---

## 13. Before the interview — fill these in

> [!todo] Make it yours
> - [ ] **Ownership.** I deployed with an AI assistant's guidance. Note which parts you can redo alone.
> - [ ] **Live check.** Confirm sign-up and email work, then update the state box.
> - [ ] **Impact numbers.** Real ones only, such as users or release time.
> - [ ] **Rotate** any secret that was shared, including the email app password.
> - [ ] **Practise §1 aloud** until it is under 40 seconds.

## Plain words

- **Origin** — the address a web page comes from.
- **Proxy** — a middleman for requests.
- **Certificate** — proof that lets a server use HTTPS.
- **Tag** — a version label on an image.
- **Migration** — a change to the database tables.
- **Rate limit** — a cap on repeated requests.

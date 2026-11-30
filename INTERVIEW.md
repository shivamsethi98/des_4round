# DES Differential Cryptanalysis Lab — interview guide

A per-student encryption oracle for the CS6160 Cryptology assignment: 49 students each attack
their own 4-round DES oracle with a chosen-plaintext differential attack. I designed, deployed
and ran it for a month as TA.

## Run the demo locally (no Cloudflare, no Redis, no Traefik needed)

```bash
pip install fastapi "uvicorn[standard]" python-multipart python-dotenv redis PyJWT requests
demo/run_oracle.sh        # terminal 1: oracle on http://127.0.0.1:8000 with a random secret key
demo/attack_local.py      # terminal 2: recovers the 56-bit key (~13 queries, < 1 min)
```

Open http://127.0.0.1:8000 for the web form. `attack_local.py` reuses
`oracle_app/complete_key_recovery.py` with its query function swapped for the local URL.

## Architecture (production)

```
student script --HTTPS + service token--> Cloudflare Access --signed JWT--> Traefik (VPS :80)
   --> /<roll-number>/ prefix stripped --> oracle container (one per student, own key)
                                              \--> Redis: 256 queries/day per student
```

| Piece | Role |
| --- | --- |
| `oracle_app/main.py` | FastAPI app: `/api/encrypt` JSON API, web form, JWT parsing, Redis rate limit |
| `oracle_app/custom_DES.py` | Reduced 4-round DES |
| `main.tf` | Terraform (Docker provider): one container per student via `for_each`, Traefik, Redis, landing page |
| `provision_new.py` | Per-student keys = HMAC-SHA256(master secret, email); Cloudflare service tokens via API |
| `deploy/systemd/` | Brings the stack back after reboot |

## The attack in one paragraph

Input difference `0x2000000000000000` follows a probability-1 characteristic through the
first rounds, so in round 2 only S-box 1 sees a difference. With a few pairs, test all 64
subkey values for S-boxes 2–8 of the last round and keep the consistent ones: 42 of 48
round-key bits. Invert the key schedule and brute-force the remaining 14 bits (16,384 keys).
Brute force would need 2^56.

## Design decisions

- One container per student: isolation, each process holds one key.
- HMAC-derived keys: no key database; any key can be re-derived for grading.
- Authentication at the Cloudflare edge: no passwords stored, revocable per student.
- Redis counter with 24 h expiry for the query budget.

## Security self-review (what I'd fix)

1. The web form route (`POST /`) encrypts with no rate limit or token check.
2. `verify_cf_jwt` exists (RS256, exp, iat) but the API uses an unverified decode.
3. Requests with no JWT are allowed; origin listens on public port 80 (HTTP).
4. Rate limit reads then increments (race) and fails open if Redis is down.
5. Docker socket mounted into Traefik (`:ro` doesn't limit the API); containers run as root.

Fixes: one enforcement point for all routes, verify JWT signature + audience, fail closed,
Cloudflare Tunnel (no open ports), atomic `INCR`, socket proxy, non-root containers.

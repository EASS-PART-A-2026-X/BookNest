# Incidents on the live site

Each time the live site misbehaves, add a row to the log and, for a new kind of problem,
a short section below it. Times are Israel time.

## Log

| Date | What users saw | How long | Cause | Fixed by |
|---|---|---|---|---|
| 2026-11-25 | Library and Add page: "Something went wrong on the server" | 10+ min, until the API was woken from outside | **Unknown** (see below) | API woke after a direct request; PR `ex2/frontend-failures` adds retries and logging |

## 2026-11-25: the site could not wake the sleeping API

**What happened**
- About 12:25, right after the PR #18 deploy, every page of the live site showed
  "Something went wrong on the server". This message means the frontend *did* get a
  reply, but not one it could use.
- **booknest-api** had no log lines at all for that time: the site's requests never
  reached our server, so they did not wake it either.
- Both services were "Deployed" in Render, not suspended, and `BACKEND_URL` held the
  right address.
- One request from a laptop (`GET /health`) woke the API in 22 s. Right after that,
  the site worked, and add, edit and delete were checked live.

**What we tested**
- 13:08: one read-only request from a laptop to the sleeping API, sent the same way the
  frontend does (httpx, 30 s timeout). Render held it and answered **200 in 22.5 s**,
  with no 502 or 503.
- So from outside, Render wakes the API as documented. The difference this morning:
  the site calls the API **from inside Render** (one service to another). What Render
  answers such a request while the API sleeps is still unknown.

**What changed so it can't stay hidden**
- `frontend/api.py` logs every odd reply to **booknest-web → Logs**: method, path,
  status, Render's `x-render-*` headers, content type and the first 200 characters of
  the body. It never logs the request body. Each retry is logged too.
- Reads are retried for about 75 s on no connection, timeouts and 502/503/504.
- Each failure has its own message: still waking, can't connect, a server bug (500), a
  reply the page can't use.

**Next check (2026-11-26)**
1. Let the API sleep: no visits for 20 minutes or more.
2. Open the live site once, and note the time.
3. In Render, read **booknest-web → Logs** around that time:
   - Lines with `trying again` and then the books: retries cover it. Done.
   - A line with `->` and a status: that is what Render answers inside its network.
     Copy it here. If retries don't cover that status, fix it in a small PR.
4. Check **booknest-api → Logs** too: did the request arrive, and when?
5. Add a row to the log above with the result.

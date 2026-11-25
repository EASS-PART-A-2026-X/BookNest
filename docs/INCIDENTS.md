# Incidents on the live site

Each time the live site misbehaves, add a row to the log and, for a new kind of problem,
a short section below it. Times are Israel time.

## Log

| Date | What users saw | How long | Cause | Fixed by |
|---|---|---|---|---|
| 2026-11-25 12:25 | Library and Add page: "Something went wrong on the server" | 10+ min, until the API was woken from outside | The site can't wake a sleeping API (see below) | API woke after a direct request; PR #19 added retries and logging |
| 2026-11-25 13:44 | Planned re-check: spinner, then "The server is still waking up" | 75 s, then the message stays | Same: Render answers the site `502`, `x-render-routing: no-deploy` | The visitor's browser now wakes the API (branch `ex2/wake-from-browser`); check live after the merge |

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

**Re-check, 13:44 (cause found)**
- PR #19 went live at 13:19. The API had been asleep since 13:23, the end of 15 quiet
  minutes after the 13:08 probe. One visit to the site at 13:44.
- The site showed the spinner for about 75 s, then "The server is still waking up".
- **booknest-web → Logs**, 7 tries over 75 s, every one the same:
  `GET /books -> 502 {'content-type': 'text/html; charset=utf-8', 'x-render-routing': 'no-deploy'}`
  with a Render "502" HTML page as the body.
- **booknest-api → Logs:** no request at all, and the API stayed asleep.
- **Conclusion:** when the API sleeps, a request **from booknest-web** gets Render's own
  502 page (`no-deploy`) and **does not wake it**. A request from outside Render (a
  laptop, a browser) is held and wakes it in about 22 s. Retrying from inside Render
  can't help, because those requests never wake it.
  We read `no-deploy` as "no running instance to send this to". Render's docs don't
  describe this header value; this is what the logs show.
- **What it means for users:** after 15 quiet minutes the live site can't load books
  until something from outside wakes the API.

**The fix (branch `ex2/wake-from-browser`)**
- Every page now has a hidden `<img>` that makes the **visitor's browser** load
  `BACKEND_URL/health`. The browser is outside Render, so this request wakes the API.
  The answer is ignored; the API address was public already.
- Meanwhile the site keeps retrying for up to 75 s, so after about 20 s the books show
  by themselves.
- The test `test_browser_is_asked_to_wake_the_api` fails if the image is removed or
  points anywhere else.

**Next check (after the merge)**
1. Let the API sleep: no visits for 20 minutes or more.
2. Open the live site once, and note the time.
3. Expected: the spinner, then the books within about 30 s, with no error.
4. In Render, **booknest-api → Logs** should show `GET /health` from the browser first,
   then `GET /books`. **booknest-web → Logs** may show a few `502` tries before that.
5. Add a row to the log above with the result.

**Old plan for the next check (kept for the record)**
1. Let the API sleep: no visits for 20 minutes or more.
2. Open the live site once, and note the time.
3. In Render, read **booknest-web → Logs** around that time:
   - Lines with `trying again` and then the books: retries cover it. Done.
   - A line with `->` and a status: that is what Render answers inside its network.
     Copy it here. If retries don't cover that status, fix it in a small PR.
4. Check **booknest-api → Logs** too: did the request arrive, and when?
5. Add a row to the log above with the result.

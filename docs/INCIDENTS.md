# Incidents on the live site

Each time the live site misbehaves, add a row to the log and, for a new kind of problem,
a short section below it. Times are Israel time.

## Log

| Date | What users saw | How long | Cause | Fixed by |
|---|---|---|---|---|
| 2026-11-25 12:25 | Library and Add page: "Something went wrong on the server" | 10+ min, until the API was woken from outside | The site can't wake a sleeping API (see below) | API woke after a direct request; PR #19 added retries and logging |
| 2026-11-25 13:44 | Planned re-check: spinner, then "The server is still waking up" | 75 s, then the message stays | Same: Render answers the site `502`, `x-render-routing: no-deploy` | PR #20 (merged 25 Nov): the visitor's browser wakes the API |
| 2026-11-25 16:21 | Live check of PR #20 after the API slept: spinner, then the books | about 25 s | API asleep, as expected | Worked: no error, books shown by themselves |
| 2026-11-28 13:00 | Nothing on the site; PostHog Activity empty after PR #25 | about 4.5 hours | Three things at once: the key not in booknest-web at first, the EU host for a US project, and a log that said nothing (see below) | Ron fixed the key and host in Render; PR #26 (host to US, a `PostHog:` log line); events seen 17:30 |

## 2026-11-28: PostHog received no events

The site itself worked the whole time; only the analytics (PostHog, task 8) were
silent. Each cause hid the next one.

**What happened**
- 12:59: PR #25 merged; Ron had opened a PostHog account and added the key in Render.
- About 13:10: on the live site I went through pages, clicked a gold book, and added,
  finished (4 stars), edited and deleted a test book, "PostHog test". It was deleted
  at the end, and no real book changed. PostHog Activity stayed empty.
- The code was checked first, so we would know where to look: locally, the real
  `posthog` library sent an event to a local fake server. It arrived, and a `title`
  property was dropped on the way. PostHog's EU server answered too.

**The three causes**
1. **The key was not in booknest-web at first.** Ron found it in the wrong place and
   moved it.
2. **Wrong region.** The PostHog project had been opened in the **US** region; the code
   sent to the **EU** server (`eu.i.posthog.com`), which does not know a US project's
   key. In PostHog each region is a separate account, so the host must match the
   project. Ron set `POSTHOG_HOST=https://us.i.posthog.com` in Render.
3. **The log said nothing.** Render's logs had no PostHog lines at all, so we could not
   tell "the server has no key" from "PostHog rejects the events". Python prints
   nothing below WARNING when there is no handler, and Streamlit sets one up only for
   its own logs.

**What changed**
- PR #26: the host is US in `render.yaml`, the code's default, `.env.example` and the
  README, so a new deploy from `render.yaml` won't bring EU back.
- PR #26: the server writes once `PostHog: on, sending to <host>` or `PostHog: off,
  no POSTHOG_API_KEY` (never the key), and the PostHog library's warnings and errors
  reach the log. Tested, with three deliberate breaks, each caught.

**Result**
- 17:12: PR #26 merged. About 17:20, one visit to the live site (home, the "reading"
  gold book, statistics). Render's log: `PostHog: on, sending to
  https://us.i.posthog.com`.
- About 17:30: Ron saw `page_viewed` and `gold_book_clicked` in PostHog Activity, from
  `posthog-python`, each visitor a random id. E2.10 works; a screenshot is still to be
  taken for the submission.

**US instead of EU: does it matter?** Hardly. Only event names, a closed list of
properties and a random id are sent, never a title, a review or anything about a
person, and PostHog sees Render's IP, not the visitor's. The README now says US. To move
to the EU: a new project at `eu.posthog.com`, then change the key and `POSTHOG_HOST` in
Render and the default in `analytics.py`.

**Next time**
- First look for the `PostHog:` line in **booknest-web → Logs**. `off` means the key does
  not reach the server: check it is in booknest-web, named exactly `POSTHOG_API_KEY`,
  and that a deploy ran after saving. `on` with nothing in Activity: search the log
  for `posthog` errors, and check that the key belongs to the project you are looking at.
- After changing environment variables in Render, make sure a deploy runs; "Save only"
  keeps the old values in the running server.

**Also that day (not a site bug):** another Claude session, doing design work, was
committing in the same folder at the same time. One of its commits landed on the branch
of this fix. Nothing was lost; the fix was redone from a clean `main` in a separate
worktree (`../BookNest-posthog-us`). From now on, parallel work gets its own worktree.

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

**The fix (PR #20, merged 25 Nov)**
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

**Why a click on the site doesn't wake the API**

This was the confusing part, so here it is step by step. The visitor never talks to
the API. In Streamlit all the code runs on the web server; the browser only shows
what that server sends and passes on the clicks.

```
visitor's browser ──(1)──> booknest-web ──(2)──> booknest-api
  outside Render            inside Render          inside Render
```

1. Opening the site or clicking a button sends a message from the browser to
   **booknest-web**. This comes from outside, so if booknest-web is asleep, it wakes.
   That is why the page itself always opened.
2. To load or save books, booknest-web's Python code (`frontend/api.py`) sends its own
   request to **booknest-api**. This request comes from inside Render. While the API
   sleeps, Render answered it with its own `502` page (`no-deploy`), and the API stayed
   asleep.

So the visitor's click wakes the first server only. The API saw no request from the
visitor at all, only from booknest-web, and those didn't wake it. PR #20 adds a
request straight from the browser to the API, so step 2 is no longer the only one.

**What we know and what we don't**
- **Known, seen twice:** a request from outside Render wakes the sleeping API in about
  22 s (after the 12:25 incident, and the 13:08 probe).
- **Known, seen in the logs at 13:44:** a request from booknest-web to the sleeping
  API gets `502`, `x-render-routing: no-deploy`, and doesn't wake it.
- **Not known:** *why* Render treats the two differently. Render's docs say a free
  service wakes on the next request and don't mention this case; we found no
  forum post or doc about it. Render does answer some requests itself without waking
  the service (for example `robots.txt`), so our guess is that requests from inside
  its network are handled the same way. This is a guess, not a fact.
- **Not usual:** on most hosts, and on paid Render plans, the servers never sleep, so
  this can't happen there. Platforms such as Google Cloud Run wake on any request.

**Timeline of what we did (25 Nov)**
| Time | What | Result |
|---|---|---|
| 12:25 | Live site after the PR #18 deploy | "Something went wrong on the server"; API logs empty |
| after 12:25 | Ron signed in to Render; checked both services and `BACKEND_URL` | Both "Deployed", the address right; a request from a laptop woke the API |
| 13:08 | One read-only probe from a laptop to the sleeping API | 200 in 22.5 s: from outside it wakes |
| 13:19 | PR #19 live: retries for 75 s, a message per failure, logging of odd replies | |
| 13:44 | One visit after 20 quiet minutes | 7 tries, all `502 no-deploy`; API never woke. Cause found |
| 16:13 | PR #20 merged: every page has the browser load `BACKEND_URL/health` | Tests pass; works locally |
| 16:21 | Live check, one visit (the API had not been woken since the morning) | Books shown after about 25 s, no error. See below |

**Live check of PR #20, 16:21**
- One visit to the live site, 8 minutes after the PR #20 deploy started. Nothing had
  woken the API since the 13:08 probe, so it was asleep.
- Measured in the browser: the wake request to `/health` started 3 s after the page
  opened and took **22 s** to answer, which is the API waking up. With no error
  message, the library showed "Showing 6 of 6 books" about 25 s after opening.
- So a request from the visitor's browser wakes the API, and the site's retries then
  get the books. The fix works.
- Not checked this time: the Render logs (I didn't open the Render dashboard). They
  would show the `502` tries from booknest-web before the API was up.

**Decision:** Ron chose to keep PR #20 (25 Nov). The "why" below is still open.

**Was open: Ron wasn't sure she liked the PR #20 fix**
It works around something we can't explain. The options, to decide on:
- **Keep PR #20** and check it live. Small, free, within Render's rules.
- **Ask Render** (community forum or support) why requests from another service don't
  wake a free service, and whether there is a supported way. We would keep PR #20
  until they answer.
- **Undo PR #20** and accept that after 15 quiet minutes someone must open the API
  address from outside before a demo.
- **Pay for one service** (the API), so it never sleeps.
- Rejected: a timer that keeps the API awake (Render asks free users not to; not
  enough free hours for two services), and one combined server (the task asks for a
  separate API).

**Sources**
- [Render: Deploy for Free](https://render.com/docs/free)
- [Render Community: Free app not spinning up automatically](https://community.render.com/t/free-app-not-spinning-up-automatically/15612)
- [Render Community: Service down throwing 502](https://community.render.com/t/service-down-throwing-502/6442)
- [How to keep a Render free service from sleeping (the robots.txt case)](https://odown.com/blog/how-to-keep-a-render-free-service-from-sleeping/)

**Old plan for the next check (kept for the record)**
1. Let the API sleep: no visits for 20 minutes or more.
2. Open the live site once, and note the time.
3. In Render, read **booknest-web → Logs** around that time:
   - Lines with `trying again` and then the books: retries cover it. Done.
   - A line with `->` and a status: that is what Render answers inside its network.
     Copy it here. If retries don't cover that status, fix it in a small PR.
4. Check **booknest-api → Logs** too: did the request arrive, and when?
5. Add a row to the log above with the result.

# Posting from this Mac: the handoff (Dennis, ChatGPT, or Claude's app on this Mac)
Page: http://localhost:8790. Decided 2026-12-23: no Facebook account, no paid service, no TikTok developer app. Signed in to Safari is NOT an API connection, and the page never calls it one.

| App | Route | Who presses the last button |
|---|---|---|
| YouTube | official connection, **Post it** on the page | Dennis, on the page |
| TikTok | Safari, helper allowed | helper, only after Dennis says yes in the chat |
| Instagram normal reel | Safari, helper allowed | helper, only after Dennis says yes in the chat |
| Instagram trial reel | Safari ONLY if a switch named **Trial** is visible and on. Otherwise the Instagram app on his phone | Dennis |
| Instagram and TikTok through Metricool | blocked until Jan 1 2027 (20 of 20 free posts used), then 20 a month | Claude's cloud session, after Dennis's OK |

In a Claude chat the skill `dennis-cayne-publisher` runs all of this. Dry run of one post: `python3 poster.py preview ID` (changes nothing).

## Every post by hand
1. Dennis presses **Post it in Safari** on the page, looks at the account, the video and the words, ticks the box himself and presses **Start**. That locks the post: no other route can send it.
2. He presses **Copy steps for a helper**. (Same text: `python3 poster.py helper ID`. It refuses before Start.) The text holds this one post: account, video path, cover, words, and every stop.
3. He pastes it into the helper.
4. Afterwards on the page: **It's posted** with the link (trial reel: tick **Trial was on** only if it was), or **I didn't post it**.

## Which helper
- **ChatGPT computer use:** has worked in this Mac's Safari: it saw @denniscayne on both sites and opened both upload windows (2026-12-23, nothing chosen, nothing uploaded).
- **Claude's app on this Mac:** start a new chat in the desktop app, not a cloud session, and paste the steps. When it asks for apps, allow **Safari** and **Finder** only. Claude's computer use can see Safari but not click or type in it (support.claude.com/en/articles/14128542), so it tells Dennis each click and checks every screen. Its built-in browser can click, but is not signed in: Dennis would have to sign in there himself.
- **Claude's cloud session:** has no screen. It can queue videos, check the page and use Metricool, never Safari.

## Stop and ask Dennis when
- the profile is not exactly @denniscayne (@denniscaynelive is wrong), or a sign-in page, a code or a permission question shows up
- it is a trial reel and no Trial switch is visible: Discard, then the phone (AirDrop the video, turn on **Trial** in the Instagram app). Never share it as a normal reel instead
- the last button is next. Every time
- the page hangs after the last button: look on the profile first, never click twice

Never: read cookies, passwords or keys.json; use an app's private addresses; sign in, out or switch accounts; change who can see the account; post to test something; send a post again that is under **Posted**.

## From Jan 1, Metricool (Claude's cloud session only)
`getScheduledPosts` first, then `poster.py metricool --accounts ... --used N --limit 20 --resets 2027-02-01`. Read `poster.py claude`, lock with `claude ID`, send exactly those fields (a trial reel is type TRIAL_REEL), then `done ID --note LINK`. If Metricool refuses: `back ID`, never as REEL instead.

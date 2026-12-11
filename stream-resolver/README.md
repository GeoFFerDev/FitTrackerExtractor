# FitTracker stream resolver

Small server that turns a YouTube video id into a playable audio URL, so the
web app can use `<audio>` instead of the restricted YouTube embed.

## Deploy on Render (free)

1. Push this `stream-resolver` folder to a GitHub repository (public is fine).
2. On https://render.com: **New > Web Service**, connect the repo.
3. Settings:
   - Runtime: **Python**
   - Build command: `pip install -r requirements.txt`
   - Start command: `python app.py`
   - Instance type: **Free**
4. Deploy, then open `https://<your-service>.onrender.com/health` - it should
   return `{"ok": true}`.
5. Give the service URL to the agent to wire into the app.

Notes:
- The free instance sleeps after ~15 min idle; the first request then takes
  ~30-60 s to wake. The app treats the resolver as one racing source, so it
  only delays a song, never blocks it.
- `yt-dlp` needs periodic updates when YouTube changes; redeploy to refresh.

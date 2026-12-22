# EQUITYVEDH add-on (live NSE + 3-post generator)
Copy these files over your project folder (keep your equityvedh.db, templates/, analytics/, services/demo_data.py):
app.py (patched) · collectors/nse_rss_live.py · services/segments.py · services/post_generator.py · templates/posts.html · data/segments.json · requirements.txt · Procfile · _env.example (rename to .env.example) · render.yaml

Local:  pip install -r requirements.txt
        python collectors/nse_rss_live.py --probe   (see raw feed items; verifies matching)
        python collectors/nse_rss_live.py           (one live fetch)
        python app.py                               (auto-fetches every 20 min)
Posts:  edit data/segments.json (real, sourced numbers) -> python services/segments.py -> open /company/<id>/posts

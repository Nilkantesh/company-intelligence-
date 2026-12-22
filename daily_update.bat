@echo off
cd /d C:\Users\nilka\Downloads\EQUITYVEDH_project\equityvedh
call .venv\Scripts\activate
python -m collectors.nse_rss_live
python -m collectors.index_data
git add equityvedh.db
git commit -m "Daily data update"
git push

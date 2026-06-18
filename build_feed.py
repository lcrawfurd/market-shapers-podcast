#!/usr/bin/env python3
"""Build a podcast RSS feed from downloaded audio + yt-dlp info JSON."""
import json, os, glob, html, subprocess
from datetime import datetime, timedelta
from xml.sax.saxutils import escape

BASE = "https://lcrawfurd.github.io/market-shapers-podcast/"
TITLE = "Market Shapers Interviews"
AUTHOR = "Michael Anderson"
DESC = ("Interviews by Michael Anderson on market shaping in global development — "
        "audio mirror of the YouTube series for podcast listening.")
LINK = "https://www.youtube.com/playlist?list=PLgUJNBq2_iPDIdWcbajgLyhaoymO-JjlC"

def hhmmss(sec):
    sec = int(round(float(sec)))
    return f"{sec//3600:02d}:{(sec%3600)//60:02d}:{sec%60:02d}"

eps = []
for mp3 in sorted(glob.glob("audio/*.mp3")):
    idx = os.path.splitext(os.path.basename(mp3))[0]
    info_path = f"audio/{idx}.info.json"
    info = json.load(open(info_path)) if os.path.exists(info_path) else {}
    size = os.path.getsize(mp3)
    eps.append({
        "idx": int(idx),
        "file": f"audio/{idx}.mp3",
        "title": info.get("title", f"Episode {idx}"),
        "desc": (info.get("description") or "")[:1500],
        "duration": hhmmss(info.get("duration", 0)),
        "size": size,
        "url": info.get("webpage_url", ""),
        "id": info.get("id", idx),
        "upload": info.get("upload_date"),  # YYYYMMDD
    })

# cover art: grab episode 1 thumbnail if available
cover = ""
if eps:
    t = None
    info1 = json.load(open(f"audio/{eps[0]['idx']:02d}.info.json"))
    t = info1.get("thumbnail")
    if t:
        try:
            subprocess.run(["curl", "-sL", "-o", "cover.jpg", t], check=True, timeout=30)
            if os.path.getsize("cover.jpg") > 1000:
                cover = BASE + "cover.jpg"
        except Exception:
            cover = ""

def pubdate(ep):
    # monotonic by playlist index so apps preserve series order; anchored to real upload date if present
    base = datetime(2025, 1, 1)
    if ep["upload"]:
        try:
            base = datetime.strptime(ep["upload"], "%Y%m%d")
        except Exception:
            pass
    d = base + timedelta(seconds=ep["idx"])
    return d.strftime("%a, %d %b %Y %H:%M:%S +0000")

items = []
for ep in eps:
    items.append(f"""    <item>
      <title>{escape(ep['title'])}</title>
      <description><![CDATA[{ep['desc']}]]></description>
      <itunes:summary><![CDATA[{ep['desc']}]]></itunes:summary>
      <enclosure url="{BASE}{ep['file']}" length="{ep['size']}" type="audio/mpeg"/>
      <guid isPermaLink="false">{escape(str(ep['id']))}</guid>
      <pubDate>{pubdate(ep)}</pubDate>
      <itunes:duration>{ep['duration']}</itunes:duration>
      <itunes:author>{escape(AUTHOR)}</itunes:author>
      <link>{escape(ep['url'])}</link>
    </item>""")

img_block = f"""  <itunes:image href="{cover}"/>
  <image><url>{cover}</url><title>{escape(TITLE)}</title><link>{escape(LINK)}</link></image>""" if cover else ""

feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:content="http://purl.org/rss/1.0/modules/content/">
<channel>
  <title>{escape(TITLE)}</title>
  <link>{escape(LINK)}</link>
  <language>en</language>
  <description>{escape(DESC)}</description>
  <itunes:author>{escape(AUTHOR)}</itunes:author>
  <itunes:summary>{escape(DESC)}</itunes:summary>
  <itunes:explicit>false</itunes:explicit>
  <itunes:category text="Society &amp; Culture"/>
{img_block}
{chr(10).join(items)}
</channel>
</rss>
"""
open("feed.xml", "w").write(feed)
print(f"Wrote feed.xml with {len(eps)} episodes; cover={'yes' if cover else 'no'}")
total = sum(e['size'] for e in eps)/1e6
print(f"Total audio: {total:.0f} MB")
for e in eps:
    print(f"  {e['idx']:02d}  {e['size']/1e6:5.1f}MB  {e['duration']}  {e['title'][:50]}")

import os
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import yt_dlp

app = FastAPI(
    title="Shadow Universal Downloader",
    description="All-in-One Engine with Integrated HTML Interface",
    version="3.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🌐 সরাসরি index.html ফাইলটিকে হোম পেজে সার্ভ করার রুট
@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return """
        <body style='background:#0a0b0f;color:#f87171;font-family:sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;'>
            <h3>⚠️ Error: index.html file not found in the root directory!</h3>
        </body>
        """

# 📡 অল-ইন-ওয়ান ভিডিও ডাউনলোডার এপিআই রুট
@app.get("/api/download")
def download_video(url: str = Query(..., description="Video URL from FB, TikTok, or YouTube")):
    if not url:
        raise HTTPException(status_code=400, detail="URL parameter is required")

    url_lower = url.lower()
    is_youtube = "youtube.com" in url_lower or "youtu.be" in url_lower
    is_tiktok = "tiktok.com" in url_lower
    is_facebook = "facebook.com" in url_lower or "fb.watch" in url_lower or "fb.com" in url_lower

    if not (is_youtube or is_tiktok or is_facebook):
        raise HTTPException(status_code=400, detail="Unsupported platform! Provide FB, TikTok, or YouTube link.")

    # 403 Forbidden বাইপাস করার জন্য কাস্টম হেডার ও ইউজার-এজেন্ট
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Sec-Fetch-Mode': 'navigate'
        }
    }

    if is_youtube:
        ydl_opts['format'] = 'best[ext=mp4]/best'
    else:
        ydl_opts['format'] = 'best'

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            video_data = info['entries'][0] if 'entries' in info else info

            video_url = video_data.get('url')
            title = video_data.get('title', 'Social Media Video')
            duration = video_data.get('duration', 0)
            thumbnail = video_data.get('thumbnail')
            uploader = video_data.get('uploader', 'Unknown')
            
            # ফেসবুক বা কিছু স্ট্রিমের ক্ষেত্রে এক্সট্রা ফিল্টারিং
            if not video_url and video_data.get('formats'):
                formats = [f for f in video_data['formats'] if f.get('url')]
                if formats:
                    video_url = formats[-1]['url']

            if not video_url:
                raise HTTPException(status_code=404, detail="Direct download link could not be extracted.")

            return {
                "status": "success",
                "platform": "YouTube" if is_youtube else ("TikTok" if is_tiktok else "Facebook"),
                "title": title,
                "duration_seconds": duration,
                "thumbnail": thumbnail,
                "uploader": uploader,
                "download_link": video_url
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
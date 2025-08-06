from flask import Flask, request, jsonify, redirect, render_template_string
import yt_dlp
import random
import string
import tempfile
import os

app = Flask(__name__)
redirect_links = {}

def generate_id(length=12):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

YOUTUBE_COOKIE_TEXT = """<YOUR_YT_COOKIE_HERE>"""  # Only used for YouTube

# =================== Main Route ===================
@app.route('/')
def index():
    video_url = request.args.get('url')

    # ========== API mode ==========
    if video_url:
        # Detect if YouTube link
        use_cookie = "youtube.com" in video_url or "youtu.be" in video_url

        tmp_cookie_path = None
        if use_cookie:
            with tempfile.NamedTemporaryFile(mode='w+', delete=False) as tmp_cookie_file:
                tmp_cookie_file.write(YOUTUBE_COOKIE_TEXT)
                tmp_cookie_path = tmp_cookie_file.name

        try:
            ydl_opts = {
                'quiet': True,
                'skip_download': True,
                'format': 'best[ext=mp4]/best',
            }

            if tmp_cookie_path:
                ydl_opts['cookiefile'] = tmp_cookie_path

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(video_url, download=False)
                direct_url = info["url"]
                title = info.get("title", "Unknown")
                short_id = generate_id()
                redirect_links[short_id] = direct_url

                return jsonify({
                    "status": "success",
                    "platform": info.get("extractor_key", "Unknown"),
                    "title": title,
                    "download_url": f"/p/?id={short_id}",
                    "powered_by": "t.me/anshapi"
                })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
        finally:
            if tmp_cookie_path and os.path.exists(tmp_cookie_path):
                os.remove(tmp_cookie_path)

    # ========== Web UI mode ==========
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <title>📥 All Social Media Video Downloader</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body { font-family: Arial; background: #f0f0f0; text-align: center; padding: 50px; }
            h1 { color: #333; }
            input { width: 80%; padding: 10px; font-size: 16px; }
            button { padding: 10px 20px; font-size: 16px; margin-top: 10px; }
            .output { margin-top: 20px; }
        </style>
    </head>
    <body>
        <h1>📥 All Social Media Downloader</h1>
        <p>Paste any YouTube, Instagram, Twitter, Facebook, TikTok, Reddit URL:</p>
        <input type="text" id="urlInput" placeholder="https://..."><br>
        <button onclick="fetchDownload()">Get Download Link</button>

        <div class="output" id="outputBox"></div>

        <script>
            async function fetchDownload() {
                const url = document.getElementById("urlInput").value;
                if (!url) {
                    alert("Please enter a URL.");
                    return;
                }
                const res = await fetch(`/?url=${encodeURIComponent(url)}`);
                const data = await res.json();

                const output = document.getElementById("outputBox");
                if (data.status === "success") {
                    output.innerHTML = `
                        <h3>${data.title}</h3>
                        <p>Platform: ${data.platform}</p>
                        <a href="${data.download_url}" target="_blank">
                            <button>🔗 Download Now</button>
                        </a>
                        <p><small>Powered by <a href="https://t.me/anshapi" target="_blank">AnshAPI</a></small></p>
                    `;
                } else {
                    output.innerHTML = `<p style="color:red;">${data.message}</p>`;
                }
            }
        </script>
    </body>
    </html>
    """)

# =================== Redirect ===================
@app.route('/p/')
def redirect_download():
    short_id = request.args.get('id')
    if short_id in redirect_links:
        return redirect(redirect_links[short_id])
    return jsonify({"error": "Invalid or expired ID"}), 404

# =================== Run ===================
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)

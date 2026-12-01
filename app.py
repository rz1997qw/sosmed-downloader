from flask_cors import CORS
from flask import Flask, request, render_template, send_file, jsonify, after_this_request
import yt_dlp
import os

app = Flask(__name__)
CORS(app)
DOWNLOAD_FOLDER = 'downloads'
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

COMMON_OPTS = {
    'quiet': True,
    'no_warnings': True,
    'http_headers': {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
    }
}

def deteksi_platform(url, extractor):
    u = url.lower()
    if 'instagram.com' in u or 'instagr.am' in u:
        return 'Instagram'
    if 'threads.net' in u or 'threads.com' in u:
        return 'Threads'
    if 'twitter.com' in u or 'x.com' in u:
        return 'X (Twitter)'
    if 'tiktok.com' in u:
        return 'TikTok'
    if 'youtube.com' in u or 'youtu.be' in u:
        return 'YouTube'
    if 'facebook.com' in u or 'fb.watch' in u:
        return 'Facebook'
    return extractor or 'Web'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/info', methods=['POST'])
def video_info():
    data = request.get_json()
    url = data.get('url', '').strip()
    if not url:
        return jsonify({'error': 'URL kosong'}), 400

    ydl_opts = {**COMMON_OPTS, 'skip_download': True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            dur = info.get('duration') or 0
            menit, detik = divmod(int(dur), 60)
            platform = deteksi_platform(url, info.get('extractor_key'))
            return jsonify({
                'title': info.get('title') or info.get('description') or 'Video Tanpa Judul',
                'thumbnail': info.get('thumbnail', ''),
                'platform': platform,
                'duration': f"{menit}:{detik:02d}" if dur else "N/A"
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/download', methods=['POST'])
def download_video():
    url = request.form['url']
    quality = request.form.get('quality', 'best')

    if quality == 'audio':
        fmt = 'bestaudio/best'
    elif quality == 'worst':
        fmt = 'worst[ext=mp4]/worst'
    else:
        fmt = 'best[ext=mp4]/best'

    ydl_opts = {
        **COMMON_OPTS,
        'format': fmt,
        'outtmpl': os.path.join(DOWNLOAD_FOLDER, '%(id)s.%(ext)s'),
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

        @after_this_request
        def remove_file(response):
            try:
                if os.path.exists(filename):
                    os.remove(filename)
            except Exception:
                pass
            return response

        return send_file(filename, as_attachment=True)
    except Exception as e:
        return f"Gagal mengunduh video: {str(e)}"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)


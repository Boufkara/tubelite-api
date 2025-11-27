from flask import Flask, request, jsonify
from flask_cors import CORS
import yt_dlp
import os
from pathlib import Path

app = Flask(__name__)
CORS(app)

# تحديد مجلد التنزيلات تلقائياً في جهازك (Windows/Mac)
DOWNLOAD_FOLDER = str(Path.home() / "Downloads")

def format_size(bytes_val):
    if not bytes_val: return "Inconnu"
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_val < 1024:
            return f"{bytes_val:.1f} {unit}"
        bytes_val /= 1024
    return f"{bytes_val:.1f} TB"

@app.route('/api/info', methods=['POST'])
def get_video_info():
    data = request.get_json()
    url = data.get('url')

    if not url:
        return jsonify({'error': 'Lien invalide'}), 400

    ydl_opts = {'quiet': True, 'no_warnings': True}

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            formats = []
            
            for f in info.get('formats', []):
                if 'manifest' in f.get('url', ''): continue
                
                is_video = f.get('vcodec') != 'none'
                is_audio = f.get('acodec') != 'none'
                filesize = f.get('filesize') or f.get('filesize_approx')

                # فلترة ذكية لـ MP4 و MP3
                if is_video and f.get('ext') == 'mp4' and is_audio:
                    formats.append({
                        'type': 'video',
                        'label': 'Vidéo MP4',
                        'quality': f"{f.get('height')}p",
                        'ext': 'mp4',
                        'filesize': format_size(filesize),
                        'url': f['url'],
                        'format_id': f['format_id'] # مهم جداً للتحميل السريع
                    })
                elif not is_video and is_audio and f.get('ext') == 'm4a':
                    formats.append({
                        'type': 'audio',
                        'label': 'Audio (MP3/M4A)',
                        'quality': 'Haute Qualité',
                        'ext': 'mp3',
                        'filesize': format_size(filesize),
                        'url': f['url'],
                        'format_id': f['format_id']
                    })

            formats.sort(key=lambda x: (x['type'] == 'audio', x['quality']), reverse=True)

            return jsonify({
                'title': info.get('title'),
                'thumbnail': info.get('thumbnail'),
                'uploader': info.get('uploader'),
                'formats': formats
            })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# --- نقطة النهاية الجديدة للتحميل السريع ---
@app.route('/api/download_fast', methods=['POST'])
def download_fast():
    data = request.get_json()
    url = data.get('url')
    format_id = data.get('format_id')
    
    # إعدادات التحميل إلى مجلد التنزيلات
    ydl_opts = {
        'format': format_id,
        'outtmpl': f'{DOWNLOAD_FOLDER}/%(title)s.%(ext)s',
        'quiet': False, # إظهار التقدم في الشاشة السوداء
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        return jsonify({'success': True, 'path': DOWNLOAD_FOLDER})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # تشغيل السيرفر
    app.run(debug=True, host='0.0.0.0', port=5000)
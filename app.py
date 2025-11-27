from flask import Flask, request, jsonify
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)

@app.route('/')
def home():
    return "TubeLite Backend is Running - AntiBot Mode"

@app.route('/api/info', methods=['POST'])
def get_video_info():
    data = request.get_json()
    url = data.get('url')
    if not url: return jsonify({'error': 'No URL provided'}), 400

    # إعدادات خاصة لخداع يوتيوب (Anti-Bot)
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        # هذا السطر هو السر: نخبر يوتيوب أننا تطبيق موبايل ولسنا متصفح ويب
        'extractor_args': {
            'youtube': {
                'player_client': ['android', 'ios'],
                'skip': ['dash', 'hls']
            }
        },
        'format': 'best',
        'nocheckcertificate': True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # نحاول جلب المعلومات
            info = ydl.extract_info(url, download=False)
            formats = []
            
            for f in info.get('formats', []):
                if 'manifest' in f.get('url', ''): continue
                
                is_video = f.get('vcodec') != 'none'
                is_audio = f.get('acodec') != 'none'
                
                # نأخذ الروابط التي تحتوي على ملفات مباشرة
                if (is_video and f.get('ext') == 'mp4' and is_audio) or (not is_video and is_audio and f.get('ext') == 'm4a'):
                    formats.append({
                        'label': 'Vidéo MP4' if is_video else 'Audio MP3',
                        'quality': f"{f.get('height')}p" if is_video else 'Haute Qualité',
                        'ext': 'mp4' if is_video else 'mp3',
                        'filesize': 'Taille inconnue', 
                        'url': f['url'],
                        'type': 'video' if is_video else 'audio'
                    })

            formats.sort(key=lambda x: (x['type'] == 'audio', x['quality']), reverse=True)
            
            return jsonify({
                'title': info.get('title'),
                'thumbnail': info.get('thumbnail'),
                'uploader': info.get('uploader'),
                'formats': formats
            })

    except Exception as e:
        # طباعة الخطأ في حال حدوثه
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)

import os
import subprocess
import uuid
import yt_dlp
from flask import Flask, request, render_template, send_file, redirect, url_for

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

@app.route('/', methods=['GET'])
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process_video():
    url = request.form.get('url')

    if not url:
        return "No URL provided", 400

    # Generate unique ID for this process
    job_id = str(uuid.uuid4())
    download_path = os.path.join(app.config['UPLOAD_FOLDER'], f"download_{job_id}.mp4")

    # Download using yt-dlp
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'outtmpl': download_path,
        'merge_output_format': 'mp4'
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info_dict = ydl.extract_info(url, download=True)
            video_title = info_dict.get('title', 'video')
            # Sanitize title to prevent filename issues
            safe_title = "".join([c for c in video_title if c.isalpha() or c.isdigit() or c==' ']).rstrip()
    except Exception as e:
        return f"Error downloading video: {str(e)}", 500

    output_filename = f"4k_upscaled_{safe_title}_{job_id}.mp4"
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

    # ffmpeg 4K scaling only
    command = [
        'ffmpeg', '-y', '-i', download_path,
        '-vf', 'scale=3840:2160',
        '-c:v', 'libx264', '-crf', '23', '-preset', 'fast',
        '-c:a', 'copy',
        output_path
    ]

    try:
        subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as e:
        return f"Error processing video: {e.stderr.decode('utf-8')}", 500

    return send_file(output_path, as_attachment=True, download_name=f"4k_{safe_title}.mp4")

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=3000)

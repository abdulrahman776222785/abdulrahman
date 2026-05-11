import json
import logging
import os
import shutil
import subprocess
import requests
import threading
import uuid
import yt_dlp
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings
from src.core.downloader import get_engine

logger = logging.getLogger(__name__)

# تحديد مجلد التنزيل النهائي المطلوب
DOWNLOAD_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "AbdulrahmanDownloader")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
engine = get_engine(DOWNLOAD_DIR)

# لتخزين المجلد المختار
selected_folder = None

def check_ffmpeg():
    if shutil.which('ffmpeg'):
        return True
    paths_to_check = [
        os.path.join(os.path.dirname(__file__), '..', '..', 'myvenv', 'Scripts', 'ffmpeg.exe'),
        r'C:\ffmpeg\bin\ffmpeg.exe'
    ]
    for path in paths_to_check:
        if os.path.exists(path):
            return True
    return False


def check_node():
    paths_to_check = ['node', 'node.exe']
    for path in paths_to_check:
        try:
            subprocess.run([path, '--version'], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
    return False


@csrf_exempt
@require_POST
def set_folder(request):
    # هذه الوظيفة مجرد تأكيد لاختيار المجلد في الواجهة الأمامية.
    # الحفظ الفعلي يتم عبر FM.save(blob) في المتصفح.
    return JsonResponse({'status': 'ok'})


# إعداد مجلد التحميل
DOWNLOAD_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "AbdulrahmanDownloader")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# تخزين التقدم (يمكن تحسينه بـ Redis أو database)
progress_data = {}


def _create_progress(download_id, filename, status='fetching'):
    progress_data[download_id] = {
        'filename': filename,
        'progress': 0,
        'status': status,
        'speed': '',
        'eta': '',
        'error': None,
        'path': None,
    }


def _update_progress(download_id, progress, speed='', eta=''):
    if download_id not in progress_data:
        return
    entry = progress_data[download_id]
    entry['progress'] = round(progress, 1)
    entry['speed'] = speed or entry.get('speed', '')
    entry['eta'] = eta or entry.get('eta', '')
    if entry['status'] not in ['downloading', 'completed']:
        entry['status'] = 'downloading'


def _finalize_progress(download_id, status, path=None, error=None):
    if download_id not in progress_data:
        return
    entry = progress_data[download_id]
    entry['status'] = status
    if status == 'completed':
        entry['progress'] = 100
        entry['path'] = path
        # Update filename with actual filename from path if available
        if path:
            import os
            actual_filename = os.path.basename(path)
            entry['filename'] = actual_filename
    else:
        entry['error'] = error


def _progress_callback(download_id):
    def callback(progress_obj):
        _update_progress(download_id, progress_obj.progress, progress_obj.speed, progress_obj.eta)
    return callback


def _download_direct_task(download_id, url, filename):
    try:
        downloaded_path = engine.download_file_sync(url, filename, progress_callback=_progress_callback(download_id))
        _finalize_progress(download_id, 'completed', path=downloaded_path)
    except Exception as e:
        logger.error(f'direct download error [{download_id}]: {e}')
        _finalize_progress(download_id, 'failed', error=str(e))


def _download_ytdl_task(download_id, url, options, filename):
    try:
        downloaded_path = engine.download_sync(url, options, progress_callback=_progress_callback(download_id), filename=filename)
        _finalize_progress(download_id, 'completed', path=downloaded_path)
    except Exception as e:
        logger.error(f'yt-dlp download error [{download_id}]: {e}')
        _finalize_progress(download_id, 'failed', error=str(e))


def index(request):
    return render(request, 'index.html')


def get_playlist_info(request):
    url = request.GET.get('url', '').strip()
    if not url:
        return JsonResponse({'status': 'error', 'message': 'عنوان URL مطلوب'}, status=400)

    ydl_opts = {
        'extract_flat': 'in_playlist',
        'quiet': True,
        'skip_download': True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if info and 'entries' in info:
                entries = info.get('entries') or []
                count = len(entries)
                title = info.get('title') or 'قائمة تشغيل'
                return JsonResponse({'status': 'success', 'count': count, 'title': title})
            return JsonResponse({'status': 'error', 'message': 'ليست قائمة تشغيل'}, status=400)
    except Exception as e:
        logger.error(f'playlist info error: {e}')
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@csrf_exempt
def download_video(request):
    try:
        data = json.loads(request.body)
        url = data.get('url')
        quality = data.get('quality', 'best')
        audio_only = data.get('audio_only', True)
        filename = data.get('filename')

        if not url:
            return JsonResponse({'error': 'URL مطلوب'}, status=400)

        has_ffmpeg = check_ffmpeg()
        has_node = check_node()
        if not has_node:
            logger.warning('Node.js غير موجود في PATH؛ قد لا تعمل بعض المواقع التي تحتاج JavaScript.')

        base_options = {
            'concurrent_fragment_downloads': 16,
            'fragment_retries': 10,
            'skip_unavailable_fragments': True,
            'no_part': True,
            'noprogress': False,
            'quiet': False,
            'outtmpl': os.path.join(DOWNLOAD_DIR, '%(title)s.%(ext)s'),
            'noplaylist': False,       # allow full playlist download
            'extract_flat': False,     # fetch full item metadata for each playlist video
            'playlist_items': '1-500', # optional, supports large playlists without truncation
            'restrictfilenames': False,
        }
        if has_node:
            base_options['javascript_runtime'] = 'node'

        audio_format = data.get('format', 'mp3') if audio_only else None
        options = base_options.copy()

        if audio_only:
            if not has_ffmpeg and audio_format in ['mp3', 'm4a']:
                return JsonResponse({'error': 'ffmpeg مطلوب لتحويل الصوت إلى MP3 أو M4A.'}, status=400)
            options['format'] = 'bestaudio/best'
            options['outtmpl'] = os.path.join(DOWNLOAD_DIR, '%(title)s.%(ext)s')
            if has_ffmpeg:
                options['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'm4a' if audio_format == 'm4a' else 'mp3',
                    'preferredquality': '192',
                }]
        else:
            if quality and str(quality).isdigit():
                options['format'] = f'bestvideo[height<={quality}]+bestaudio/best'
            else:
                options['format'] = 'bestvideo+bestaudio/best'
            options['merge_output_format'] = 'mp4'
            options['outtmpl'] = os.path.join(DOWNLOAD_DIR, '%(title)s.%(ext)s')

        direct_file_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.svg', '.mp4', '.mp3', '.m4a', '.webm']
        is_direct_file = any(url.lower().endswith(ext) for ext in direct_file_extensions) or 'drive.google.com' in url or 'dropbox.com' in url

        download_id = str(uuid.uuid4())
        # Don't generate filename here - let yt-dlp use the video title via template
        # We'll use a temporary name for progress tracking, the actual filename will come from yt-dlp
        _create_progress(download_id, "unknown", status='fetching')

        if is_direct_file:
            thread = threading.Thread(target=_download_direct_task, args=(download_id, url, filename), daemon=True)
            thread.start()
        else:
            if not has_ffmpeg and not audio_only:
                return JsonResponse({'error': 'ffmpeg مطلوب لتحميل الفيديو. ثبت ffmpeg ثم أعد المحاولة.'}, status=400)
            thread = threading.Thread(target=_download_ytdl_task, args=(download_id, url, options, None), daemon=True)
            thread.start()

        return JsonResponse({'download_id': download_id, 'status': 'started', 'filename': filename})
    except Exception as e:
        logger.error(f'download_video error: {e}')
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def get_progress(request):
    download_id = request.GET.get('id')
    if download_id and download_id in progress_data:
        return JsonResponse(progress_data[download_id])
    return JsonResponse({'progress': 0, 'status': 'unknown'})


@csrf_exempt
def download_file(request, download_id):
    # هذه الدالة موجودة للتوافق مع مسار URL الموجود في urls.py.
    # في النسخة الحالية لا يتم استخدامها مباشرة، поэтому تُرجع رسالة جاهزة.
    return JsonResponse({'error': 'هذه الخاصية غير متوفرة حالياً.'}, status=404)
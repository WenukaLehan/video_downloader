# from fastapi import FastAPI, HTTPException, Request
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.responses import StreamingResponse, JSONResponse
# from pydantic import BaseModel
# from pathlib import Path
# from yt_dlp import YoutubeDL
# import yt_dlp
# import logging
# import uvicorn
# import os
# import sys
#
# # --- FastAPI init ---
# app = FastAPI()
#
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],  # allow all origins
#     allow_credentials=False,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )
#
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger("downloader")
#
#
# # --- Models ---
# class VideoRequest(BaseModel):
#     url: str
#     with_watermark: bool = False
#     username: str | None = None   # for private login
#     password: str | None = None
#
#
# class DownloadRequest(BaseModel):
#     url: str
#     res: str = "1080"
#     format: str = "mp4"  # mp4 | mp3
#     username: str | None = None
#     password: str | None = None
#
#
# # --- Utils ---
# def build_format(res: int, as_mp3: bool = False) -> str:
#     if as_mp3:
#         return "bestaudio/best"
#     return (
#         f"bestvideo[height<={res}][vcodec^=avc1][ext=mp4]+bestaudio[acodec^=mp4a]/"
#         f"bestvideo[height<={res}]+bestaudio/"
#         f"best[height<={res}]/best"
#     )
#
#
# def on_progress(d):
#     if d.get("status") == "downloading":
#         p = d.get("_percent_str", "").strip()
#         s = d.get("_speed_str", "").strip()
#         eta = d.get("eta")
#         sys.stdout.write(f"\rDownloading: {p} at {s} ETA {eta}s")
#         sys.stdout.flush()
#     elif d.get("status") == "finished":
#         print("\nDownload finished, merging...")
#
#
# def run_ydl(url: str, out: str, res: int, as_mp3: bool, username=None, password=None):
#     out_dir = Path(out).expanduser().resolve()
#     out_dir.mkdir(parents=True, exist_ok=True)
#
#     ydl_opts = {
#         "format": build_format(res, as_mp3),
#         "merge_output_format": "mp3" if as_mp3 else "mp4",
#         "outtmpl": str(out_dir / "[%(id)s].%(ext)s"),
#         "noplaylist": True,
#         "progress_hooks": [on_progress],
#         "concurrent_fragment_downloads": 4,
#         "retries": 5,
#         "fragment_retries": 5,
#         "ignoreerrors": False,
#         "quiet": False,
#     }
#
#     # Private login support
#     if username and password:
#         ydl_opts["username"] = username
#         ydl_opts["password"] = password
#
#     with YoutubeDL(ydl_opts) as ydl:
#         info = ydl.extract_info(url, download=True)
#         filepath = ydl.prepare_filename(info)
#         return filepath
#
#
# # --- Routes ---
# @app.post("/get-video-info")
# async def get_video_info(request: VideoRequest):
#     try:
#         ydl_opts = {"quiet": True, "noplaylist": True, "skip_download": True}
#
#         if request.username and request.password:
#             ydl_opts["username"] = request.username
#             ydl_opts["password"] = request.password
#
#         with yt_dlp.YoutubeDL(ydl_opts) as ydl:
#             info = ydl.extract_info(request.url, download=False)
#
#         formats = info.get("formats", []) or []
#         available = []
#         for fmt in formats:
#             if fmt.get("vcodec") != "none" or fmt.get("acodec") != "none":
#                 filesize = fmt.get("filesize") or fmt.get("filesize_approx")
#                 human_size = f"{filesize/1024/1024:.2f} MB" if filesize else None
#                 available.append(
#                     {
#                         "format_id": fmt.get("format_id"),
#                         "quality": fmt.get("format_note") or fmt.get("resolution"),
#                         "ext": fmt.get("ext"),
#                         "filesize": filesize,
#                         "human_filesize": human_size,
#                         "fps": fmt.get("fps"),
#                         "url": fmt.get("url"),
#                     }
#                 )
#
#         if not available:
#             raise HTTPException(status_code=404, detail="No downloadable formats found")
#
#         return JSONResponse(
#             {
#                 "title": info.get("title", "video"),
#                 "formats": available,
#                 "thumbnail": info.get("thumbnail"),
#                 "extractor": info.get("extractor_key", "Unknown"),
#             }
#         )
#     except Exception as e:
#         logger.exception("get-video-info failed")
#         raise HTTPException(status_code=500, detail=str(e))
#
#
# @app.post("/download")
# async def download_video(request: DownloadRequest):
#     try:
#         res = int(request.res)
#         as_mp3 = request.format.lower() == "mp3"
#
#         file_path = run_ydl(
#             request.url,
#             out="downloads",
#             res=res,
#             as_mp3=as_mp3,
#             username=request.username,
#             password=request.password,
#         )
#
#         def iterfile():
#             with open(file_path, "rb") as f:
#                 yield from f
#
#         return StreamingResponse(
#             iterfile(),
#             media_type="audio/mpeg" if as_mp3 else "video/mp4",
#             headers={"Content-Disposition": f"attachment; filename={os.path.basename(file_path)}"},
#         )
#     except Exception as e:
#         logger.error(f"Download error: {e}")
#         raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")
#
#
# # --- Main ---
# if __name__ == "__main__":
#     uvicorn.run(app, host="0.0.0.0", port=8000)








# ==============================================================================================================================
from pathlib import Path
import os
import sys
import logging
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
import uvicorn
from yt_dlp import YoutubeDL

# ---- app + CORS ----
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # allow all origins for development; lock this down in production
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- logging ----
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("video_api")

# ---- request models ----
class VideoRequest(BaseModel):
    url: str
    with_watermark: bool = False


class DownloadRequest(BaseModel):
    url: str
    filename: Optional[str] = None  # optional desired filename
    res: Optional[str] = "1080"     # resolution as string (e.g. "1080")


# ---- helpers ----
def build_format(res: int) -> str:
    """
    Prefer mp4-friendly codecs and avoid re-encoding where possible.
    """
    return (
        f"bestvideo[height<={res}][vcodec^=avc1][ext=mp4]+bestaudio[acodec^=mp4a]/"
        f"bestvideo[height<={res}]+bestaudio/best[height<={res}]/best"
    )


def on_progress(d):
    # simple progress hook for console output
    status = d.get("status")
    if status == "downloading":
        p = d.get("_percent_str", "").strip()
        s = d.get("_speed_str", "").strip()
        eta = d.get("eta")
        sys.stdout.write(f"\rDownloading: {p} at {s} ETA {eta}s")
        sys.stdout.flush()
    elif status == "finished":
        sys.stdout.write("\nDownload finished, merging...\n")
        sys.stdout.flush()


def download_file(url: str, res: int = 1080, out_dir: str = "downloads", ffmpeg_location: Optional[str] = None) -> str:
    """
    Download the video using yt-dlp and return the final file path.
    """
    out_path = Path(out_dir).expanduser().resolve()
    out_path.mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        "format": build_format(res),
        "merge_output_format": "mp4",
        "outtmpl": str(out_path / "%(title)s [%(id)s].%(ext)s"),
        "noplaylist": True,
        "progress_hooks": [on_progress],
        "concurrent_fragment_downloads": 4,
        "retries": 5,
        "fragment_retries": 5,
        "ignoreerrors": False,
        "quiet": True,   # mute verbose yt-dlp logs; progress hook still prints
        "no_warnings": True,
    }

    if ffmpeg_location:
        ydl_opts["ffmpeg_location"] = ffmpeg_location

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        # prepare_filename works even if requested_downloads not present
        filepath = ydl.prepare_filename(info)
        if not Path(filepath).exists():
            # Sometimes merge creates .mp4 with different name; try replacing ext
            alt = str(Path(filepath).with_suffix(".mp4"))
            if Path(alt).exists():
                filepath = alt
            else:
                raise RuntimeError("Downloaded file not found after yt-dlp run")
        return filepath


# ---- endpoints ----
@app.post("/get-video-info")
async def get_video_info(request: VideoRequest):
    try:
        ydl_opts = {
            "quiet": True,
            "noplaylist": True,
            "skip_download": True,
        }
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(request.url, download=False)
        formats = info.get("formats", []) or []

        available = []
        for fmt in formats:
            # only video-containing formats and common containers
            if fmt.get("vcodec") != "none" and fmt.get("ext") in ("mp4", "webm", "m4a", "mov"):
                filesize = fmt.get("filesize") or fmt.get("filesize_approx") or None
                fps = fmt.get("fps") or None
                resolution = fmt.get("format_note") or fmt.get("resolution") or fmt.get("height") or "unknown"
                human_size = None
                if filesize:
                    mb = filesize / (1024 * 1024)
                    human_size = f"{mb:.2f} MB"
                available.append(
                    {
                        "format_id": fmt.get("format_id"),
                        "quality": str(resolution),
                        "url": fmt.get("url"),
                        "ext": fmt.get("ext"),
                        "filesize": filesize,
                        "human_filesize": human_size,
                        "fps": fps,
                    }
                )

        if not available:
            raise HTTPException(status_code=404, detail="No downloadable formats found")

        extractor = info.get("extractor_key", "Unknown")
        # TikTok watermark behavior - if requested, try to favor 'download' format id
        if "tiktok" in extractor.lower() and request.with_watermark:
            watermarked = [f for f in available if f["format_id"] == "download"]
            if watermarked:
                available = watermarked

        return JSONResponse(
            {
                "title": info.get("title", "video"),
                "formats": available,
                "thumbnail": info.get("thumbnail"),
                "extractor": extractor,
            }
        )
    except Exception as e:
        logger.exception("get-video-info failed")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/download")
async def download_endpoint(req: DownloadRequest):
    """
    Downloads the requested URL server-side using yt-dlp then streams it back.
    Body: { "url": "...", "filename": "optional_name.mp4", "res": "1080" }
    """
    try:
        res_int = int(req.res or "1080")
    except Exception:
        res_int = 1080

    try:
        file_path = download_file(req.url, res=res_int, out_dir="downloads")
    except Exception as e:
        logger.exception("Download failed")
        raise HTTPException(status_code=500, detail=f"Download failed: {e}")

    # If the user provided a filename, use it for the Content-Disposition
    response_name = req.filename or os.path.basename(file_path)

    if not Path(file_path).exists():
        raise HTTPException(status_code=500, detail="Downloaded file not found")

    def iterfile():
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(8192)
                if not chunk:
                    break
                yield chunk

    headers = {
        "Content-Disposition": f'attachment; filename="{response_name}"'
    }
    return StreamingResponse(iterfile(), media_type="video/mp4", headers=headers)


# ---- run ----
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)






# -------------------------------------------------------------------------------------------------------------------------
# from fastapi import FastAPI, HTTPException
# # from fastapi.middleware.cors import CORSMiddleware
# # import yt_dlp
# # import uvicorn
# # from pydantic import BaseModel
# # import logging
# #
# # app = FastAPI()
# #
# # # Enable CORS
# # app.add_middleware(
# #     CORSMiddleware,
# #     allow_origins=["*"],
# #     allow_credentials=True,
# #     allow_methods=["*"],
# #     allow_headers=["*"],
# # )
# #
# # # Logging
# # logging.basicConfig(level=logging.INFO)
# # logger = logging.getLogger(__name__)
# #
# #
# # class VideoRequest(BaseModel):
# #     url: str
# #     with_watermark: bool = False  # New parameter for TikTok watermark option
# #
# #
# # @app.post("/get-video-info")
# # async def get_video_info(request: VideoRequest):
# #     try:
# #         ydl_opts = {
# #             'quiet': True,
# #             'format': 'bestvideo+bestaudio/best',
# #             'noplaylist': True,
# #         }
# #         with yt_dlp.YoutubeDL(ydl_opts) as ydl:
# #             info = ydl.extract_info(request.url, download=False)
# #             formats = info.get('formats', [])
# #
# #             # Filter video formats
# #             available_formats = []
# #             for fmt in formats:
# #                 if fmt.get('vcodec') != 'none' and fmt.get('ext') in ['mp4', 'webm']:
# #                     quality = fmt.get('format_note', 'unknown') or fmt.get('resolution', 'unknown')
# #                     available_formats.append({
# #                         'format_id': fmt['format_id'],
# #                         'quality': quality,
# #                         'url': fmt['url'],
# #                         'ext': fmt['ext']
# #                     })
# #
# #             if not available_formats:
# #                 raise HTTPException(status_code=404, detail="No downloadable formats found")
# #
# #             # TikTok watermark handling
# #             extractor = info.get('extractor_key', '').lower()
# #             if 'tiktok' in extractor and request.with_watermark:
# #                 # Filter to watermarked format if available
# #                 watermarked_formats = [f for f in available_formats if f['format_id'] == 'download']
# #                 if watermarked_formats:
# #                     available_formats = watermarked_formats
# #                 else:
# #                     logger.warning("Watermarked format 'download' not found; falling back to all formats")
# #
# #             return {
# #                 'title': info.get('title', 'video'),
# #                 'formats': available_formats,
# #                 'thumbnail': info.get('thumbnail'),  # Added for frontend preview
# #                 'extractor': info.get('extractor_key', 'Unknown')  # Platform info
# #             }
# #     except Exception as e:
# #         logger.error(f"Error processing URL {request.url}: {str(e)}")
# #         raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
# #
# #
# # if __name__ == "__main__":
# #     uvicorn.run(app, host="0.0.0.0", port=8000)
#
# from fastapi import FastAPI, HTTPException, Request
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.responses import StreamingResponse, JSONResponse
# from pydantic import BaseModel
# import yt_dlp
# import requests
# import logging
# import uvicorn
# import math
#
# import argparse
# import os
# import sys
# from pathlib import Path
# from yt_dlp import YoutubeDL
#
# app = FastAPI()
#
# from fastapi.middleware.cors import CORSMiddleware
#
# origins = [
#     "http://127.0.0.1:5500",
#     "http://localhost:5500",
#     "http://112.135.72.118:0",
#     "https://112.135.72.118:0",
#     "http://localhost:8000",
#     "https://*.ngrok-free.app",  # allow any ngrok subdomain
# ]
#
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=False,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )
#
#
#
#
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger("downloader")
#
#
# class VideoRequest(BaseModel):
#     url: str
#     with_watermark: bool = False
#
#
# class DownloadRequest(BaseModel):
#     url: str
#     filename: str
#     res: str
#
#
# @app.post("/get-video-info")
# async def get_video_info(request: VideoRequest):
#     try:
#         ydl_opts = {
#             "quiet": True,
#             "noplaylist": True,
#             "skip_download": True,
#         }
#         with yt_dlp.YoutubeDL(ydl_opts) as ydl:
#             info = ydl.extract_info(request.url, download=False)
#         formats = info.get("formats", []) or []
#
#         available = []
#         for fmt in formats:
#             # only video containing video codec and common containers
#             if fmt.get("vcodec") != "none" and fmt.get("ext") in ("mp4", "webm", "m4a", "mov"):
#                 filesize = fmt.get("filesize") or fmt.get("filesize_approx") or None
#                 fps = fmt.get("fps") or None
#                 resolution = fmt.get("format_note") or fmt.get("resolution") or fmt.get("height") or "unknown"
#                 quality_label = f"{resolution}"
#                 # add human filesize
#                 human_size = None
#                 if filesize:
#                     mb = filesize / (1024 * 1024)
#                     human_size = f"{mb:.2f} MB"
#                 available.append(
#                     {
#                         "format_id": fmt.get("format_id"),
#                         "quality": quality_label,
#                         "url": fmt.get("url"),
#                         "ext": fmt.get("ext"),
#                         "filesize": filesize,
#                         "human_filesize": human_size,
#                         "fps": fps,
#                     }
#                 )
#
#         if not available:
#             raise HTTPException(status_code=404, detail="No downloadable formats found")
#
#         extractor = info.get("extractor_key", "Unknown")
#         # TikTok watermark behavior - keep simple: if user asked, try to find format with id 'download'
#         if "tiktok" in extractor.lower() and request.with_watermark:
#             watermarked = [f for f in available if f["format_id"] == "download"]
#             if watermarked:
#                 available = watermarked
#
#         return JSONResponse(
#             {
#                 "title": info.get("title", "video"),
#                 "formats": available,
#                 "thumbnail": info.get("thumbnail"),
#                 "extractor": extractor,
#             }
#         )
#     except Exception as e:
#         logger.exception("get-video-info failed")
#         raise HTTPException(status_code=500, detail=str(e))
#
#
# # @app.post("/download")
# # async def download(req: DownloadRequest):
# #     """
# #     Proxy download endpoint.
# #     Body: { "direct_url": "...", "filename": "optional_name.mp4" }
# #     Streams the content from the remote CDN and returns it to the browser with CORS allowed.
# #     """
# #     direct = req.direct_url
# #     if not direct:
# #         raise HTTPException(status_code=400, detail="direct_url required")
# #
# #     # Stream from remote using requests
# #     try:
# #         remote = requests.get(direct, stream=True, timeout=20, headers={"User-Agent": "python-requests/2.x"})
# #         remote.raise_for_status()
# #     except Exception as e:
# #         logger.exception("Failed to fetch remote url")
# #         raise HTTPException(status_code=502, detail=f"Failed to fetch remote: {e}")
# #
# #     # infer filename
# #     filename = req.filename or direct.split("?")[0].split("/")[-1] or "video"
# #     # sanitize a bit
# #     filename = filename.replace('"', "").replace("'", "")
# #
# #     def iter_stream():
# #         try:
# #             for chunk in remote.iter_content(chunk_size=8192):
# #                 if chunk:
# #                     yield chunk
# #         finally:
# #             remote.close()
# #
# #     content_length = remote.headers.get("Content-Length")
# #     headers = {
# #         "Content-Disposition": f'attachment; filename="{filename}"',
# #         "Content-Type": remote.headers.get("Content-Type", "application/octet-stream"),
# #     }
# #     if content_length:
# #         headers["Content-Length"] = content_length
# #
# #     return StreamingResponse(iter_stream(), headers=headers)
#
# from fastapi.responses import StreamingResponse
# import os
#
#
# def build_format(res:int) -> str:
#     """
#     Prefer MP4-friendly codecs to avoid re-encoding:
#     - avc1 (H.264) video
#     - mp4a audio
#     Fallbacks included if those aren't available.
#     """
#     return (
#         f"bestvideo[height<={res}][vcodec^=avc1][ext=mp4]+bestaudio[acodec^=mp4a]/"
#         f"bestvideo[height<={res}]+bestaudio/"
#         f"best[height<={res}]/best"
#     )
#
# def download(url:str, res:int=1080, out:str='.', ffmpeg_location:str|None=None):
#     out_dir = Path(out).expanduser().resolve()
#     out_dir.mkdir(parents=True, exist_ok=True)
#
#     ydl_opts = {
#         "format": build_format(res),
#         "merge_output_format": "mp4",
#         # "outtmpl": str(out_dir / "%(title)s [%(id)s].%(ext)s"),
#         "outtmpl": str(out_dir / "[%(id)s].%(ext)s"),
#         "noplaylist": True,
#         "progress_hooks": [on_progress],
#         # Safer defaults
#         "concurrent_fragment_downloads": 4,
#         "retries": 5,
#         "fragment_retries": 5,
#         "ignoreerrors": False,
#         "quiet": False,
#         "no_warnings": False,
#     }
#
#     if ffmpeg_location:
#         ydl_opts["ffmpeg_location"] = ffmpeg_location
#
#     with YoutubeDL(ydl_opts) as ydl:
#         info = ydl.extract_info(url, download=True)
#         # Try to print the final file path(s)
#         paths = []
#         # yt-dlp >=2023 provides requested_downloads list with filepaths
#         # for req in info.get("requested_downloads", []):
#         #     p = req.get("filepath")
#         #     if p: paths.append(p)
#
#         # Fallback to general filename
#         if not paths:
#             p = ydl.prepare_filename(info)
#             if p: paths.append(p)
#             return (p)
#         print("\nSaved file(s):")
#         for p in paths:
#             print(" -", p)
#             filename = p.split("VideoAPI\\")[-1]
#         return (filename)
#
#
#
#
# @app.post("/download")
# async def download_video(request: DownloadRequest):
#     try:
#         # ydl_opts = {
#         #     "format": "bestvideo+bestaudio/best",
#         #     "noplaylist": True,
#         #     "outtmpl": "downloads/%(title)s.%(ext)s",
#         # }
#         # with yt_dlp.YoutubeDL(ydl_opts) as ydl:
#         #     info = ydl.extract_info(request.url, download=True)
#         #     file_path = ydl.prepare_filename(info)
#
#         res = int(request.res)
#
#         file_path = download.download(request.url, res=res, out='downloads')
#
#
#
#         def iterfile():
#             with open(file_path, mode="rb") as file_like:
#                 yield from file_like
#
#         return StreamingResponse(iterfile(), media_type="video/mp4", headers={
#             "Content-Disposition": f"attachment; filename={os.path.basename(file_path)}"
#         })
#     except Exception as e:
#         logger.error(f"Download error: {e}")
#         raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")
#
#
# def on_progress(d):
#     if d.get('status') == 'downloading':
#         p = d.get('_percent_str', '').strip()
#         s = d.get('_speed_str', '').strip()
#         eta = d.get('eta')
#         sys.stdout.write(f"\rDownloading: {p} at {s} ETA {eta}s")
#         sys.stdout.flush()
#     elif d.get('status') == 'finished':
#         print("\nDownload finished, merging...")
#
#
# if __name__ == "__main__":
#     uvicorn.run(app, host="0.0.0.0", port=8000)

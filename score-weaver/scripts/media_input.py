"""Prepare a local media file or a web URL for analysis. Python 3.10+."""
import argparse, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit
from runtime_paths import enable_media

enable_media()

def failure(stderr):
    # Never relay tool output. It can contain signed URLs or private file names.
    detail=stderr.lower()
    if any(s in detail for s in (b"sign in",b"login required",b"log in",b"requires authentication",b"private video",b"members-only",b"http error 401")):
        return "站点要求登录或验证。浏览器播放不代表脚本可读取。请提供有权使用的本地文件，无需密码或 Cookie。"
    if b"no module named yt_dlp" in detail:
        return "缺少 yt-dlp。请用 doctor.py --require url 检查当前解释器。"
    if b"unsupported url" in detail:
        return "下载器不支持此链接。请提供单个作品的链接或本地文件。"
    if any(s in detail for s in (b"timed out",b"name resolution",b"network is unreachable",b"http error 429",b"failed to resolve")):
        return "网络连接失败或站点限流。请稍后重试，或改用本地文件。"
    if b"http error 403" in detail or b"geo-restricted" in detail:
        return "站点拒绝读取此内容。请改用有权访问的本地文件。"
    return "媒体读取失败。请核对链接、文件格式或访问权限，也可改用本地原文件。"

def run(args, timeout):
    try:
        proc = subprocess.run(args, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        raise SystemExit("无法运行工具或操作超时，请检查依赖与网络。")
    if proc.returncode:
        raise SystemExit(failure(proc.stderr))
    try:
        result=json.loads(proc.stdout)
    except (ValueError,UnicodeError):
        raise SystemExit("无法解析媒体信息，请检查文件或链接。") from None
    if not isinstance(result,dict):raise SystemExit("无可用的媒体信息。")
    return result

def probe(path):
    if not shutil.which("ffprobe"):
        raise SystemExit("需要 FFmpeg 中的 ffprobe。")
    r = run(["ffprobe","-v","error","-protocol_whitelist","file,pipe","-show_entries",
             "format=duration:stream=index,codec_type,codec_name,width,height,sample_rate,channels",
             "-of","json",str(path.resolve())],90)
    if not any(s.get("codec_type")=="audio" for s in r.get("streams",[])):
        raise SystemExit("没有可用音轨。请提供配套音频并校时。")
    if not shutil.which("ffmpeg"):raise SystemExit("需要 FFmpeg 以验证音轨解码。")
    try:
        test=subprocess.run(["ffmpeg","-v","error","-nostdin","-protocol_whitelist","file,pipe","-i",
                             str(path.resolve()),"-map","0:a:0","-frames:a","1","-ac","1","-ar","8000",
                             "-f","s16le","-"],capture_output=True,timeout=90)
    except (OSError,subprocess.TimeoutExpired):
        raise SystemExit("音轨解码工具不可用或操作超时。") from None
    if test.returncode or not test.stdout:
        raise SystemExit("检测到音轨，但无法解码音频。请检查文件是否完整。")
    dur = r.get("format",{}).get("duration")
    return dict(duration=float(dur) if dur and dur!="N/A" else None,streams=r["streams"],decodedAudioSample=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("manifest",type=Path)
    p.add_argument("--fetch",action="store_true",help="Download one accessible video for analysis")
    a=p.parse_args()
    dest=a.manifest.resolve()
    if dest.exists() or dest.suffix.lower()!=".json":
        p.error("请指定新的 JSON 文件名。")
    dest.parent.mkdir(parents=True,exist_ok=True)
    src=a.input
    u=urlsplit(src)
    if u.scheme.lower() in ("http","https"):
        if not u.hostname or u.username or u.password:p.error("请提供不含登录凭据的网址。")
        import importlib.util
        tool=None if importlib.util.find_spec("yt_dlp") else shutil.which("yt-dlp")
        cmd=([tool] if tool else [sys.executable,"-m","yt_dlp"])
        cmd+=["--ignore-config","--no-playlist","--playlist-end","1","--no-progress",
              "--retries","1","--socket-timeout","15","--no-warnings","--dump-single-json"]
        with tempfile.TemporaryDirectory(dir=dest.parent) as td:
            info=run(cmd+["--skip-download","--",src],120)
            if info.get("_type") in ("playlist","multi_video") or info.get("is_live"):
                p.error("请指定单个已结束的作品、分集或回放。")
            if a.fetch:
                cmd+=["--no-simulate","-f","bv*[height<=1080]+ba/b[height<=1080]/b/ba",
                      "-o",str(Path(td)/"media.%(ext)s")]
                info=run(cmd+["--",src],3600)
            m=dict(kind="web",host=u.hostname,extractor=info.get("extractor_key"),
                   id=info.get("id"),title=info.get("title"),duration=info.get("duration"),
                   status="metadata_only")
            if a.fetch:
                files=[x for x in Path(td).glob("media.*") if x.is_file()]
                if len(files)!=1:p.error("未得到单个媒体文件。")
                data=probe(files[0])
                target=dest.with_suffix(files[0].suffix)
                if target.exists() or target==dest:p.error("媒体目标同名，请换一个清单名。")
                with files[0].open("rb") as reader,target.open("xb") as writer:
                    shutil.copyfileobj(reader,writer)
                m.update(data,file=target.name,status="audio_stream_found")
    else:
        path=Path(src).expanduser()
        if not path.is_file():p.error("请提供可读的本地文件或 HTTP(S) 链接。")
        m=dict(kind="local",file=path.name,status="audio_stream_found",**probe(path))
    with dest.open("x",encoding="utf8") as f:json.dump(m,f,ensure_ascii=False,indent=2)
    print(m["kind"],m["status"],m["duration"])

if __name__=="__main__":main()

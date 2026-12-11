"""Tạo file giọng NamMinh (edge-tts) cho bài trình bày Văn phòng AI Trading.
Đọc mọi file giong/vao/*.json dạng {"khoa": "lời đọc"} -> giong/mp3/<khoa>.mp3 (bỏ qua file đã có).
Chạy tự động bởi .github/workflows/giong.yml mỗi khi có file mới trong giong/vao/."""
import asyncio, glob, json, os, shutil, subprocess
import edge_tts
GOC = os.path.dirname(os.path.abspath(__file__))
RA = os.path.join(GOC, "mp3"); os.makedirs(RA, exist_ok=True)
L = {}
for p in sorted(glob.glob(os.path.join(GOC, "vao", "*.json"))):
    L.update(json.load(open(p, encoding="utf-8")))
async def mot(k, t):
    p = os.path.join(RA, k + ".mp3")
    if os.path.exists(p) and os.path.getsize(p) > 1000: return
    for lan in range(4):
        try:
            await edge_tts.Communicate(t, "vi-VN-NamMinhNeural", rate="+4%").save(p); return
        except Exception as e:
            print("loi", k, e); await asyncio.sleep(3)
async def main():
    ks = list(L)
    for i in range(0, len(ks), 5):
        await asyncio.gather(*(mot(k, L[k]) for k in ks[i:i + 5]))
    # bản .mp4 (AAC) để tải lên văn phòng AI (văn phòng không nhận .mp3)
    if shutil.which("ffmpeg"):
        for k in ks:
            a, b = os.path.join(RA, k + ".mp3"), os.path.join(RA, k + ".mp4")
            if os.path.exists(a) and not os.path.exists(b):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-vn", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", b])
    print("xong", len(ks), "doan")
asyncio.run(main())

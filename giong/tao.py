"""Tạo file giọng NamMinh (edge-tts) cho bài trình bày Văn phòng AI Trading.
Đọc mọi file giong/vao/*.json dạng {"khoa": "lời đọc"} -> giong/mp3/<khoa>.mp3, .mp4 (AAC) và .wb.json
(mốc thời gian từng từ: [[mili giây, "từ"], ...] để trang tô sáng con số đang được đọc).
Lời đọc thay đổi thì tự tạo lại. Chạy tự động bởi .github/workflows/giong.yml."""
import asyncio, glob, json, os, shutil, subprocess
import edge_tts
GOC = os.path.dirname(os.path.abspath(__file__))
RA = os.path.join(GOC, "mp3"); os.makedirs(RA, exist_ok=True)
L = {}
for p in sorted(glob.glob(os.path.join(GOC, "vao", "*.json"))):
    L.update(json.load(open(p, encoding="utf-8")))

async def mot(k, t):
    mp3, txt, wbp = (os.path.join(RA, k + e) for e in (".mp3", ".txt", ".wb.json"))
    if os.path.exists(mp3) and os.path.exists(wbp) and os.path.exists(txt) and open(txt, encoding="utf-8").read() == t:
        return False
    for lan in range(4):
        try:
            try:
                com = edge_tts.Communicate(t, "vi-VN-NamMinhNeural", rate="+4%", boundary="WordBoundary")
            except TypeError:
                com = edge_tts.Communicate(t, "vi-VN-NamMinhNeural", rate="+4%")
            audio, wb = bytearray(), []
            async for ch in com.stream():
                if ch["type"] == "audio": audio += ch["data"]
                elif ch["type"] == "WordBoundary": wb.append([round(ch["offset"] / 10000), ch["text"]])
            open(mp3, "wb").write(audio)
            json.dump(wb, open(wbp, "w", encoding="utf-8"), ensure_ascii=False)
            open(txt, "w", encoding="utf-8").write(t)
            mp4 = os.path.join(RA, k + ".mp4")
            if os.path.exists(mp4): os.remove(mp4)
            return True
        except Exception as e:
            print("loi", k, e); await asyncio.sleep(3)
    return False

async def main():
    ks = list(L)
    for i in range(0, len(ks), 5):
        await asyncio.gather(*(mot(k, L[k]) for k in ks[i:i + 5]))
    if shutil.which("ffmpeg"):
        for k in ks:
            a, b = os.path.join(RA, k + ".mp3"), os.path.join(RA, k + ".mp4")
            if os.path.exists(a) and not os.path.exists(b):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-vn", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", b])
    print("xong", len(ks), "doan")
asyncio.run(main())

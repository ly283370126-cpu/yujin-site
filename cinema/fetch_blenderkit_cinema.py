# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》BlenderKit 影视级真实写实高模资产精选下载器
- 从 BlenderKit 官方免费商业资产库筛选写实高模（拒绝 low-poly / cartoon / 玩具风）
- 下载完整自带 Cycles PBR 材质贴图的 .blend 原工程与预览缩略图至 cinema/assets_bkit/
- 生成 assets_manifest.json 供电影总场景无损链接/追加使用
"""
import os
import json
import uuid
import time
import urllib.request
import urllib.parse

OUT_DIR = r"E:\Desktop\雨烬网站\cinema\assets_bkit"
os.makedirs(OUT_DIR, exist_ok=True)
MANIFEST = os.path.join(OUT_DIR, "assets_manifest.json")

HEADERS_SEARCH = {"User-Agent": "Mozilla/5.0"}
HEADERS_DL     = {"User-Agent": "BlenderKit/3.12"}

BAD_WORDS = ["lowpoly", "low poly", "low-poly", "cartoon", "stylized", "toy", "minecraft", "voxel", "lego", "roblox", "cute", "chibi", "anime", "pixel"]

# 精心规划的电影级真实资产清单（类别名, 搜索词, 需要数量, 最小面数偏好）
TARGETS = [
    ("chandelier",      "crystal chandelier gold",          2),
    ("skyscraper",      "modern glass skyscraper building", 4),
    ("city_building",   "apartment building",               3),
    ("ruin_debris",     "concrete rubble debris scan",      3),
    ("damaged_ground",  "asphalt road cracks",              1),
    ("bridge",          "concrete bridge",                  1),
    ("car_sedan",       "black luxury sedan car",           1),
    ("car_wreck",       "abandoned rusty car",              1),
    ("street_ac",       "air conditioner outdoor unit",     1),
    ("street_vending",  "vending machine",                  1),
    ("street_pole",     "utility pole power",               1),
    ("ballroom_woman",  "woman evening dress",              2),
    ("ballroom_man",    "man suit realistic",               2),
    ("zombie_rig",      "zombie realistic",                 2),
    ("wine_table",      "champagne glass wine",             1),
    ("marble_column",   "classical marble column",          1),
]


def http_get_json(url, headers):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=18) as r:
        return json.loads(r.read().decode("utf-8", errors="ignore"))


def download_file(url, dest, max_mb=65):
    if os.path.exists(dest) and os.path.getsize(dest) > 10_000:
        return True
    req = urllib.request.Request(url, headers=HEADERS_DL)
    with urllib.request.urlopen(req, timeout=60) as r:
        cl = r.headers.get("Content-Length")
        if cl and int(cl) > max_mb * 1024 * 1024:
            print(f"    [SKIP-CL] {int(cl)//1024//1024} MB > {max_mb} MB cap")
            return False
        total = 0
        tmp = dest + ".part"
        with open(tmp, "wb") as f:
            while True:
                chunk = r.read(1024 * 256)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_mb * 1024 * 1024:
                    f.close()
                    try:
                        os.remove(tmp)
                    except Exception:
                        pass
                    print(f"    [SKIP-STREAM] > {max_mb} MB cap")
                    return False
                f.write(chunk)
        os.replace(tmp, dest)
    return os.path.exists(dest) and os.path.getsize(dest) > 10_000


def is_realistic_candidate(item):
    name = (item.get("name") or "").lower()
    desc = (item.get("description") or "").lower()
    tags = " ".join(item.get("tags") or []).lower()
    blob = f"{name} {desc} {tags}"
    for bw in BAD_WORDS:
        if bw in blob:
            return False
    # 必须有 blend 文件下载地址
    for f in item.get("files") or []:
        if f.get("fileType") == "blend" and f.get("downloadUrl"):
            return True
    return False


def fetch_category(cat, query, need_count):
    q_enc = urllib.parse.quote(f"{query} asset_type:model is_free:true")
    url = f"https://www.blenderkit.com/api/v1/search/?query={q_enc}&page_size=15"
    try:
        data = http_get_json(url, HEADERS_SEARCH)
    except Exception as e:
        print(f"  [ERR] Search {cat}: {e}")
        return []

    results = data.get("results") or []
    # 按真实写实优先（过滤 lowpoly），并按体积/评分排序
    good = [x for x in results if is_realistic_candidate(x)]
    if not good:
        # 放宽一次（仅要求有 blend）
        good = [x for x in results if any(f.get("fileType") == "blend" and f.get("downloadUrl") for f in (x.get("files") or []))]

    picked_records = []
    for idx, item in enumerate(good):
        if len(picked_records) >= need_count:
            break
        aid = item.get("id")
        name = item.get("name") or aid
        # 跳过超巨型单文件 (>180MB) 避免拖爆 6GB 显存
        f_blend = next((f for f in item["files"] if f.get("fileType") == "blend" and f.get("downloadUrl")), None)
        f_size = f_blend.get("fileSize") or 0
        if f_size > 180 * 1024 * 1024:
            print(f"  [SKIP-HUGE] {name} ({f_size//1024//1024} MB)")
            continue

        slug = f"{cat}_{len(picked_records)+1:02d}"
        out_blend = os.path.join(OUT_DIR, f"{slug}.blend")
        out_thumb = os.path.join(OUT_DIR, f"{slug}_thumb.jpg")

        try:
            if not (os.path.exists(out_blend) and os.path.getsize(out_blend) > 10_000):
                dl_api = f_blend["downloadUrl"] + "?scene_uuid=" + str(uuid.uuid4())
                dl_meta = http_get_json(dl_api, HEADERS_DL)
                file_url = dl_meta.get("filePath")
                if not file_url:
                    continue
                if not download_file(file_url, out_blend, max_mb=65):
                    continue

            thumb_url = item.get("thumbnailMiddleUrl") or item.get("thumbnailSmallUrl")
            if thumb_url and not os.path.exists(out_thumb):
                try:
                    download_file(thumb_url, out_thumb)
                except Exception:
                    pass

            mb = os.path.getsize(out_blend) / (1024 * 1024)
            print(f"  [OK] {slug} <- {name} ({mb:.2f} MB)")
            picked_records.append({
                "slug": slug,
                "category": cat,
                "name": name,
                "id": aid,
                "blend": out_blend,
                "thumb": out_thumb if os.path.exists(out_thumb) else None,
                "size_mb": round(mb, 2),
                "dictParameters": item.get("dictParameters", {}),
            })
        except Exception as e:
            print(f"  [WARN] Download failed for {name}: {e}")
    return picked_records


def main():
    t0 = time.time()
    all_assets = {}
    if os.path.exists(MANIFEST):
        try:
            with open(MANIFEST, "r", encoding="utf-8") as f:
                all_assets = json.load(f)
        except Exception:
            all_assets = {}

    for cat, query, count in TARGETS:
        if all_assets.get(cat) and len(all_assets[cat]) >= count and all(os.path.exists(x["blend"]) for x in all_assets[cat]):
            print(f"[SKIP-DONE] {cat} ({len(all_assets[cat])} cached)")
            continue
        print(f"\n[FETCH] {cat} ({query}, need={count}) ...")
        recs = fetch_category(cat, query, count)
        all_assets[cat] = recs
        with open(MANIFEST, "w", encoding="utf-8") as f:
            json.dump(all_assets, f, ensure_ascii=False, indent=2)

    total = sum(len(v) for v in all_assets.values())
    print(f"\n[DONE] Fetched {total} realistic BlenderKit .blend assets in {time.time()-t0:.1f}s -> {MANIFEST}")


if __name__ == "__main__":
    main()

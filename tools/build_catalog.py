#!/usr/bin/env python3
"""
Build PodDraw's bundled show catalog (app/src/main/assets/catalog.json)
from the Podcast Index public weekly database dump.

Usage:
    python3 tools/build_catalog.py               # downloads the dump (~GBs) into tools/.cache
    python3 tools/build_catalog.py --db path.db  # use an already-extracted sqlite file

Only feeds that are alive, recently updated and have enough episodes are kept,
in Traditional Chinese, English and Japanese. No Podcast Index API key is used.
"""
import argparse, json, os, re, sqlite3, sys, tarfile, time, urllib.request, datetime

def https_or_empty(url):
    """Android 9+ 預設擋 http 明文連線，所以只留 https 封面；http 的試著改成 https。"""
    u = (url or "").strip()
    if u.startswith("http://"):
        u = "https://" + u[len("http://"):]
    return u if u.startswith("https://") else ""


DUMP_URL = "https://public.podcastindex.org/podcastindex_feeds.db.tgz"
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
OUT = os.path.join(HERE, "..", "app", "src", "main", "assets", "catalog.json")

LIMITS = {"zh": 3000, "en": 3000, "ja": 2000}
MIN_EPISODES = 8
MAX_AGE_DAYS = 180

# Podcast Index splits Apple categories into words ("Society & Culture" -> "Society", "Culture").
CATEGORY_MAP = {
    "arts": "arts", "books": "arts", "design": "arts", "fashion": "arts", "beauty": "arts",
    "food": "arts", "performing": "arts", "visual": "arts",
    "business": "business", "careers": "business", "entrepreneurship": "business",
    "investing": "business", "management": "business", "marketing": "business", "non-profit": "business",
    "comedy": "comedy", "improv": "comedy", "stand-up": "comedy",
    "education": "education", "courses": "education", "how-to": "education",
    "language": "education", "learning": "education", "self-improvement": "education",
    "fiction": "fiction", "drama": "fiction",
    "government": "government",
    "health": "health", "fitness": "health", "alternative": "health", "medicine": "health",
    "mental": "health", "nutrition": "health", "sexuality": "health",
    "history": "history",
    "kids": "kids", "family": "kids", "parenting": "kids", "pets": "kids", "animals": "kids", "stories": "kids",
    "leisure": "leisure", "automotive": "leisure", "aviation": "leisure", "crafts": "leisure",
    "games": "leisure", "hobbies": "leisure", "home": "leisure", "garden": "leisure", "video-games": "leisure",
    "music": "music",
    "news": "news", "daily": "news", "politics": "news",
    "religion": "religion", "spirituality": "religion", "buddhism": "religion", "christianity": "religion",
    "hinduism": "religion", "islam": "religion", "judaism": "religion",
    "science": "science", "astronomy": "science", "chemistry": "science", "earth": "science",
    "life": "science", "mathematics": "science", "natural": "science", "nature": "science", "physics": "science",
    "society": "society", "culture": "society", "documentary": "society", "personal": "society",
    "journals": "society", "philosophy": "society", "places": "society", "travel": "society",
    "relationships": "society",
    "sports": "sports", "football": "sports", "basketball": "sports", "baseball": "sports",
    "soccer": "sports", "running": "sports", "tennis": "sports", "golf": "sports", "hockey": "sports",
    "cricket": "sports", "wrestling": "sports", "swimming": "sports", "volleyball": "sports",
    "rugby": "sports", "wilderness": "sports",
    "technology": "technology",
    "tv": "tvfilm", "film": "tvfilm", "after-shows": "tvfilm",
}

# A few very common characters that differ between Simplified and Traditional.
SIMP = set("这们说时会对发来国过还么开关经现长问门听学点书话让请认间东车见电视网头买卖实觉级应变无应总给边场结论当义处业务员热线乐亲爱历亿与为后从众传优价体儿兴写农冲决况减几划则刚创别动务华单卫厂历压县参双变发叶号叹吗吓听呜咏响员哟啰团园围图圆圣场坏块坚坛坝坟坠垄执报场块尘层岁岛岭币师帐带帮广庄庆库应庙废开异弃张弹强归当录彻径忆态怀忧总恋恳恶惊惩惯戏战户执扩扫扬抢护报拟拥择挂挡挣挤挥损换据掳摄摆摇摊敌数斋断无旧时显晒晓晕暂术机杀杂权条来杨杰极构枪柜标栏树样桥档梦检楼横欢欧歼毁毕毙气汇汉污汤沟没沪泪泽洁浅浆测济浓涛润涨涩渊渐渔湾湿满滚滞潜灭灯灵灾灿炉点炼烂烛烟烦烧热焕爷牍牵状犹狭独狮猎献玛环现玺珐琐琼瑶电画畅疗疮疯痒瘾癫皑盏盐监盖盘眯着矫矿码砖砚础硕确碍礼祸禅离种积称稳穷窃窍窑竖竞笔笋笼筑筛签简箩粮紧纠红纤约级纪纫纬纯纱纲纳纵纷纸纹纺驴织终组绍经结绕绘给络绝绞统绢绣继绩绪续绳维绵绷综绿缀缆缓编缘缚缝缠缩缴罗罚罢羁翘耸职聪肃肠肤肿胀胆胜胶脏脑脱脸腊腻舆舰舱艺节芜苇苍苏苹范茎荆荐荡荣药莱莲获莹萝营萧萨蓝蔷蚀蛮蛰补衬袄袜装裤见规觅览觉触誉计订认讥讨让训议讯记讲许论讽设访证评识诉诊词译试诗诚话诞询该详语误说请诸诺读课谁调谈谊谋谓谢谦谨谱谷贝负贡财责贤败货质贩贪贫购贯贱贴贵贷贸费贺贼资赋赌赏赐赔赖赚赛赞赠赵赶趋跃践踪躯车轨轩转轮软轰轻载轿较辅辆辈辉辑输辞辩边辽达迁过迈运还这进远违连迟迹适选逊递逻遗邓邮邻郑酱酿释针钉钓钟钢钥钦钱钻铁铃铅铜铭铲银铺链销锁锅锈错锡锤键锻镇镜长门闪闭问闯闲间闷闸闹闻阁阅阐队阳阴阵阶际陆陈陕险随隐隶难雾霁静面韦韩页顶项顺须顽顾顿预领颇频颗题颜额风飘飞饥饭饮饰饱饲饼馆首马驭驰驱驳驶驻驾验骂骑骗骚骨鱼鲁鲜鸟鸡鸣鸭鸽鹅鹏鹤麦黄齐齿龙龟")
TRAD = set("這們說時會對發來國過還麼開關經現長問門聽學點書話讓請認間東車見電視網頭買賣實覺級應變無總給邊場結論當義處業務員熱線樂親愛歷億與為後從眾傳優價體兒興寫農衝決況減幾劃則剛創別動華單衛廠壓縣參雙葉號嘆嗎嚇嗚詠響喲囉團園圍圖圓聖壞塊堅壇壩墳墜壟執報塵層歲島嶺幣師帳帶幫廣莊慶庫廟廢異棄張彈強歸錄徹徑憶態懷憂戀懇惡驚懲慣戲戰戶擴掃揚搶護擬擁擇掛擋掙擠揮損換據擄攝擺搖攤敵數齋斷舊顯曬曉暈暫術機殺雜權條楊傑極構槍櫃標欄樹樣橋檔夢檢樓橫歡歐殲毀畢斃氣匯漢污湯溝沒滬淚澤潔淺漿測濟濃濤潤漲澀淵漸漁灣濕滿滾滯潛滅燈靈災燦爐點煉爛燭煙煩燒熱煥爺牘牽狀猶狹獨獅獵獻瑪環現璽琺瑣瓊瑤電畫暢療瘡瘋癢癮癲皚盞鹽監蓋盤瞇著矯礦碼磚硯礎碩確礙禮禍禪離種積稱穩窮竊竅窯豎競筆筍籠築篩簽簡籮糧緊糾紅纖約級紀紉緯純紗綱納縱紛紙紋紡驢織終組紹經結繞繪給絡絕絞統絹繡繼績緒續繩維綿繃綜綠綴纜緩編緣縛縫纏縮繳羅罰罷羈翹聳職聰肅腸膚腫脹膽勝膠髒腦脫臉臘膩輿艦艙藝節蕪葦蒼蘇蘋範莖荊薦蕩榮藥萊蓮獲瑩蘿營蕭薩藍薔蝕蠻蟄補襯襖襪裝褲見規覓覽覺觸譽計訂認譏討讓訓議訊記講許論諷設訪證評識訴診詞譯試詩誠話誕詢該詳語誤說請諸諾讀課誰調談誼謀謂謝謙謹譜穀貝負貢財責賢敗貨質販貪貧購貫賤貼貴貸貿費賀賊資賦賭賞賜賠賴賺賽贊贈趙趕趨躍踐蹤軀車軌軒轉輪軟轟輕載轎較輔輛輩輝輯輸辭辯邊遼達遷過邁運還這進遠違連遲跡適選遜遞邏遺鄧郵鄰鄭醬釀釋針釘釣鐘鋼鑰欽錢鑽鐵鈴鉛銅銘鏟銀鋪鏈銷鎖鍋鏽錯錫錘鍵鍛鎮鏡長門閃閉問闖閒間悶閘鬧聞閣閱闡隊陽陰陣階際陸陳陝險隨隱隸難霧霽靜麵韋韓頁頂項順須頑顧頓預領頗頻顆題顏額風飄飛饑飯飲飾飽飼餅館馬馭馳驅駁駛駐駕驗罵騎騙騷魚魯鮮鳥雞鳴鴨鴿鵝鵬鶴麥黃齊齒龍龜")


def is_traditional(text):
    s = sum(1 for ch in text if ch in SIMP)
    t = sum(1 for ch in text if ch in TRAD)
    return t > s and t >= 2


def norm_lang(lang, title, desc):
    l = (lang or "").strip().lower().replace("_", "-")
    if l.startswith("en"):
        return "en"
    if l.startswith("ja") or l == "jp":
        return "ja"
    if l.startswith("zh") or l in ("cmn", "yue", "chinese"):
        sample = (title or "") + " " + (desc or "")[:600]
        if is_traditional(sample):
            return "zh"
        return None
    return None


def download(dest):
    os.makedirs(CACHE, exist_ok=True)
    tgz = os.path.join(CACHE, "podcastindex_feeds.db.tgz")
    if not os.path.exists(tgz):
        print("downloading", DUMP_URL, file=sys.stderr)
        req = urllib.request.Request(DUMP_URL, headers={"User-Agent": "PodDraw-catalog-builder/1.0"})
        with urllib.request.urlopen(req) as r, open(tgz + ".part", "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        os.rename(tgz + ".part", tgz)
    print("extracting", file=sys.stderr)
    with tarfile.open(tgz) as t:
        member = next(m for m in t.getmembers() if m.name.endswith(".db"))
        member.name = os.path.basename(member.name)
        t.extract(member, CACHE, filter="data") if sys.version_info >= (3, 12) else t.extract(member, CACHE)
    os.replace(os.path.join(CACHE, member.name), dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", help="path to extracted podcastindex_feeds.db")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    db = args.db or os.path.join(CACHE, "podcastindex_feeds.db")
    if not os.path.exists(db):
        download(db)

    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    cols = {r[1] for r in con.execute("PRAGMA table_info(podcasts)")}
    cat_cols = [f"category{i}" for i in range(1, 11) if f"category{i}" in cols]
    since = int(time.time()) - MAX_AGE_DAYS * 86400
    q = f"""
        SELECT id, url, title, itunesAuthor, itunesOwnerName, imageUrl, language, explicit,
               episodeCount, popularityScore, newestItemPubdate, description, {", ".join(cat_cols)}
        FROM podcasts
        WHERE dead = 0 AND lastHttpStatus = 200 AND episodeCount >= ?
          AND newestItemPubdate >= ? AND url LIKE 'https://%'
          AND (lower(language) LIKE 'zh%' OR lower(language) LIKE 'en%' OR lower(language) LIKE 'ja%'
               OR lower(language) IN ('jp','cmn','yue'))
    """
    buckets = {"zh": [], "en": [], "ja": []}
    for r in con.execute(q, (MIN_EPISODES, since)):
        lang = norm_lang(r["language"], r["title"], r["description"])
        if not lang:
            continue
        words = []
        for c in cat_cols:
            v = (r[c] or "").strip().lower()
            if v:
                words.append(v)
        cats = []
        for w in words:
            k = CATEGORY_MAP.get(w)
            if k and k not in cats:
                cats.append(k)
        if "true" in words and "crime" in words and "truecrime" not in cats:
            cats.insert(0, "truecrime")
        if not cats:
            continue
        pop = (r["popularityScore"] or 0)
        score = pop * 10 + min(r["episodeCount"] or 0, 500) / 50.0
        title = (r["title"] or "").strip()
        if not title:
            continue
        buckets[lang].append({
            "i": r["id"],
            "t": title[:120],
            "a": ((r["itunesAuthor"] or r["itunesOwnerName"] or "").strip())[:80],
            "f": r["url"].strip(),
            "img": https_or_empty(r["imageUrl"]),
            "l": lang,
            "c": cats[:3],
            "e": 1 if r["explicit"] else 0,
            "_s": score,
        })

    shows = []
    stats = {}
    for lang, items in buckets.items():
        # de-duplicate by title (many shows are mirrored on several hosts)
        seen, uniq = set(), []
        for it in sorted(items, key=lambda x: -x["_s"]):
            key = re.sub(r"\W+", "", it["t"].lower())
            if key in seen:
                continue
            seen.add(key)
            uniq.append(it)
        top = uniq[: LIMITS[lang]]
        n = len(top)
        for rank, it in enumerate(top):
            it["p"] = round(1 - rank / max(n, 1), 3)
            del it["_s"]
        stats[lang] = {"eligible": len(uniq), "kept": n}
        shows.extend(top)

    out = {
        "version": 1,
        "generated": datetime.date.today().isoformat(),
        "source": "Podcast Index public database",
        "shows": shows,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(stats, ensure_ascii=False))
    print("wrote", args.out, os.path.getsize(args.out), "bytes", file=sys.stderr)


if __name__ == "__main__":
    main()

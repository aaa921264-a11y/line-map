#!/usr/bin/env python3
"""v10.78 去 AI 味(unslop 輕度修整)。只改樣式、圖示、標點,不動功能與資料。

可套在 v10.73 或 v10.77(已套 v10.74-v10.77 程式修改)的 index.html 上。
用法:python3 tools/apply_unslop_patch.py index.html
方法參考 unslop(Damir Sokolovsky,@heydamir,CC BY 4.0):https://github.com/heydamir/unslop
"""
import re, sys

path = sys.argv[1] if len(sys.argv) > 1 else 'index.html'
s = open(path, encoding='utf-8').read()
done, skipped = [], []


def rep(old, new, need=True, count=1):
    global s
    n = s.count(old)
    if n == 0:
        if need:
            sys.exit('找不到要改的地方,沒有寫入:' + old[:80])
        skipped.append(old[:50]); return
    if count and n != count:
        sys.exit(f'預期 {count} 處但找到 {n} 處,沒有寫入:' + old[:80])
    s = s.replace(old, new); done.append(old[:50])


def svg(body):
    return ('<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + body + '</svg>')


IC = {
    'ruler': '<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.4 2.4 0 0 1 0-3.4l2.6-2.6a2.4 2.4 0 0 1 3.4 0Z"/><path d="m14.5 12.5 2-2M11.5 9.5l2-2M8.5 6.5l2-2M17.5 15.5l2-2"/>',
    'flag': '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><path d="M4 22v-7"/>',
    'list': '<rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4M12 16h4M8 11h.01M8 16h.01"/>',
    'route': '<circle cx="6" cy="19" r="3"/><path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/><circle cx="18" cy="5" r="3"/>',
    'zap': '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    'bulb': '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6M10 22h4"/>',
    'chart': '<path d="M3 3v18h18"/><path d="M18 17V9M13 17V5M8 17v-3"/>',
    'pin': '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    'lock': '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    'down': '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5M12 15V3"/>',
}
I = {k: svg(v) for k, v in IC.items()}
J = {k: v.replace("'", "\\'") for k, v in I.items()}   # 放進 JS 單引號字串用

# ---------- 1. 主色統一:藍色只留給「我的位置」;按鈕、選取狀態改用琥珀主色 ----------
rep('<meta name="theme-color" content="#1a73e8">',
    '<meta name="theme-color" content="#eceff2" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#0f1418" media="(prefers-color-scheme: dark)">')
rep('html.fm .searchbar .sb-row .btn{min-width:48px; min-height:44px; padding:0; border-radius:22px; background:#1664c0; border-color:#1664c0; color:#fff;}',
    'html.fm .searchbar .sb-row .btn{min-width:48px; min-height:44px; padding:0; border-radius:22px; background:var(--accent); border-color:var(--accent); color:var(--accent-ink);}')
rep('html.fm #placePanel .navgrp .btn{background:#1664c0; border-color:#1664c0; color:#fff;}',
    'html.fm #placePanel .navgrp .btn{background:var(--accent); border-color:var(--accent); color:var(--accent-ink);}')
rep('.bk-act .bk-go{flex:1.6; background:#1664c0; color:#fff;}', '.bk-act .bk-go{flex:1.6; background:var(--accent); color:var(--accent-ink);}')
rep('color:#1a6ad6; border:2px solid #1a6ad6;', 'color:var(--accent-text); border:2px solid var(--accent);')
rep('.bk-box{background:var(--surface); border:2px solid #1a6ad6;', '.bk-box{background:var(--surface); border:2px solid var(--accent);')
rep('background:none; color:#1664c0; font-size:14px; font-weight:600; text-decoration:underline;', 'background:none; color:var(--accent-text); font-size:14px; font-weight:600; text-decoration:underline;')
rep('border:1px solid #1664c0; background:#fff; color:#1664c0; font-size:14px; font-weight:700; box-shadow:0 2px 10px rgba(0,0,0,.25);',
    'border:1px solid var(--line); background:var(--surface); color:var(--fg); font-size:14px; font-weight:700; box-shadow:0 2px 10px rgba(0,0,0,.25);')
rep("#qHist .qh-go::after{content:'›'; font-size:24px; line-height:1; color:#1664c0;", "#qHist .qh-go::after{content:'›'; font-size:24px; line-height:1; color:var(--accent-text);")
rep('#qHist .qh-sec{color:#1664c0;', '#qHist .qh-sec{color:var(--accent-text);')
rep('border-radius:20px; border:1.5px solid #1664c0; background:var(--surface); color:#1664c0;', 'border-radius:20px; border:1.5px solid var(--accent); background:var(--surface); color:var(--accent-text);')
s, n = re.subn(r'(html\.mfs \.fs-exit\{[^}]*?)border:1px solid #1664c0; background:#fff; color:#1664c0;', r'\1border:1px solid var(--line); background:var(--surface); color:var(--fg);', s)
if n != 1: sys.exit('全螢幕離開鈕樣式找不到')
rep('.meas-btn[aria-pressed="true"]{background:#1c7ed6; color:#fff; border-color:#1c7ed6;}', '.meas-btn[aria-pressed="true"]{background:var(--accent); color:var(--accent-ink); border-color:var(--accent);}')
rep('.tabbar button[aria-selected="true"]{color:#1c7ed6; background:rgba(28,126,214,.16);}', '.tabbar button[aria-selected="true"]{color:var(--accent-text); background:var(--accent-wash);}')
rep('.more-tools .btn[aria-pressed="true"]{background:rgba(28,126,214,.16); border-color:#1c7ed6; color:#1c7ed6;}', '.more-tools .btn[aria-pressed="true"]{background:var(--accent-wash); border-color:var(--accent); color:var(--accent-text);}')

# ---------- 2. 不要每個東西都亮:「最近」開著時改成淺色底,縣市標籤框線變細 ----------
rep('#recentBtn[aria-pressed=false]{opacity:.45;}',
    '#recentBtn[aria-pressed=false]{opacity:.45;}\n.map-ctl #recentBtn[aria-pressed="true"]{background:var(--accent-wash); color:var(--accent-text); border-color:var(--accent);}')
rep('#scopeBtn.on{border:2px solid var(--accent); background:var(--accent-wash);}', '#scopeBtn.on{border:1px solid var(--accent); background:var(--accent-wash);}')

# ---------- 3. 開啟定位只留跳出視窗:關掉後不再出現下方卡片與小提示列,按「未定位」再問一次 ----------
rep("$('gpsGateX').addEventListener('click', () => { el.remove(); if(watchId == null) $('gpsStart').hidden = false; });",
    "$('gpsGateX').addEventListener('click', () => { el.remove(); });   // v10.78:關掉就好,要定位時按地圖右邊「未定位」")
rep("$('followBtn').addEventListener('click', () => setFollow(true));",
    "$('followBtn').addEventListener('click', () => { if(watchId == null) gpsAsk(); else setFollow(true); });   // v10.78:還沒定位就跳出開啟定位")
rep('html.has-place #gpsStart{display:none!important;}', 'html.has-place #gpsStart{display:none!important;}\n#gpsMini{display:none!important;}')

# ---------- 4. 表情符號改成同一套線條圖示 ----------
rep('.gps-gate .gg-ic{font-size:40px; line-height:1; margin-bottom:8px;}',
    '.gps-gate .gg-ic{font-size:40px; line-height:1; margin-bottom:8px; color:var(--accent-text);}\n.gps-gate .gg-ic .ic{width:40px; height:40px; margin:0;}\n'
    '.ic{display:inline-block; width:1.15em; height:1.15em; vertical-align:-.2em; margin-right:6px; flex:none;}\n'
    '.btn .ic,.more-tools .ic{color:var(--muted);}\n.meas-btn .ic{width:22px; height:22px; margin:0;}\nhtml.fm:not(.mfs) .meas-btn .ic{width:20px; height:20px;}')
rep('aria-pressed="false" aria-label="量距離(點 2~3 支電桿)" title="量距離(點 2~3 支電桿)">📏</button>',
    'aria-pressed="false" aria-label="量距離(點 2~3 支電桿)" title="量距離(點 2~3 支電桿)">' + I['ruler'] + '</button>')
rep('>更新紀錄 🔒</button>', '>' + I['lock'] + '更新紀錄</button>')
rep('>📋 巡視紀錄(事故、巡修、工作日誌、統計)</button>', '>' + I['list'] + '巡視紀錄(事故、巡修、工作日誌、統計)</button>')
rep('>⚡ 台電停復電查詢(天然災害)</a>', '>' + I['zap'] + '台電停復電查詢(天然災害)</a>')
rep('>💡 路燈查詢</a>', '>' + I['bulb'] + '路燈查詢</a>')
rep('>🔎 搜尋統計(全員與我個人)</button>', '>' + I['chart'] + '搜尋統計(全員與我個人)</button>')
rep('>📥 離線資料(進山區前先下載)</button>', '>' + I['down'] + '離線資料(進山區前先下載)</button>', need=False)   # v10.77 才有
rep('<div class="gg-ic">📍</div>', '<div class="gg-ic">' + J['pin'] + '</div>')
rep('''data-go="todo">🚩 待處理<span id="todoN"></span></button><button type="button" class="btn ghost" data-go="rec">📋 巡視紀錄</button><button type="button" class="btn ghost" data-go="trk">🚗 軌跡</button>''',
    'data-go="todo">' + J['flag'] + '待處理<span id="todoN"></span></button><button type="button" class="btn ghost" data-go="rec">' + J['list'] + '巡視紀錄</button><button type="button" class="btn ghost" data-go="trk">' + J['route'] + '軌跡</button>')
rep("(on ? '🚩 已標記' : '🚩 待處理')", "(on ? '" + J['flag'] + "已標記' : '" + J['flag'] + "待處理')")
rep("el.innerHTML = '<h2>🚩 今日待處理桿", "el.innerHTML = '<h2>" + J['flag'] + "今日待處理桿")
rep("在電桿卡片按「🚩」就會列在這裡", "在電桿卡片按「待處理」就會列在這裡")
rep("<b>📏 ' + (pole ?", "<b>" + J['ruler'] + "' + (pole ?")
rep("<b>🔎 搜尋統計</b>", "<b>" + J['chart'] + "搜尋統計</b>")
rep("// 開關是地圖左下角的 📏 鈕。", "// 開關是地圖上的「量距」鈕。")

# ---------- 5. 字:內文 16px、不用 800 特粗、中文不加字距 ----------
rep('font-family:var(--font-body); font-size:15px; line-height:1.5;', 'font-family:var(--font-body); font-size:16px; line-height:1.6;')
rep('.top h1{font-size:18px; font-weight:700; letter-spacing:.02em;}', '.top h1{font-size:18px; font-weight:700; letter-spacing:0;}')
rep('.qh-sec{padding:8px 12px 2px; font-size:12px; color:var(--muted); letter-spacing:.04em;}', '.qh-sec{padding:8px 12px 2px; font-size:12px; color:var(--muted); letter-spacing:0;}')
rep('.plate small{font-size:10px; letter-spacing:.04em;}', '.plate small{font-size:10px; letter-spacing:0;}')
rep('stroke-width:3px; letter-spacing:.04em;}', 'stroke-width:3px; letter-spacing:0;}')
for a in ('.bk-t{font-size:16.5px; font-weight:800;}', '.bk-sum b{font-size:26px; font-weight:800;', '.bk-ban .d{font-size:21px; font-weight:800;}'):
    rep(a, a.replace('800', '700'))

# ---------- 6. 中文標點改全形(只改兩邊都是中文字的地方,不動資料行與程式) ----------
C = '一-鿿'
lines = s.split('\n'); fixed = 0
for i, l in enumerate(lines):
    if len(l) > 3000 or 'LINE_INDEX_DATA' in l:
        continue
    o = l
    l = re.sub(f'(?<=[{C}]),(?=[{C}「（])', '，', l)
    l = re.sub(f'(?<=[{C}]);(?=[{C}])', '；', l)
    l = re.sub(f'(?<=[{C}]):(?=[{C}])', '：', l)
    l = re.sub(f'([{C}])\\(([{C}][^()\'"`<>\\n]{{0,40}}?)\\)', '\\1（\\2）', l)
    l = re.sub(f'(?<=[{C}])\\?(?=[\'"`<])', '？', l)
    if l != o:
        fixed += 1; lines[i] = l
s = '\n'.join(lines)

open(path, 'w', encoding='utf-8').write(s)
print(f'完成:{len(done)} 處樣式/圖示修改,{fixed} 行標點改全形' + (f';略過(這版沒有):{len(skipped)} 處' if skipped else ''))

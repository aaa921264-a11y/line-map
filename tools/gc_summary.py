#!/usr/bin/env python3
"""把 GoatCounter 近 30 天的數字整理成 stats/summary.json(定位地圖統計畫面「使用情形」「待改善」讀這個檔)。

需要環境變數 GOATCOUNTER_KEY(GoatCounter 的 API 金鑰，只要「讀取統計」權限)。
GoatCounter 的數字是「人次」:同一支手機在同一段使用時間內重複同一個動作只算 1 次。
只存整理後的總數，不存任何一筆原始紀錄。
"""
import datetime, json, os, sys, time, urllib.parse, urllib.request

API = 'https://line-map.goatcounter.com/api/v0'
DAYS = 30
TZ = datetime.timezone(datetime.timedelta(hours=8))   # 只用在 updated 時間；API 回傳的每小時數字已依帳號時區（Asia/Taipei）排好
# 查詢的 start/end 要用 UTC(結尾 Z),帶 +08:00 的寫法 API 會回 404


class TempError(Exception):
    """連線逾時、斷線、GoatCounter 偶發的 404／5xx 或一直太忙：下次排程再試就好。"""


def get(path, params):
    key = os.environ.get('GOATCOUNTER_KEY', '').strip()
    url = API + path + '?' + urllib.parse.urlencode(params, doseq=True)
    last = ''
    for i in range(5):
        req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                time.sleep(0.3)   # API 每秒最多 4 次
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read()[:300]
            if e.code in (401, 403):   # 金鑰錯了或權限不夠：要人處理，照樣讓這次失敗
                raise RuntimeError(f'GoatCounter API 錯誤 {e.code}:{body!r}(網址 {url})')
            # 404:同一個網址別的時候查得到，GoatCounter 偶爾會回 404,當成暫時錯誤重試
            if e.code not in (404, 429) and e.code < 500:
                raise RuntimeError(f'GoatCounter API 錯誤 {e.code}:{body!r}(網址 {url})')
            last = f'HTTP {e.code}:{body!r}'
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, ValueError) as e:
            last = f'{type(e).__name__}: {e}'
        time.sleep(3 + i * 4)
    raise TempError(f'GoatCounter API 連試 5 次都沒成功（{last}，網址 {url}）')


def collect(base):
    # 分頁：把已拿到的 path_id 用逗號串成一個 exclude_paths。
    # (以前用重複的 exclude_paths=…&exclude_paths=…,GoatCounter 只認第一個，
    #  事件超過 100 個後每頁都拿回同一批，網址越滾越長，最後被斷線或回 404。)
    paths, hours, visits, seen = [], [0] * 24, 0, set()
    for page in range(1, 51):
        prm = dict(base, exclude_paths=','.join(sorted(seen))) if seen else base
        j = get('/stats/hits', prm)
        new = 0
        for h in j.get('hits', []):
            pid = str(h['path_id'])
            if pid in seen:
                continue
            seen.add(pid)
            new += 1
            n = int(h.get('count') or 0)
            if h.get('event'):
                paths.append([h['path'], h.get('title') or '', n])
            else:
                visits += n
                for st in h.get('stats') or []:
                    for i, v in enumerate((st.get('hourly') or [])[:24]):
                        hours[i] += int(v or 0)
        if not j.get('more') or not new:
            if j.get('more') and not new:
                print('::warning::GoatCounter 分頁沒有新資料，先用已拿到的部分')
            break
    print(f'查了 {page} 頁，共 {len(seen)} 個路徑')
    return visits, hours, paths


def main(out):
    if not os.environ.get('GOATCOUNTER_KEY', '').strip():
        print('還沒設定 GOATCOUNTER_KEY(repo 的 Settings → Secrets and variables → Actions),這次先跳過')
        return
    utc = datetime.timezone.utc
    now = datetime.datetime.now(utc).replace(minute=0, second=0, microsecond=0)
    start = now - datetime.timedelta(days=DAYS)
    fmt = lambda d: d.strftime('%Y-%m-%dT%H:%M:%SZ')
    base = {'start': fmt(start), 'end': fmt(now), 'limit': 100}
    if os.environ.get('GC_DEBUG'):
        for name, path, prm in [('預設', '/stats/hits', {}), ('UTC', '/stats/hits', base), ('total', '/stats/total', {'start': fmt(start), 'end': fmt(now)})]:
            try:
                j = get(path, prm); print(name, '成功', json.dumps(j, ensure_ascii=False)[:300])
            except Exception as e:
                print(name, '失敗', e)
    try:
        visits, hours, paths = collect(base)
    except TempError as e:
        print(f'::warning::{e}。這次先保留舊的統計數字，下次排程再試。')
        return
    paths.sort(key=lambda x: (-x[2], x[0]))
    data = {'v': 1, 'updated': datetime.datetime.now(TZ).isoformat(timespec='seconds'), 'days': DAYS,
            'visits': visits, 'hours': hours, 'paths': paths}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    old = None
    try:
        old = json.load(open(out, encoding='utf-8'))
    except Exception:
        pass
    if old and {k: v for k, v in old.items() if k != 'updated'} == {k: v for k, v in data.items() if k != 'updated'}:
        print('數字沒有變，不更新')
        return
    json.dump(data, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(paths)} 個事件名稱，打開網站 {visits} 人次')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'stats/summary.json')

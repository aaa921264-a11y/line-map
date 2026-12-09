#!/usr/bin/env python3
"""v10.76:在索引檔加上每個資料檔的指紋(git blob 雜湊前 10 碼)和大小。

網頁下載資料檔時會在網址後面加 ?h=指紋;指紋變了才重新下載,沒變就用手機裡存的(離線也能用)。
這個欄位是額外加的,舊版網頁會忽略它。

用法:
  python3 tools/add_file_hashes.py poles d/index.json      # 每月更新電桿時,放進網站前執行
  python3 tools/add_file_hashes.py roads roads/index.json  # 每月更新街道時,切完區塊後執行

寫進索引的欄位 "fh":{ "檔案路徑或名稱": ["指紋", 位元組數], ... }
  poles:key 是 index 裡 files 的路徑,例如 "d/p001.json"
  roads:key 是 roads/ 底下的檔名(不含 .json),例如 "t_12_34"、"m_3_8"、"s_12_34"、"limits"
"""
import hashlib, json, os, sys


def blob_hash(path):
    data = open(path, 'rb').read()
    h = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()   # 和 git hash-object 相同
    return h[:10], len(data)


def main():
    kind, index_path = sys.argv[1], sys.argv[2]
    base = os.path.dirname(os.path.dirname(os.path.abspath(index_path))) if kind == 'poles' else os.path.dirname(os.path.abspath(index_path))
    idx = json.load(open(index_path, encoding='utf-8'))
    fh = {}
    if kind == 'poles':
        for rel in idx.get('files', []):
            p = os.path.join(base, rel)
            if not os.path.exists(p):
                sys.exit(f'找不到 {rel},不寫指紋')
            fh[rel] = list(blob_hash(p))
    elif kind == 'roads':
        for name in sorted(os.listdir(base)):
            if not name.endswith('.json') or name == 'index.json':
                continue
            fh[name[:-5]] = list(blob_hash(os.path.join(base, name)))
    else:
        sys.exit('第一個參數要是 poles 或 roads')
    idx['fh'] = fh
    sep = (',', ':')
    open(index_path, 'w', encoding='utf-8').write(json.dumps(idx, ensure_ascii=False, separators=sep))
    print(f'{index_path}:寫入 {len(fh)} 個檔案指紋,合計 {sum(v[1] for v in fh.values()) / 1048576:.1f} MB')


if __name__ == '__main__':
    main()

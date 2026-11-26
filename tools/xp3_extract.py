#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xp3_extract.py - 通用 KiriKiri XP3 归档读取/解包工具

支持两类索引：
  1) 标准索引：偏移处是 "File" 块，内部为 info / segm / adlr 块
  2) 压缩索引：偏移处是 zlib 流，解压后是 "File" 块（部分汉化/重打包工具会这样写）

用法：
  python3 xp3_extract.py list    game.xp3
  python3 xp3_extract.py info    game.xp3
  python3 xp3_extract.py cat     game.xp3 startup.tjs
  python3 xp3_extract.py extract game.xp3 out_dir [--filter substr]
  python3 xp3_extract.py grep    game.xp3 关键词 [--ext tjs,ks,txt]

说明：
  * 只做读取，不修改归档；
  * 解包出的文件请自行确认版权与使用范围。
"""
import argparse
import os
import struct
import sys
import zlib

SIG = b"XP3\r\n \n\x1a\x8b\x67"


def u16(b, p):
    return struct.unpack_from("<H", b, p)[0]


def u32(b, p):
    return struct.unpack_from("<I", b, p)[0]


def u64(b, p):
    return struct.unpack_from("<Q", b, p)[0]


class Entry:
    __slots__ = ("name", "size", "packed", "segs", "index_pos")

    def __init__(self, name, size=None, packed=None, index_pos=0):
        self.name = name
        self.size = size
        self.packed = packed
        self.segs = []          # (offset, original_size, packed_size)
        self.index_pos = index_pos

    @property
    def total_size(self):
        if self.size is not None:
            return self.size
        return sum(s[1] for s in self.segs)

    def __repr__(self):
        return "<Entry %s %d bytes, %d segs>" % (self.name, self.total_size, len(self.segs))


class Xp3Archive:
    def __init__(self, path):
        self.path = path
        self.entries = []
        self.index_kind = None
        self._load_index()

    # ---------- 索引 ----------
    def _read_index(self):
        with open(self.path, "rb") as f:
            head = f.read(11)
            if head != SIG:
                # 少数打包器把签名写成前 3 字节 XP3，这里放宽
                if head[:3] != b"XP3":
                    raise ValueError("不是 XP3 文件（签名不匹配）")
            idx_off = u64(f.read(8), 0)

            # 情况 A：索引未压缩，直接是 File 块
            f.seek(0, 2)
            file_size = f.tell()
            if 0 <= idx_off < file_size:
                f.seek(idx_off)
                if f.read(4) == b"File":
                    f.seek(idx_off)
                    return f.read(), "plain"

            # 情况 B：索引为 zlib 流。不同工具写入位置略有差异，逐个尝试。
            for cand in (idx_off, idx_off + 17, idx_off + 16, idx_off + 18, 11, 19):
                if not (0 <= cand < file_size):
                    continue
                f.seek(cand)
                if f.read(1) != b"\x78":
                    continue
                f.seek(cand)
                try:
                    d = zlib.decompressobj(15)
                    buf = d.decompress(f.read()) + d.flush()
                except Exception:
                    continue
                if buf[:4] == b"File":
                    return buf, "zlib"
        raise ValueError("找不到 XP3 索引（既不是 File 块，也不是可解压的 zlib 流）")

    def _load_index(self):
        buf, kind = self._read_index()
        self.index_kind = kind
        if buf[:4] != b"File":
            raise ValueError("索引数据不以 File 块开头")
        p = 12  # 跳过最外层 "File" + uint64 size
        last = None
        n = len(buf)
        while p + 12 <= n:
            tag = buf[p:p + 4]
            csize = u64(buf, p + 4)
            payload = buf[p + 12:p + 12 + csize]
            if tag == b"File":
                # 部分重打包工具会把每个文件记录写成独立的 File 块，
                # 此时不能按 csize 跳过，否则会漏掉后面的条目。
                p += 12
                continue
            if tag == b"info":
                e = self._parse_info(payload, p)
                if e is not None:
                    # 同一文件可能被拆分到多个 info 块（极少见），按名字合并
                    old = None
                    for x in self.entries:
                        if x.name == e.name:
                            old = x
                            break
                    if old is None:
                        self.entries.append(e)
                        last = e
                    else:
                        last = old
            elif tag == b"segm":
                if last is not None:
                    last.segs.extend(self._parse_segm(payload))
            elif tag == b"adlr":
                pass
            else:
                # 未知块：能跳过就跳过，避免整份索引解析失败
                pass
            p += 12 + csize
        # 有些文件只在 segm 前出现一次 info，这里保证 segs 有序
        for e in self.entries:
            e.segs.sort(key=lambda s: s[0])

    def _parse_info(self, payload, pos):
        """
        info 块有三种常见写法：
          A 标准：flags(4) [size(8)] [timestamp(16)] [adler(4)] name_len(2) name
          B flags 全 0 的标准变体：flags(4) size(8) name_len(2) name
          C 重打包精简：flags(4) size(8) packed(8) name_len(2) name
        这里枚举候选偏移，用“名字长度刚好填满 payload”来判定。
        """
        n = len(payload)
        if n < 6:
            return None
        flags = u32(payload, 0)
        cands = []  # (nlen_offset, size, packed)

        if flags & 0xF0000000:
            p = 4
            size = None
            if flags & 0x80000000:
                if p + 8 > n:
                    return None
                size = u64(payload, p); p += 8
            if flags & 0x40000000:
                p += 16
            if flags & 0x20000000:
                p += 4
            if flags & 0x10000000:
                p += 4
            cands.append((p, size, None))
        else:
            # C：带 8 字节 packed 的紧凑格式
            if n >= 22:
                cands.append((20, u64(payload, 4), u64(payload, 12)))
            # B：flags 全 0，但没有 packed
            cands.append((12, u64(payload, 4), None))

        best = None
        best_score = -1
        for noff, size, packed in cands:
            if noff + 2 > n:
                continue
            nlen = u16(payload, noff)
            end = noff + 2 + nlen * 2
            if nlen == 0 or end > n:
                continue
            try:
                name = payload[noff + 2:end].decode("utf-16-le")
            except UnicodeDecodeError:
                continue
            if not name or any(ord(ch) < 32 and ch not in "\t\r\n" for ch in name):
                continue
            score = 2 if end == n else 1
            if score > best_score:
                best_score = score
                best = Entry(name, size=size, packed=packed, index_pos=pos)
                if score == 2:
                    break
        return best

    @staticmethod
    def _parse_segm(payload):
        if len(payload) < 4:
            return []
        cnt = u32(payload, 0)
        body = len(payload) - 4
        # 标准：comp(4) off(8) osz(8) psz(8) -> 28 字节/段
        if cnt and body == cnt * 28:
            out = []
            p = 4
            for _ in range(cnt):
                comp = u32(payload, p)
                off = u64(payload, p + 4)
                osz = u64(payload, p + 12)
                psz = u64(payload, p + 20)
                out.append((off, osz, psz))
                p += 28
            return out
        # 精简：off(8) osz(8) psz(8) -> 24 字节/段
        if cnt and body == cnt * 24:
            out = []
            p = 4
            for _ in range(cnt):
                off = u64(payload, p)
                osz = u64(payload, p + 8)
                psz = u64(payload, p + 16)
                out.append((off, osz, psz))
                p += 24
            return out
        # 兜底：按 24/28 尽可能多读
        step = 28 if cnt and body // cnt >= 28 else 24
        out = []
        p = 4
        for _ in range(cnt):
            if p + step > len(payload):
                break
            if step == 28:
                off = u64(payload, p + 4)
                osz = u64(payload, p + 12)
                psz = u64(payload, p + 20)
            else:
                off = u64(payload, p)
                osz = u64(payload, p + 8)
                psz = u64(payload, p + 16)
            out.append((off, osz, psz))
            p += step
        return out

    # ---------- 读取 ----------
    def read(self, entry):
        out = bytearray()
        with open(self.path, "rb") as f:
            for off, osz, psz in entry.segs:
                f.seek(off)
                data = f.read(psz)
                if len(data) != psz:
                    raise IOError("段数据被截断：期望 %d，实际 %d" % (psz, len(data)))
                if psz == osz:
                    out += data
                    continue
                for wbits in (15, -15):
                    try:
                        out += zlib.decompress(data, wbits)
                        break
                    except Exception:
                        continue
                else:
                    # 解压失败则原样拼接，至少能取出内容
                    out += data
        if entry.size is not None and len(out) > entry.size:
            del out[entry.size:]
        return bytes(out)

    def find(self, needle):
        needle = needle.lower().replace("\\", "/")
        return [e for e in self.entries if needle in e.name.lower().replace("\\", "/")]

    def read_text(self, entry):
        data = self.read(entry)
        for enc in ("utf-8-sig", "utf-16-le", "cp932", "gbk", "utf-8"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                continue
        return data.decode("utf-8", "ignore")


# ---------- CLI ----------
def cmd_list(ar, xp3):
    for e in xp3.entries:
        print("%10d\t%s" % (e.total_size, e.name))
    print("TOTAL=%d" % len(xp3.entries))


def cmd_info(ar, xp3):
    print("文件: %s" % xp3.path)
    print("索引: %s" % ("zlib 压缩" if xp3.index_kind == "zlib" else "未压缩"))
    print("条目: %d" % len(xp3.entries))
    total = sum(e.total_size for e in xp3.entries)
    print("解压后总大小: %.2f MB" % (total / 1048576.0))
    from collections import Counter
    c = Counter((e.name.rsplit(".", 1)[-1].lower() if "." in e.name else "(none)") for e in xp3.entries)
    print("扩展名 Top10:")
    for k, v in c.most_common(10):
        print("  %-10s %d" % (k, v))


def cmd_cat(ar, xp3):
    hits = xp3.find(ar.target)
    if not hits:
        print("没有匹配：%s" % ar.target, file=sys.stderr)
        return 2
    e = hits[0]
    data = xp3.read(e)
    try:
        sys.stdout.write(data.decode("utf-8"))
    except UnicodeDecodeError:
        # 日文游戏常见 Shift-JIS；尝试用 cp932 等编码输出
        try:
            sys.stdout.write(data.decode("cp932"))
        except UnicodeDecodeError:
            sys.stdout.buffer.write(data)
    print()
    print("// %s (%d bytes)" % (e.name, len(data)), file=sys.stderr)


def cmd_extract(ar, xp3):
    os.makedirs(ar.outdir, exist_ok=True)
    hits = xp3.entries if not ar.filter else xp3.find(ar.filter)
    if not hits:
        print("没有匹配的条目", file=sys.stderr)
        return 2
    ok = 0
    for e in hits:
        safe = e.name.replace("\\", "/").lstrip("/")
        if not safe or safe.startswith("../") or "/../" in safe:
            print("跳过可疑路径: %s" % e.name, file=sys.stderr)
            continue
        dst = os.path.join(ar.outdir, *safe.split("/"))
        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        try:
            data = xp3.read(e)
            with open(dst, "wb") as w:
                w.write(data)
            ok += 1
        except Exception as ex:
            print("失败 %s: %s" % (e.name, ex), file=sys.stderr)
    print("解包完成：%d/%d" % (ok, len(hits)))
    return 0


def cmd_grep(ar, xp3):
    exts = set(x.strip().lower() for x in ar.ext.split(",") if x.strip())
    hits = 0
    for e in xp3.entries:
        low = e.name.lower()
        ext = low.rsplit(".", 1)[-1] if "." in low else ""
        if exts and ext not in exts:
            continue
        if e.total_size > 8 * 1024 * 1024:
            continue
        try:
            txt = xp3.read_text(e)
        except Exception:
            continue
        for ln in txt.splitlines():
            if ar.keyword.lower() in ln.lower():
                print("%s :: %s" % (e.name, ln.strip()[:200]))
                hits += 1
    print("HITS=%d" % hits)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="XP3 归档读取/解包工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list", help="列出所有条目")
    p.add_argument("xp3")

    p = sub.add_parser("info", help="显示归档概况")
    p.add_argument("xp3")

    p = sub.add_parser("cat", help="输出单个文件内容")
    p.add_argument("xp3")
    p.add_argument("target", help="文件名或子串")

    p = sub.add_parser("extract", help="批量解包")
    p.add_argument("xp3")
    p.add_argument("outdir")
    p.add_argument("--filter", default="", help="只解包名字包含该子串的条目")

    p = sub.add_parser("grep", help="在脚本/文本中搜索关键词")
    p.add_argument("xp3")
    p.add_argument("keyword")
    p.add_argument("--ext", default="tjs,ks,txt,ini,cfg,csv,asd")

    ar = ap.parse_args(argv)
    xp3 = Xp3Archive(ar.xp3)
    return {
        "list": cmd_list,
        "info": cmd_info,
        "cat": cmd_cat,
        "extract": cmd_extract,
        "grep": cmd_grep,
    }[ar.cmd](ar, xp3)


if __name__ == "__main__":
    sys.exit(main() or 0)

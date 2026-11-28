#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Chen-Pang He
# SPDX-License-Identifier: MIT

"""以教育部音節表與辭典詞目驗證簡式方音單音節編碼。"""

import argparse
import re
import subprocess
from collections import defaultdict
from unicodedata import normalize
from xml.etree import ElementTree
from zipfile import ZipFile

ONSETS = {
    "": "", "p": "ㄅ", "ph": "ㄆ", "b": "ㄅ*", "m": "ㄇ", "t": "ㄉ",
    "th": "ㄊ", "n": "ㄋ", "l": "ㄌ", "k": "ㄍ", "kh": "ㄎ", "g": "ㄍ*",
    "ng": "ㄥ", "h": "ㄏ", "ts": "ㄗ", "tsh": "ㄘ", "s": "ㄙ", "j": "ㄗ*",
}
VOWELS = dict(zip("aiueo", "ㄚㄧㄨㄝㄜ"))
VOWEL_SEQUENCES = "a ai au e i ia iau ie io iu o oe oi oo u ua uai ue ui".split()
CODAS = {
    "": "", "m": "ㄇ", "n": "ㄋ", "ng": "ㄥ", "p": "ㄅ", "t": "ㄉ",
    "k": "ㄍ", "h": "ㄏ", "nn": "*", "nnh": "*ㄏ",
}
COMPOUNDS = {"ㄚㄧ": "ㄞ", "ㄚㄨ": "ㄠ", "ㄚㄋ": "ㄢ", "ㄚㄥ": "ㄤ"}
NASAL_ONSETS = {"m", "n", "ng"}
OPEN_TONES = {1: "", 2: "ˋ", 3: "ˇ", 5: "ˊ", 7: "˙"}
CHECKED_TONES = {4: "˙", 8: ""}
ACCENTS = {"\u0301": 2, "\u0300": 3, "\u0302": 5, "\u030c": 6,
           "\u0304": 7, "\u030d": 8, "\u030b": 9}
MARK_ALIASES = str.maketrans("ﾟ゚", "**")
TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"


def compact(code):
    """把拆寫換成複合韻符。標準輸出用符號最少的寫法，解析時兩種都收。"""
    for split, compound in COMPOUNDS.items():
        code = code.replace(split, compound)
    return code


def rime_codes():
    codes = {"m": "ㄇ", "mh": "ㄇㄏ", "ng": "ㄥ", "ngh": "ㄥㄏ"}
    for vowels in VOWEL_SEQUENCES:
        for coda, ending in CODAS.items():
            if vowels == "oo" and coda not in {"", "h"}:
                continue
            nucleus = "".join(VOWELS[vowel] for vowel in vowels)
            if vowels == "oo" or (
                vowels in {"o", "io"} and coda in {"k", "m", "ng", "p", "nn", "nnh"}
            ):
                nucleus = nucleus.rstrip("ㄜ") + "ㄛ"
            codes[vowels + coda] = compact(nucleus + ending)
    return codes


RIMES = rime_codes()
REVERSE_RIMES = {code: rime for rime, code in RIMES.items()}


def split_syllable(base):
    candidates = [
        (onset, base[len(onset):]) for onset in ONSETS
        if base.startswith(onset) and base[len(onset):] in RIMES
    ]
    if len(candidates) != 1:
        raise ValueError("韻母超出目前範圍或聲韻切分不唯一")
    onset, rime = candidates[0]
    if onset in NASAL_ONSETS and rime.endswith(("nn", "nnh")):
        raise ValueError("鼻音聲母後重複標鼻化")
    return onset, rime


def tone_codes(rime):
    return CHECKED_TONES if rime.endswith(("p", "t", "k", "h")) else OPEN_TONES


def encode(base, tone):
    onset, rime = split_syllable(base)
    return ONSETS[onset] + RIMES[rime] + tone_codes(rime)[tone]


def decode(code):
    code = normalize("NFC", code).translate(MARK_ALIASES)
    mark = code[-1:] if code[-1:] in {"ˋ", "ˇ", "ˊ", "˙"} else ""
    body = compact(code.removesuffix(mark))
    candidates = []
    for onset, prefix in ONSETS.items():
        if not body.startswith(prefix):
            continue
        rime = REVERSE_RIMES.get(body[len(prefix):])
        if rime is None or (onset in NASAL_ONSETS and rime.endswith(("nn", "nnh"))):
            continue
        for tone, suffix in tone_codes(rime).items():
            if suffix == mark:
                candidates.append((onset + rime, tone))
    if len(candidates) != 1:
        raise ValueError(f"簡式方音切分不唯一或格式無效：{code} → {candidates}")
    return candidates[0]


def read_matrix(pdf):
    layout = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True)
    rows = {}
    for line in layout.splitlines():
        match = re.fullmatch(r"\s*(\d{2})\s+([a-z]+)\s+(.*)", line)
        if not match:
            continue
        number, rime, cells = match.groups()
        entries = re.findall("[a-z]+", cells)
        if not entries or set(entries) - {onset + rime for onset in ONSETS}:
            raise ValueError(f"無法辨識音節表第 {number} 列")
        if number in rows:
            raise ValueError(f"音節表列號重複：{number}")
        rows[number] = entries
    if set(rows) != {f"{number:02}" for number in range(1, 76)}:
        raise ValueError("音節表未完整讀到第 01 至 75 列")
    bases = [base for row in rows.values() for base in row]
    if len(bases) != len(set(bases)):
        raise ValueError("音節表音節重複")
    return {(base, tone) for base in bases for tone in tone_codes(split_syllable(base)[1])}


def read_dictionary(ods):
    with ZipFile(ods) as archive:
        root = ElementTree.fromstring(archive.read("content.xml"))
    sheet = next(table for table in root.iter(TABLE + "table")
                 if table.get(TABLE + "name") == "詞目")
    rows = iter(sheet.iter(TABLE + "table-row"))

    def cell_text(cell):
        return " ".join("".join(p.itertext()) for p in cell.findall(TEXT + "p"))

    headers = [cell_text(cell) for cell in next(rows).findall(TABLE + "table-cell")]
    column = headers.index("羅馬字")
    strong, weak = set(), set()
    for row in rows:
        cells = row.findall(TABLE + "table-cell")
        if len(cells) <= column:
            continue
        reading = normalize("NFC", cell_text(cells[column]).lower())
        reading = re.sub(r"【(?:文|白|俗)】", "", reading)
        for phrase in re.split(r"[\s/.,!?，。？！、；;：:()（）「」\[\]…─―]+", reading):
            stressed, _, light = phrase.partition("--")
            strong.update(filter(None, stressed.split("-")))
            weak.update(filter(None, re.split("-+", light)))
    return strong, weak


def dictionary_syllables(strong):
    syllables = set()
    excluded = defaultdict(list)
    for token in sorted(strong):
        nfd = normalize("NFD", token)
        accents = [char for char in nfd if char in ACCENTS]
        base = "".join(char for char in nfd if char not in ACCENTS)
        if not re.fullmatch("[a-z]+", base) or len(accents) > 1:
            excluded["其他字元或記法"].append(token)
            continue
        tone = ACCENTS[accents[0]] if accents else (4 if base.endswith(("p", "t", "k", "h")) else 1)
        if tone in {6, 9}:
            excluded["第 6／9 調"].append(token)
            continue
        try:
            _, rime = split_syllable(base)
        except ValueError:
            excluded["聲韻超出目前範圍"].append(token)
            continue
        if tone not in tone_codes(rime):
            excluded["聲調與韻尾組合超出目前範圍"].append(token)
            continue
        syllables.add((base, tone))
    return syllables, excluded


def verify(label, syllables):
    by_code = defaultdict(set)
    for base, tone in sorted(syllables):
        by_code[encode(base, tone)].add((base, tone))
    collisions = {code: readings for code, readings in by_code.items() if len(readings) > 1}
    if collisions:
        raise ValueError(f"{label}有編碼碰撞：{collisions}")
    checks = 0
    for code, readings in by_code.items():
        expected, = readings
        for mark in "*ﾟ゚" if "*" in code else "*":
            actual = decode(code.replace("*", mark))
            if actual != expected or encode(*actual) != code:
                raise ValueError(f"{label}往返失敗：{expected} → {code} → {actual}")
            checks += 1
    print(f"{label}：{len(syllables)} 個音節，{len(by_code)} 個不同編碼，{checks} 次往返通過。")


def self_check():
    if len(RIMES) != len(REVERSE_RIMES):
        raise ValueError("韻母表有編碼碰撞")
    for mark, nfkc in {"゜": " ゚", "ﾟ": "゚", "゚": "゚", "˙": " \u0307"}.items():
        if normalize("NFC", mark) != mark or normalize("NFKC", mark) != nfkc:
            raise ValueError(f"Unicode 正規化結果與規格不符：{mark}")
    try:
        decode("ㄙㄚ゜")
    except ValueError:
        pass
    else:
        raise ValueError("全形半濁點 U+309C 不應被接受")
    examples = {
        ("gua", 2): "ㄍ*ㄨㄚˋ", ("bah", 4): "ㄅ*ㄚㄏ˙", ("sann", 1): "ㄙㄚ*",
        ("phinn", 7): "ㄆㄧ*˙", ("mia", 5): "ㄇㄧㄚˊ", ("lang", 5): "ㄌㄤˊ",
        ("png", 7): "ㄅㄥ˙", ("hmh", 4): "ㄏㄇㄏ˙", ("ngoo", 5): "ㄥㄛˊ",
        ("tong", 1): "ㄉㄛㄥ", ("tong", 7): "ㄉㄛㄥ˙", ("tok", 4): "ㄉㄛㄍ˙",
        ("tok", 8): "ㄉㄛㄍ", ("hiannh", 4): "ㄏㄧㄚ*ㄏ˙", ("ooh", 4): "ㄛㄏ˙",
        ("oh", 4): "ㄜㄏ˙", ("jio", 2): "ㄗ*ㄧㄜˋ", ("tsioh", 8): "ㄗㄧㄜㄏ",
        ("iong", 1): "ㄧㄛㄥ", ("an", 1): "ㄢ", ("ai", 3): "ㄞˇ",
        ("kuan", 5): "ㄍㄨㄢˊ", ("siau", 2): "ㄙㄧㄠˋ", ("ngiau", 1): "ㄥㄧㄠ",
        ("kuainn", 1): "ㄍㄨㄞ*", ("auh", 4): "ㄠㄏ˙", ("hiang", 1): "ㄏㄧㄤ",
        ("am", 3): "ㄚㄇˇ", ("ak", 8): "ㄚㄍ", ("ann", 7): "ㄚ*˙",
        ("mng", 5): "ㄇㄥˊ", ("m", 7): "ㄇ˙", ("ng", 5): "ㄥˊ",
    }
    for reading, expected in examples.items():
        if encode(*reading) != expected:
            raise ValueError(f"例字編碼錯誤：{reading} → {expected}")
        split = expected
        for pair, compound in COMPOUNDS.items():
            split = split.replace(compound, pair)
        if decode(split) != reading:
            raise ValueError(f"拆寫相容輸入解析錯誤：{split} → {reading}")
    for malformed in ("ㄚ˙˙", "˙ㄚ", "ㄚㄏˋ", "ㄇㄚ*", "ㄅ**ㄚ", "ㄅ＊ㄚ", "ㄚ \u0307"):
        try:
            decode(malformed)
        except ValueError:
            continue
        raise ValueError(f"誤收無效拼寫：{malformed}")
    verify("內建例字", examples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", help="教育部音節表 PDF，需要 pdftotext")
    parser.add_argument("--dictionary", help="教育部辭典 kautian.ods")
    args = parser.parse_args()

    self_check()
    inventories = []
    if args.matrix:
        matrix = read_matrix(args.matrix)
        verify(f"教育部音節表（{len({base for base, _ in matrix})} 個不計調音節）", matrix)
        inventories.append(matrix)
    if args.dictionary:
        strong, weak = read_dictionary(args.dictionary)
        syllables, excluded = dictionary_syllables(strong)
        verify(f"教育部辭典詞目（{len(strong)} 種重讀表記）", syllables)
        print(f"輕聲範圍內有 {len(weak)} 種表記，暫列為待驗。")
        for reason, forms in sorted(excluded.items()):
            print(f"略過 {reason} {len(forms)} 種：{'、'.join(forms)}")
        inventories.append(syllables)
    if len(inventories) > 1:
        verify("音節表與辭典聯集", set.union(*inventories))


if __name__ == "__main__":
    main()

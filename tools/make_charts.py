"""Draw the README charts as plain SVG (no dependencies).

Every value below is copied from the CSVs in ../data (the source file is named
next to each row). Run:  python tools/make_charts.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "images"
OUT.mkdir(exist_ok=True)

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
INK, INK2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
BLUE = "#257de0"
RAMP = ["#0e3d7e", "#1b64be", "#338ced", "#84b9f3"]  # ordinal, validated (dataviz validator, light)


def t(x, y, s, size=13, fill=INK, anchor="start", weight="normal"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>')


def hbar(x0, y, w, h, color, r=4):
    """Horizontal bar: square at the baseline, 4px rounded data end."""
    r = min(r, w / 2, h / 2)
    return (f'<path d="M{x0},{y} H{x0 + w - r} Q{x0 + w},{y} {x0 + w},{y + r} V{y + h - r} '
            f'Q{x0 + w},{y + h} {x0 + w - r},{y + h} H{x0} Z" fill="{color}"/>')


def vbar(x, base, w, h, color, r=4):
    r = min(r, w / 2, h / 2)
    top = base - h
    return (f'<path d="M{x},{base} V{top + r} Q{x},{top} {x + r},{top} H{x + w - r} '
            f'Q{x + w},{top} {x + w},{top + r} V{base} Z" fill="{color}"/>')


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<rect width="{w}" height="{h}" rx="8" fill="{SURFACE}"/>{body}</svg>')


def ranked(name, title, sub, rows, xmax, step, note):
    """rows: (label, detail, value, value_text)."""
    W, left, right, top, rowh, barh = 900, 330, 70, 78, 34, 16
    H = top + rowh * len(rows) + (74 if note else 56)
    plot = W - left - right
    sx = lambda v: plot * v / xmax
    b = [t(24, 32, title, 18, weight="600"), t(24, 54, sub, 13, INK2)]
    for v in range(0, xmax + 1, step):
        x = left + sx(v)
        b.append(f'<line x1="{x}" y1="{top - 6}" x2="{x}" y2="{H - 46 - (18 if note else 0)}" stroke="{GRID}"/>')
        b.append(t(x, H - 30 - (18 if note else 0), v, 11, INK2, "middle"))
    b.append(t(left + plot / 2, H - 12 - (18 if note else 0), "tokens per second written (higher is faster)", 11, INK2, "middle"))
    for i, (label, detail, v, vt) in enumerate(rows):
        y = top + i * rowh
        b.append(t(left - 12, y + 9, label, 13, INK, "end", "600"))
        b.append(t(left - 12, y + 24, detail, 11, INK2, "end"))
        b.append(hbar(left, y + 2, max(sx(v), 3), barh, BLUE))
        b.append(t(left + sx(v) + 6, y + 15, vt, 12, INK))
    if note:
        b.append(t(left + plot / 2, H - 10, note, 11, INK2, "middle"))
    (OUT / name).write_text(svg(W, H, "".join(b)), encoding="utf-8")


# 1. Qwen 4 35B-A3B by engine (source files in data/qwen4-35b.csv)
ranked("qwen4-engines.svg",
       "Qwen 4 35B-A3B on one GTX 1080 Ti: the engine matters most",
       "Write speed of one chat, same model family, experts partly in CPU RAM",
       [("ik_llama.cpp · UD-IQ4_XS", "n-cpu-moe 30 · unsloth2.md", 31.40, "31.4"),
        ("ik_llama.cpp · UD-Q4_K_XL", "n-cpu-moe 28 · qwen4-engines3.md", 27.73, "27.7"),
        ("ik_llama.cpp · UD-Q4_K_XL", "n-cpu-moe 32 · qwen4-engines3.md", 24.21, "24.2"),
        ("llama.cpp + MTP draft", "b13151, n-cpu-moe 32 · qwen4-engines3.md", 19.35, "19.4"),
        ("Ollama 0.40.21 · Q4_K_M", "batch 1024 · fix-results.md", 18.9, "18.9"),
        ("llama.cpp · UD-Q4_K_XL", "n-cpu-moe 28 · qwen4-engines3.md", 17.26, "17.3"),
        ("llama.cpp · UD-Q4_K_XL", "n-cpu-moe 32 · qwen4-engines3.md", 15.30, "15.3"),
        ("ik_llama.cpp · CPU only", "no GPU · qwen4-engines3.md", 10.45, "10.5"),
        ("llama.cpp · CPU only", "no GPU · qwen4-engines3.md", 5.742, "5.7")],
       35, 5, "")

# 2. Best measured write speed, models 14B and larger (data/*.csv)
ranked("models-ranked.svg",
       "Best measured write speed, models 14B and larger",
       "Each model's fastest single measurement on this server, any engine",
       [("deepseek-coder-v2 16B", "llama.cpp auto-fit · llamacpp-all.md", 49.56, "49.6"),
        ("LFM2.5-24B-A2B", "llama.cpp auto-fit · more-models.md", 37.65, "37.7"),
        ("Qwen 3.6 35B-A3B", "llama.cpp + MTP, ncm 26 · tuning-qwen36-r2.md", 37.25, "37.3"),
        ("Qwen 4 35B-A3B", "ik_llama.cpp, IQ4_XS · unsloth2.md", 31.40, "31.4"),
        ("gemma-4-26B (QAT q4_0)", "llama.cpp auto-fit · new-hf-models.md", 29.65, "29.7"),
        ("qwen3 14B", "llama.cpp auto-fit · llamacpp-all.md", 29.13, "29.1"),
        ("gpt-oss 20B", "Ollama auto · FINAL.md", 28.2, "28.2"),
        ("flint v1.1 (40B, 2.5B active)", "llama.cpp auto-fit · flint-qwen27b.md", 27.50, "27.5"),
        ("Nemotron 3.5 Lightning 30B-A3B", "llama.cpp auto-fit · new-candidates.md", 24.35, "24.4"),
        ("qwen3-coder 30B", "llama.cpp auto-fit · llamacpp-all.md", 23.85, "23.9"),
        ("Qwen3.8 27B dense (Q2_K_XL)", "llama.cpp auto-fit · flint-qwen27b.md", 15.14, "15.1"),
        ("Qwen3-Coder-Next", "llama.cpp auto-fit · new-candidates.md", 14.23, "14.2"),
        ("qwen3-next 80B", "Ollama auto · FINAL.md", 12.6, "12.6"),
        ("Inkling 2 Mini", "llama.cpp, ncm 16 · inkling.log", 10.90, "10.9"),
        ("gpt-oss 120B", "Ollama auto · FINAL.md", 10.7, "10.7"),
        ("qwen3.5 122B", "Ollama auto · latest.md", 8.8, "8.8"),
        ("Leanstral 1.5 119B-A6B", "llama.cpp auto-fit · more-models.md", 4.053, "4.1"),
        ("llama3.3 70B dense", "Ollama auto · 20261115-0256.md", 0.2, "0.2")],
       50, 10, "")

# 3. Placement: Ollama write tok/s by placement (latest.md, writing table)
models = [("qwen2.5 7B", [45.7, 12.9, 7.9, 6.5]),
          ("gemma4 12B", [42.2, 16.4, 9.5, 5.0]),
          ("ministral-3 14B", [28.9, 9.1, 5.2, 2.9])]
places = ["All on GPU", "75% on GPU", "50% on GPU", "CPU only"]
W, H, left, base, top = 900, 400, 70, 320, 90
plot_w, ymax = W - left - 40, 50
sy = lambda v: (base - top) * v / ymax
b = [t(24, 32, "Spilling a small model off the GPU costs most of its speed", 18, weight="600"),
     t(24, 54, "Ollama write speed by placement, same model and prompt (latest.md)", 13, INK2)]
lx = 24
for i, p in enumerate(places):  # legend
    b.append(f'<rect x="{lx}" y="66" width="12" height="12" rx="2" fill="{RAMP[i]}"/>')
    b.append(t(lx + 18, 77, p, 12, INK))
    lx += 140
for v in range(0, ymax + 1, 10):
    y = base - sy(v)
    b.append(f'<line x1="{left}" y1="{y}" x2="{W - 40}" y2="{y}" stroke="{GRID}"/>')
    b.append(t(left - 8, y + 4, v, 11, INK2, "end"))
b.append(t(18, (base + top) / 2, "tok/s", 11, INK2, "start"))
gw = plot_w / len(models)
bw, gap = 34, 2
for gi, (m, vals) in enumerate(models):
    gx = left + gi * gw + (gw - (4 * bw + 3 * gap)) / 2
    for i, v in enumerate(vals):
        x = gx + i * (bw + gap)
        b.append(vbar(x, base, bw, sy(v), RAMP[i]))
        b.append(t(x + bw / 2, base - sy(v) - 6, v, 11, INK, "middle"))
    b.append(t(left + gi * gw + gw / 2, base + 22, m, 13, INK, "middle", "600"))
b.append(t(W - 16, H - 14, "Big MoE models are the exception: they are built to run split (see the other charts).", 11, INK2, "end"))
(OUT / "placement.svg").write_text(svg(W, H, "".join(b)), encoding="utf-8")

# 4. Qwen 4 quant sizes on ik_llama.cpp (unsloth2.md, quality.md)
ranked("qwen4-quants.svg",
       "Qwen 4 35B-A3B file size vs speed (ik_llama.cpp)",
       "Smaller files leave room for more experts on the GPU; IQ3_XXS lost the 30k-token recall test",
       [("UD-IQ3_XXS", "recall FAIL · KLD 0.049", 31.57, "31.6"),
        ("UD-IQ4_XS (default)", "recall PASS · KLD 0.038", 31.40, "31.4"),
        ("UD-Q3_K_XL", "recall PASS · KLD 0.038", 30.65, "30.7"),
        ("UD-Q4_K_XL", "recall PASS · reference", 26.70, "26.7")],
       35, 5, "KLD = KL divergence vs UD-Q4_K_XL (quality.md)")

# Banner
W, H = 960, 330
b = ['<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#0d1526"/><stop offset="1" stop-color="#1a2747"/></linearGradient>'
     '<radialGradient id="glow"><stop stop-color="#2fd6b0" stop-opacity=".28"/><stop offset="1" stop-color="#2fd6b0" stop-opacity="0"/></radialGradient></defs>',
     f'<rect width="{W}" height="{H}" rx="22" fill="url(#bg)"/><circle cx="800" cy="60" r="270" fill="url(#glow)"/>',
     t(48, 62, "LOCAL AI BENCHMARK  •  11 GB  •  PASCAL  •  2017", 16, "#2fd6b0", weight="700"),
     t(48, 116, "GTX 1080 Ti AI Benchmarks", 46, "#f3f6fc", weight="700"),
     t(48, 152, "Local LLMs, image, video and 3D on one old home server, with every number sourced.", 20, "#a9b7d0")]
stats = [("48", "local models", "in the Ollama speed test"), ("31.4", "tokens/s", "Qwen4 35B on ik_llama.cpp"),
         ("2.2", "minutes", "for a 1-megapixel image")]
for i, (big, small, line) in enumerate(stats):
    x = 48 + i * 294
    b.append(f'<rect x="{x}" y="180" width="276" height="118" rx="16" fill="#fff" fill-opacity=".07"/>')
    b.append(t(x + 22, 236, big, 44, "#2fd6b0", weight="700"))
    b.append(t(x + 34 + len(big) * 26 - 12 * big.count("."), 236, small, 18, "#f3f6fc", weight="700"))
    b.append(t(x + 22, 272, line, 17, "#a9b7d0"))
(OUT / "banner.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{"".join(b)}</svg>',
    encoding="utf-8")
print("wrote", sorted(p.name for p in OUT.glob("*.svg")))

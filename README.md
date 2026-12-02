# OfferForge ⚡

> **10 秒测出岗位值不值得投，一键生成高过关率中英 ATS 简历。**
> A local-first, bilingual (ZH/EN) AI Job Fit Scorer & ATS Resume Studio. Zero server, 100% local privacy.

## Why OfferForge?
- **投前止损评分（1–5 分）**：粘贴简历与目标 JD，10 秒算出匹配度、关键词缺口热力图与止损建议，告别无效海投。
- **ATS 友好单栏 PDF 导出**：原生浏览器可检索文本排版（拒绝多栏/图片陷阱），过北美/大厂 ATS 机筛。
- **纯本地 · 零服务器 · 隐私绝对安全**：所有简历与投递记录仅存在本地浏览器；自带免 Key 离线规则分析 + BYOK（DeepSeek / Gemini / OpenAI / Ollama）深度改写。
- **开箱即变现**：内置免费试用次数 + 离线签名激活码（支持闲鱼 / 小红书 / Gumroad 买断制）。

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 -m offerforge serve --port 8092
# Mint Pro activation keys for distribution:
python3 -m offerforge.license gen --count 5
```

## Architecture
```text
offerforge/
├── analyzer.py      # Bilingual EN/ZH JD-Resume fit scorer & ATS keyword gap engine
├── license.py       # Offline deterministic Pro activation key generator & verifier
├── server.py        # Zero-dependency local HTTP server + JSON API
web/
├── index.html       # 100% static deployable web app (Cloudflare Pages / Vercel ready)
├── styles.css       # Warm daylight editorial UI + @media print ATS PDF layout
└── app.js           # Client-side analyzer, BYOK AI rewrite hook, Pro activation & export
```

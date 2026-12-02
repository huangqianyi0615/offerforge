"""Bilingual (EN/ZH) deterministic Job Fit Scorer & ATS Keyword Gap Analyzer."""

from __future__ import annotations

import re
from typing import Any

# Curated high-signal cross-industry skill & domain dictionary (EN + ZH)
KNOWN_SKILLS: tuple[str, ...] = (
    # Engineering & AI
    "python", "java", "typescript", "javascript", "go", "rust", "c++", "c#", ".net", "sql",
    "react", "vue", "next.js", "node.js", "flutter", "swift", "kotlin", "docker", "kubernetes",
    "aws", "gcp", "azure", "linux", "git", "ci/cd", "graphql", "rest api", "microservices",
    "redis", "postgresql", "mysql", "mongodb", "llm", "rag", "agent", "prompt engineering",
    "pytorch", "tensorflow", "machine learning", "nlp", "data pipeline", "spark", "airflow",
    "tableau", "power bi", "frontend", "backend", "fullstack", "cloud native", "automation",
    # Product, Design, Growth & Business
    "product management", "roadmap", "prd", "a/b testing", "funnel", "retention", "growth",
    "seo", "sem", "crm", "saas", "b2b", "b2c", "figma", "design system", "ux research",
    "prototyping", "agile", "scrum", "jira", "kpi", "okr", "sql analytics", "data analysis",
    "stakeholder", "go-to-market", "gtm", "pricing", "monetization", "financial modeling",
    "excel", "valuation", "supply chain", "risk control", "performance optimization",
    "project management",
    # Chinese high-frequency JD keywords
    "产品经理", "需求分析", "数据分析", "用户增长", "商业化", "留存", "转化率", "跨部门协作",
    "项目管理", "人工智能", "大模型", "提示词", "自动化", "前端", "后端", "全栈", "架构设计",
    "性能优化", "高并发", "微服务", "云原生", "测试", "跨境电商", "海外运营", "社媒增长",
    "内容营销", "小红书", "短视频", "财务分析", "风险控制", "供应链", "英语流利", "双语",
    "机器学习", "AB测试",
)

# Curated bilingual (EN <-> ZH) & technical synonym map for cross-language skill coverage
BILINGUAL_ALIASES: dict[str, tuple[str, ...]] = {
    "go": ("golang",),
    "golang": ("go",),
    "kubernetes": ("k8s",),
    "k8s": ("kubernetes",),
    "postgresql": ("postgres",),
    "postgres": ("postgresql",),
    "react": ("react.js", "reactjs"),
    "react.js": ("react", "reactjs"),
    "reactjs": ("react", "react.js"),
    "vue": ("vue.js", "vuejs"),
    "vue.js": ("vue", "vuejs"),
    "vuejs": ("vue", "vue.js"),
    "next.js": ("nextjs",),
    "nextjs": ("next.js",),
    "node.js": ("nodejs",),
    "nodejs": ("node.js",),
    "ci/cd": ("cicd",),
    "cicd": ("ci/cd",),
    "rest api": ("restful", "restful api"),
    "restful": ("rest api", "restful api"),
    "restful api": ("rest api", "restful"),
    "a/b testing": ("ab testing", "a/b test", "ab测试", "a/b测试"),
    "ab testing": ("a/b testing", "a/b test", "ab测试", "a/b测试"),
    "a/b test": ("a/b testing", "ab testing", "ab测试", "a/b测试"),
    "ab测试": ("a/b testing", "ab testing", "a/b test", "a/b测试"),
    "a/b测试": ("a/b testing", "ab testing", "a/b test", "ab测试"),
    "machine learning": ("机器学习", "ml"),
    "机器学习": ("machine learning", "ml"),
    "ml": ("machine learning", "机器学习"),
    "supply chain": ("供应链",),
    "供应链": ("supply chain",),
    "frontend": ("前端",),
    "前端": ("frontend",),
    "backend": ("后端",),
    "后端": ("backend",),
    "fullstack": ("full-stack", "全栈"),
    "full-stack": ("fullstack", "全栈"),
    "全栈": ("fullstack", "full-stack"),
    "cloud native": ("云原生",),
    "云原生": ("cloud native",),
    "automation": ("自动化",),
    "自动化": ("automation",),
    "financial modeling": ("财务分析",),
    "财务分析": ("financial modeling",),
    "risk control": ("风险控制",),
    "风险控制": ("risk control",),
    "retention": ("留存",),
    "留存": ("retention",),
    "growth": ("增长", "用户增长"),
    "增长": ("growth", "用户增长"),
    "用户增长": ("growth", "增长"),
    "funnel": ("漏斗", "转化率"),
    "漏斗": ("funnel", "转化率"),
    "转化率": ("funnel", "漏斗"),
    "product management": ("产品经理", "产品管理"),
    "产品经理": ("product management", "product manager"),
    "sql analytics": ("数据分析", "data analysis", "data analytics"),
    "data analysis": ("数据分析", "sql analytics", "data analytics"),
    "数据分析": ("sql analytics", "data analysis", "data analytics"),
    "stakeholder": ("stakeholders", "跨部门协作", "跨部门沟通", "跨团队协作"),
    "stakeholders": ("stakeholder", "跨部门协作", "跨部门沟通", "跨团队协作"),
    "跨部门协作": ("stakeholder", "stakeholders", "cross-functional"),
    "llm": ("大模型", "大语言模型"),
    "大模型": ("llm", "large language model"),
    "prompt engineering": ("提示词", "提示词工程"),
    "提示词": ("prompt engineering",),
    "pricing": ("商业化", "定价", "monetization"),
    "monetization": ("商业化", "pricing"),
    "商业化": ("pricing", "monetization"),
    "microservices": ("微服务", "microservice"),
    "微服务": ("microservices", "microservice"),
    "performance optimization": ("性能优化",),
    "性能优化": ("performance optimization",),
    "project management": ("项目管理",),
    "项目管理": ("project management",),
}

_EN_STOPWORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "your", "will", "have", "are", "you",
    "our", "work", "team", "role", "experience", "years", "strong", "ability", "skills", "using",
    "including", "across", "within", "about", "into", "more", "must", "preferred", "required",
    "looking", "join", "help", "build", "make", "best", "high", "good", "well", "such", "other",
    # JD boilerplate headings & metadata
    "responsibilities", "responsibility", "requirements", "requirement", "qualifications",
    "qualification", "overview", "benefits", "description", "location", "company", "summary",
    "position", "salary", "compensation", "culture", "mission", "education", "background",
    "hiring", "seeking", "apply", "what", "who", "why", "how", "where", "when",
    # Generic sentence-initial verbs & filler
    "drive", "own", "partner", "lead", "manage", "collaborate", "deliver", "design", "develop",
    "create", "define", "execute", "improve", "optimize", "support", "maintain", "ensure",
    "provide", "analyze", "identify", "implement", "launch", "scale", "grow", "ship", "write",
    "review", "mentor", "guide", "coordinate", "communicate", "present", "report", "track",
    "measure", "understand", "demonstrate", "proven", "excellent", "passion", "passionate",
    "familiar", "proficient", "knowledge", "working", "hands-on", "cross-functional",
    # Seniority & generic role titles
    "senior", "junior", "bilingual", "manager", "engineer", "staff", "principal", "director",
    "head", "intern", "associate", "specialist", "analyst", "developer", "designer", "architect",
    "consultant", "coordinator", "full-time", "part-time", "remote", "hybrid", "onsite",
    "global", "international", "english", "chinese", "mandarin", "fluent", "native",
    # Generic JD noise terms
    "bachelor", "master", "pto", "product", "systems", "computer", "science", "core", "web", "qps",
})

_METRIC_RE = re.compile(
    r"(\d+(?:\.\d+)?\s*(?:%|(?:ms|qps|tps|min|hrs|hours|gb|tb|x|k|m)(?![a-zA-Z])|倍|万|亿|\+|小时|分钟|天|个月)|[\$¥￥€£]\s*\d+)",
    re.IGNORECASE,
)
_EN_WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+#./-]+")
_URL_RE = re.compile(r"(?:https?://|www\.)[a-zA-Z0-9._~:/?#\[\]@!$&'*+,;=%-]+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_DOMAIN_NOISE_RE = re.compile(r"\.(?:com|org|net|io|cn|co|edu|gov)(?:\.[a-z]{2})?$", re.IGNORECASE)
_ABBREV_NOISE = frozenset({"e.g", "i.e", "etc", "n/a", "w/o", "vs", "inc", "llc", "ltd"})
_SHORT_SLASH_PAIRS = frozenset({"ui/ux", "ux/ui", "ai/ml", "ml/ai", "tcp/ip", "ci/cd", "i/o", "r/w"})

_WEAK_VERBS_ZH: tuple[str, ...] = ("负责", "参与", "协助", "帮忙", "配合")
_WEAK_VERBS_EN_RE = re.compile(
    r"\b(responsible\s+for|helped\s+with|worked\s+on|assisted\s+in|participated\s+in)\b",
    re.IGNORECASE,
)

_METADATA_CONTACT_RE = re.compile(
    r"(?:@|https?://|www\.|github\.com|linkedin\.com|"
    r"^(?:email|e-mail|phone|tel|mobile|location|address|portfolio|website|github|linkedin|"
    r"邮箱|电话|手机|微信|地址|作品集|个人主页)\s*[:：])",
    re.IGNORECASE,
)
_RESUME_SECTION_HEADINGS = frozenset({
    "experience", "work experience", "professional experience", "employment", "employment history",
    "education", "academic background", "skills", "technical skills", "core skills",
    "competencies", "core competencies", "summary", "professional summary", "profile",
    "about", "about me", "objective", "projects", "key projects", "selected projects",
    "certifications", "certificates", "awards", "honors", "publications", "languages",
    "interests", "additional information",
    "核心经历", "工作经历", "工作经验", "职业经历", "实习经历", "教育背景", "教育经历",
    "学历背景", "项目经历", "项目经验", "核心项目", "专业技能", "技能专长", "核心技能",
    "个人技能", "个人简介", "个人总结", "职业概述", "自我评价", "荣誉奖项", "证书奖项", "语言能力",
})
_DATE_RANGE_RE = re.compile(
    r"(?:19|20)\d{2}(?:[./-]\d{1,2})?\s*(?:[-–—~至到]|to)\s*"
    r"(?:(?:19|20)\d{2}(?:[./-]\d{1,2})?|present|current|now|至今|现在)",
    re.IGNORECASE,
)
_EN_ACTION_START_RE = re.compile(
    r"^(?:architected|built|led|drove|owned|managed|designed|developed|implemented|launched|"
    r"delivered|created|improved|optimized|reduced|increased|scaled|spearheaded|established|"
    r"coordinated|partnered|collaborated|authored|shipped|migrated|automated|refactored|"
    r"analyzed|defined|executed|streamlined|mentored|conducted|maintained|supported|operated|"
    r"resolved|integrated|deployed|tested|reviewed)\b",
    re.IGNORECASE,
)
_ZH_ACTION_START_RE = re.compile(
    r"^(?:主导|搭建|推动|重构|设计|开发|实现|优化|提升|降低|完成|使用|通过|基于|协调|统筹|"
    r"推进|落地|制定|编写|维护|管理|策划|运营|分析|构建|打造|建立|引入|带领|指导|解决|支持|组织|开展)"
)
_TITLE_ROLE_RE = re.compile(
    r"(?:\b(?:manager|engineer|director|lead|designer|analyst|developer|architect|consultant|"
    r"specialist|intern|vp|cto|ceo|coo|cpo|founder|head|scientist|researcher|coordinator)\b|"
    r"产品经理|工程师|总监|经理|负责人|设计师|分析师|顾问|架构师|科学家|实习生)",
    re.IGNORECASE,
)


_MARKDOWN_HR_RE = re.compile(
    r"^(?:[-]{3,}|[*]{3,}|[_]{3,}|[=]{3,}|(?:-\s+){2,}-|(?:\*\s+){2,}\*|(?:_\s+){2,}_)$"
)


_ORDERED_BULLET_RE = re.compile(r"^\d{1,2}(?:\.\s+|[)）、]\s*)")


def _is_bullet_line(ln: str) -> bool:
    """Return True if a stripped resume line starts with a bullet or numbered list marker (excluding Markdown **bold**)."""
    return (
        ln.startswith(("-", "•", "·"))
        or (ln.startswith("*") and not ln.startswith("**"))
        or bool(_ORDERED_BULLET_RE.match(ln))
    )


def _is_resume_metadata_line(line: str) -> bool:
    """Return True if a non-bullet resume line is contact info, section heading, or role/date header."""
    ln = (line or "").strip()
    if not ln:
        return True
    if _MARKDOWN_HR_RE.match(ln):
        return True
    if _is_bullet_line(ln):
        return False
    if re.match(r"^#{1,6}\s+\S", ln):
        return True

    norm = re.sub(r"^#+\s*", "", ln).strip()
    is_standalone_bold = False
    while True:
        trimmed = re.sub(r"[:：\s]+$", "", norm)
        if len(trimmed) >= 4 and (
            (trimmed.startswith("**") and trimmed.endswith("**") and "**" not in trimmed[2:-2])
            or (trimmed.startswith("__") and trimmed.endswith("__") and "__" not in trimmed[2:-2])
        ):
            is_standalone_bold = True
            norm = trimmed[2:-2].strip()
        else:
            break
    if not norm:
        return True

    # 1. Contact info, email, or URL
    if _METADATA_CONTACT_RE.search(norm):
        return True

    has_metric = bool(_METRIC_RE.search(norm))

    # 2. Pipe-delimited header/metadata line without quantitative metrics
    if ("|" in norm or "｜" in norm) and not has_metric:
        return True

    # 3. Common resume section heading (allowing trailing colon)
    heading_norm = re.sub(r"[:：\s]+$", "", norm).strip().lower()
    if heading_norm in _RESUME_SECTION_HEADINGS:
        return True

    has_weak_verb = any(verb in norm for verb in _WEAK_VERBS_ZH) or bool(_WEAK_VERBS_EN_RE.search(norm))

    # 3b. Standalone bold heading without weak verbs, metrics, or sentence-ending punctuation
    if is_standalone_bold and not has_weak_verb and not has_metric and not re.search(r"[.。;；!！?？]", norm):
        return True

    # 4a. Employment/education date-range header line without weak verbs or metrics
    if _DATE_RANGE_RE.search(norm) and not has_weak_verb and not has_metric:
        return True

    # 4b. Short (<65 chars) punctuation-free role/company header line (excluding action/experience sentences)
    if (
        len(norm) < 65
        and not has_weak_verb
        and not has_metric
        and not re.search(r"[.。;；!！?？]", norm)
        and not _EN_ACTION_START_RE.search(norm)
        and not _ZH_ACTION_START_RE.search(norm)
        and _TITLE_ROLE_RE.search(norm)
    ):
        return True

    return False


_INHERENT_S_SUFFIXES: tuple[str, ...] = (
    "ss", "us", "is", "js", "ts", "ops", "aws", "aas", "dis", "k8s", "tics",
)


def _singular_stem(term: str) -> str:
    """Return singular stem by stripping trailing 's' for plural dynamic ASCII terms."""
    if any(ord(ch) > 127 for ch in term):
        return ""
    key = term.lower()
    if len(key) < 4 or not key.endswith("s"):
        return ""
    if any(key.endswith(suf) for suf in _INHERENT_S_SUFFIXES):
        return ""
    return key[:-1]


def _term_matches(term: str, raw: str, low: str) -> bool:
    """Check if a single skill term appears in text with appropriate word boundaries."""
    if any(ord(ch) > 127 for ch in term):
        if term == "测试":
            return "测试" in re.sub(r"a/?b\s*测试", "", low)
        return term.lower() in low
    key = term.lower()
    # Prevent short alphabetic words (e.g. "go") from matching inside hyphenated
    # compounds like "go-to-market" or "go-live", while still allowing longer
    # technical terms like "Python-based" or "SQL-based" to match.
    if len(key) <= 2 and key.isalpha():
        pat = r"(?<![a-z0-9-])" + re.escape(key) + r"(?![a-z0-9-])"
    else:
        suffix = "s?" if (len(key) >= 3 and "a" <= key[-1] <= "z" and key[-1] not in ("s", "x", "z")) else ""
        pat = r"(?<![a-z0-9])" + re.escape(key) + suffix + r"(?![a-z0-9])"
    return bool(re.search(pat, low))


def _is_synonym_of_seen(key: str, seen: set[str]) -> bool:
    """Return True if key (or its .js-stripped form) is already in seen or aliases a seen term."""
    if key in seen:
        return True
    norm = key[:-3] if key.endswith(".js") and len(key) > 3 else ""
    if norm and norm in seen:
        return True
    for candidate in (key, norm):
        if not candidate:
            continue
        for alias in BILINGUAL_ALIASES.get(candidate, ()):
            if alias.lower() in seen:
                return True
    for existing in seen:
        aliases = BILINGUAL_ALIASES.get(existing, ())
        if key in aliases or (norm and norm in aliases):
            return True
    return False


def _matches_with_aliases(term: str, raw: str, low: str) -> bool:
    """Check whether a JD term or any of its bilingual aliases appears in resume text."""
    if _term_matches(term, raw, low):
        return True
    key = term.lower()
    for alias in BILINGUAL_ALIASES.get(key, ()):
        if _term_matches(alias, raw, low):
            return True
    stem = _singular_stem(term)
    if stem:
        if _term_matches(stem, raw, low):
            return True
        for alias in BILINGUAL_ALIASES.get(stem, ()):
            if _term_matches(alias, raw, low):
                return True
    return False


def extract_keywords(text: str, *, max_terms: int = 24) -> list[str]:
    """Extract prioritized bilingual domain keywords from a JD or resume."""
    raw = (text or "").strip()
    if not raw:
        return []
    cleaned = _EMAIL_RE.sub(" ", _URL_RE.sub(" ", raw))
    low = cleaned.lower()
    found: list[str] = []
    seen: set[str] = set()

    for skill in KNOWN_SKILLS:
        key = skill.lower()
        if _is_synonym_of_seen(key, seen):
            continue
        if _term_matches(skill, cleaned, low):
            seen.add(key)
            found.append(skill)

    # Collect sub-tokens of already-matched multi-word / hyphenated phrases so we
    # don't redundantly extract fragments like "A/B" when "a/b testing" is matched.
    phrase_tokens: set[str] = set()
    for term in seen:
        if " " in term or "-" in term:
            for part in re.split(r"[\s-]+", term):
                if part:
                    phrase_tokens.add(part)
        if term.startswith(".") and len(term) > 1:
            phrase_tokens.add(term[1:])

    # Supplement with frequent capitalized/technical English terms from JD
    if len(found) < max_terms:
        counts: dict[str, int] = {}
        display: dict[str, str] = {}
        for m in _EN_WORD_RE.finditer(cleaned):
            raw_tok = m.group(0).strip(".-/")
            if not raw_tok:
                continue
            raw_lt = raw_tok.lower()
            if _is_synonym_of_seen(raw_lt, seen) or raw_lt in phrase_tokens or raw_lt in _ABBREV_NOISE:
                continue
            if "/" in raw_tok and raw_lt not in _SHORT_SLASH_PAIRS:
                candidates = [part.strip(".-/") for part in raw_tok.split("/") if part.strip(".-/")]
            else:
                candidates = [raw_tok]
            for tok in candidates:
                lt = tok.lower()
                if (
                    len(lt) < 3
                    or len(lt) > 25
                    or lt in _EN_STOPWORDS
                    or lt in _ABBREV_NOISE
                    or _is_synonym_of_seen(lt, seen)
                    or lt in phrase_tokens
                    or (len(lt) >= 4 and lt.endswith("s") and (lt[:-1] in seen or lt[:-1] in phrase_tokens))
                    or _DOMAIN_NOISE_RE.search(lt)
                ):
                    continue
                if any(ch.isupper() for ch in tok) or any(c in tok for c in "+#./"):
                    counts[lt] = counts.get(lt, 0) + 1
                    display.setdefault(lt, tok)
        for lt, _cnt in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            if len(found) >= max_terms:
                break
            if _is_synonym_of_seen(lt, seen):
                continue
            seen.add(lt)
            found.append(display[lt])

    return found[:max_terms]


def lint_resume_bullets(resume_text: str) -> list[dict[str, Any]]:
    """Diagnose weak passive verbs and missing quantitative metrics in resume bullets."""
    raw = (resume_text or "").strip()
    if not raw:
        return []

    findings: list[tuple[int, int, dict[str, Any]]] = []
    for idx, ln in enumerate(ln.strip() for ln in raw.splitlines() if ln.strip()):
        if _is_resume_metadata_line(ln):
            continue
        if not (_is_bullet_line(ln) or len(ln) > 20):
            continue

        weak_zh = next((verb for verb in _WEAK_VERBS_ZH if verb in ln), "")
        weak_en_match = None if weak_zh else _WEAK_VERBS_EN_RE.search(ln)
        weak_hit = weak_zh or (weak_en_match.group(0) if weak_en_match else "")
        missing_metric = not bool(_METRIC_RE.search(ln))

        issues: list[str] = []
        if weak_hit:
            issues.append("weak_verb")
        if missing_metric:
            issues.append("missing_metric")
        if not issues:
            continue

        if "weak_verb" in issues and "missing_metric" in issues:
            if weak_zh:
                hint = (
                    f"建议将弱动词「{weak_hit}」替换为强动作词（如主导/搭建/推动/重构），"
                    "并补充量化结果（如转化率 +25%、效率提升 2x 或节省 ¥30 万）。"
                )
                hint_en = (
                    f'Replace weak verb "{weak_hit}" with a strong action verb (e.g., Led/Architected/Drove/Delivered) '
                    "and add a quantified outcome (e.g., +25% conversion, 2x efficiency, or $100k saved)."
                )
            else:
                hint = (
                    f"建议将弱表达「{weak_hit}」替换为强动作词（如 Led/Architected/Drove/Delivered），"
                    "并补充具体量化指标（如 +25%、3x、$100k）。"
                )
                hint_en = (
                    f'Replace weak phrase "{weak_hit}" with a strong action verb (e.g., Led/Architected/Drove/Delivered) '
                    "and add a concrete metric (e.g., +25%, 3x, $100k)."
                )
            priority = 0
        elif "weak_verb" in issues:
            if weak_zh:
                hint = f"建议将弱动词「{weak_hit}」替换为更具主导性的强动作词（如主导/搭建/推动/重构），突出个人贡献。"
                hint_en = (
                    f'Replace weak verb "{weak_hit}" with a stronger ownership verb '
                    "(e.g., Led/Architected/Drove/Built) to highlight personal impact."
                )
            else:
                hint = f"建议将弱表达「{weak_hit}」替换为强动作词（如 Led/Architected/Drove/Launched），突出个人主导权。"
                hint_en = (
                    f'Replace weak phrase "{weak_hit}" with a strong action verb '
                    "(e.g., Led/Architected/Drove/Launched) to emphasize ownership."
                )
            priority = 1
        else:
            hint = "缺少量化成果：建议补充具体数字指标（如转化率 +20%、效率提升 2x、节省 ¥30 万或覆盖 10 万+ 用户）。"
            hint_en = (
                "Missing quantified impact: add concrete metrics "
                "(e.g., +20% conversion, 2x efficiency, $100k saved, or 100k+ users)."
            )
            priority = 2

        findings.append((priority, idx, {"line": ln, "issues": issues, "hint": hint, "hint_en": hint_en}))

    findings.sort(key=lambda item: (item[0], item[1]))
    return [entry for _prio, _idx, entry in findings[:5]]


def analyze_job_fit(resume_text: str, jd_text: str) -> dict[str, Any]:
    """Score Resume-to-JD fit on a 1.0–5.0 stop-loss scale with ATS keyword gaps & advice."""
    res_clean = (resume_text or "").strip()
    jd_clean = (jd_text or "").strip()
    if not res_clean or not jd_clean:
        raise ValueError("请同时提供简历内容与目标岗位 JD 文本")

    jd_terms = extract_keywords(jd_clean, max_terms=20)
    res_low = res_clean.lower()

    matched: list[str] = []
    missing: list[str] = []
    for term in jd_terms:
        if _matches_with_aliases(term, res_clean, res_low):
            matched.append(term)
        else:
            missing.append(term)

    coverage = (len(matched) / len(jd_terms)) if jd_terms else 0.5
    lines = [ln.strip() for ln in res_clean.splitlines() if ln.strip()]
    content_lines = [ln for ln in lines if not _is_resume_metadata_line(ln)]
    bullet_lines = [
        ln for ln in content_lines
        if _is_bullet_line(ln) or len(ln) > 28
    ]
    metric_hits = sum(1 for ln in content_lines if _METRIC_RE.search(ln))
    quant_ratio = min(1.0, metric_hits / max(3, min(len(bullet_lines), 10)))

    word_len = len(res_clean)
    length_bonus = 1.0 if 350 <= word_len <= 6500 else 0.55

    # Weighted 1.0 - 5.0 score
    raw_01 = 0.68 * coverage + 0.22 * quant_ratio + 0.10 * length_bonus
    fit_score = round(1.0 + 4.0 * max(0.0, min(1.0, raw_01)), 1)
    ats_pct = int(round(max(12, min(99, raw_01 * 100))))

    if fit_score >= 4.0:
        verdict = "强推冲刺"
        verdict_en = "Strong Fit — Apply Now"
        verdict_level = "strong"
    elif fit_score >= 2.8:
        verdict = "补齐缺口再投"
        verdict_en = "Tailor Gaps Before Applying"
        verdict_level = "moderate"
    else:
        verdict = "建议止损跳过"
        verdict_en = "Low Fit — Skip to Save Time"
        verdict_level = "skip"

    weak_bullets = lint_resume_bullets(res_clean)
    weak_verb_count = sum(1 for item in weak_bullets if "weak_verb" in item["issues"])

    suggestions: list[str] = []
    suggestions_en: list[str] = []
    if missing:
        top_miss = "、".join(missing[:6])
        top_miss_en = ", ".join(missing[:6])
        suggestions.append(f"优先在经历要点中自然融入缺失核心词：{top_miss}（切忌生硬堆砌）。")
        suggestions_en.append(
            f"Naturally weave missing high-priority keywords into your experience bullets: {top_miss_en} "
            "(avoid keyword stuffing)."
        )
    if metric_hits < 3:
        suggestions.append("量化成果偏少：建议至少 3 条核心经历补充数字指标（如转化率 +28%、效率提升 3x、节省 ¥50 万）。")
        suggestions_en.append(
            "Low metric density: add concrete numbers to at least 3 core bullets "
            "(e.g., +28% conversion, 3x faster delivery, $100k saved)."
        )
    if weak_verb_count > 0:
        suggestions.append(
            f"检测到 {weak_verb_count} 条经历要点存在弱动词（如负责/参与/responsible for），"
            "建议替换为强动作词（主导/重构/Led/Drove）并补充量化结果。"
        )
        suggestions_en.append(
            f"Detected {weak_verb_count} bullet(s) using weak passive verbs (e.g., responsible for / 负责 / 参与); "
            "replace them with strong action verbs (Led/Architected/Drove) and quantified results."
        )
    if word_len < 350:
        suggestions.append("简历内容偏短，建议按「场景 + 动作 + 量化结果（STAR）」展开最近 2 段核心经历。")
        suggestions_en.append(
            "Resume content is brief: expand your 2 most recent roles using the STAR format "
            "(Situation, Action, Quantified Result)."
        )
    if not suggestions:
        suggestions.append("核心关键词与量化密度均已达标！可直接导出 ATS 单栏 PDF 投递并准备前 5 题高频面试押题。")
        suggestions_en.append(
            "Strong keyword coverage and metric density! Ready to export your ATS-safe single-column PDF "
            "and prepare for high-probability interview questions."
        )

    interview_questions = [
        f"请结合过往项目，讲一次你运用「{matched[0] if matched else '核心专业能力'}」解决复杂业务难题的 STAR 案例。",
        f"本岗位强调「{missing[0] if missing else (matched[-1] if matched else '业务落地')}」，你在过往经历中有哪些可迁移经验？",
        "你简历中哪一项量化成果含金量最高？如果重做一次，你会怎么优化方案？",
    ]
    interview_questions_en = [
        f'Walk through a STAR example where you applied "{matched[0] if matched else "core domain expertise"}" to solve a complex business problem.',
        f'This role emphasizes "{missing[0] if missing else (matched[-1] if matched else "execution")}". What transferable experience prepares you to own it?',
        "Which quantified achievement on your resume carries the highest impact, and how would you improve your approach today?",
    ]

    return {
        "fit_score": fit_score,
        "ats_pct": ats_pct,
        "verdict": verdict,
        "verdict_en": verdict_en,
        "verdict_level": verdict_level,
        "jd_keyword_count": len(jd_terms),
        "matched_keywords": matched,
        "missing_keywords": missing,
        "metric_bullet_count": metric_hits,
        "weak_bullets": weak_bullets,
        "suggestions": suggestions,
        "suggestions_en": suggestions_en,
        "interview_questions": interview_questions,
        "interview_questions_en": interview_questions_en,
    }

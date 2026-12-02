"""Automated unit & HTTP integration tests for OfferForge."""

from __future__ import annotations

import http.client
import json
import re
import shutil
import struct
import subprocess
import threading
import unittest
import urllib.request
import zlib
from pathlib import Path

from offerforge.analyzer import (
    BILINGUAL_ALIASES,
    analyze_job_fit,
    extract_keywords,
    lint_resume_bullets,
)
from offerforge.license import generate_key, verify_key
from offerforge.server import create_server

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def _run_node_script(node_bin: str, script: str, check: bool = False) -> subprocess.CompletedProcess[str]:
    """Run JS probe via Node stdin to avoid Windows [WinError 206] command-line length limits."""
    return subprocess.run(
        [node_bin],
        input=script,
        encoding="utf-8",
        capture_output=True,
        text=True,
        check=check,
    )


class OfferForgeTest(unittest.TestCase):
    def test_bilingual_keyword_extraction_and_scoring(self) -> None:
        jd = "Looking for Senior Product Manager with SQL, A/B testing, LLM, Agent, Roadmap, and 数据分析 / 用户增长."
        strong_resume = (
            "Senior Product Manager with 6 years experience.\n"
            "- Owned Roadmap & LLM Agent features using SQL analytics and A/B testing, boosting retention +32%.\n"
            "- Led 数据分析 and 用户增长 initiatives delivering $240k ARR and 3x funnel conversion.\n"
            "- Collaborated across engineering and design teams to launch 5 major releases."
        )
        weak_resume = "Fresh graduate interested in general office administration and front desk support."

        res_strong = analyze_job_fit(strong_resume, jd)
        res_weak = analyze_job_fit(weak_resume, jd)

        self.assertGreaterEqual(res_strong["fit_score"], 4.0)
        self.assertEqual(res_strong["verdict_level"], "strong")
        self.assertIn("sql", [k.lower() for k in res_strong["matched_keywords"]])
        self.assertLess(res_weak["fit_score"], 2.8)
        self.assertEqual(res_weak["verdict_level"], "skip")
        self.assertTrue(len(res_weak["missing_keywords"]) >= 4)

    def test_extract_keywords_handles_empty(self) -> None:
        self.assertEqual(extract_keywords(""), [])
        with self.assertRaises(ValueError):
            analyze_job_fit("", "some jd")

    def test_extract_keywords_precision_stopwords_and_hyphen_boundaries(self) -> None:
        jd = (
            "Company Overview & Location: Remote Senior Bilingual Manager\n"
            "Responsibilities:\n"
            "- Drive go-to-market strategy and go-live launches across global markets.\n"
            "- Own A/B testing experiments and Partner with cross-functional teams.\n"
            "- Lead, Manage, Collaborate, and Deliver SQL analytics dashboards.\n"
            "Requirements & Qualifications & Benefits:\n"
            "- Python-based data pipeline experience.\n"
        )
        terms = extract_keywords(jd)
        lower_terms = [t.lower() for t in terms]

        # Must NOT mis-extract "go" from "go-to-market" / "go-live"
        self.assertNotIn("go", lower_terms)
        self.assertIn("go-to-market", lower_terms)
        # Must NOT extract JD headings or generic sentence-initial verbs
        for noise in (
            "responsibilities", "requirements", "qualifications", "overview",
            "benefits", "location", "company", "drive", "own", "partner",
            "lead", "manage", "collaborate", "deliver", "senior", "bilingual", "manager",
        ):
            self.assertNotIn(noise, lower_terms)
        # Must NOT duplicate sub-token "A/B" when "a/b testing" is extracted
        self.assertIn("a/b testing", lower_terms)
        self.assertNotIn("a/b", lower_terms)
        # Must STILL extract "python" from "Python-based"
        self.assertIn("python", lower_terms)

        # Standalone "Go", "C++", "Next.js", "CI/CD", "Python-based" must all match
        tech_jd = "Tech stack: Go, C++, Next.js, CI/CD, and Python-based backend services."
        tech_lower = [t.lower() for t in extract_keywords(tech_jd)]
        for expected in ("go", "c++", "next.js", "ci/cd", "python"):
            self.assertIn(expected, tech_lower)

    def test_bilingual_alias_cross_language_matching(self) -> None:
        self.assertIn("retention", BILINGUAL_ALIASES)
        self.assertIn("llm", BILINGUAL_ALIASES)

        en_jd = (
            "Responsibilities:\n"
            "- Drive retention, funnel optimization, and growth experiments.\n"
            "- Partner with stakeholder teams on product management, LLM, and pricing.\n"
        )
        zh_resume = (
            "资深产品经理，具备 6 年互联网产品管理与增长经验。\n"
            "- 主导用户留存体系重构，通过核心漏斗诊断将转化率提升 34%，次月留存提升 18%。\n"
            "- 统筹用户增长与商业化定价策略落地，实现年度新增营收 ¥320 万，ROI 提升 2.5x。\n"
            "- 推动大模型能力接入核心业务流程，跨部门协作研发与运营团队在 3 个月内完成上线。"
        )
        res = analyze_job_fit(zh_resume, en_jd)
        matched_lower = [k.lower() for k in res["matched_keywords"]]
        for expected in ("retention", "funnel", "growth", "stakeholder", "product management", "llm", "pricing"):
            self.assertIn(expected, matched_lower)
        self.assertGreaterEqual(res["fit_score"], 4.0)
        self.assertEqual(res["verdict_level"], "strong")

        # Reverse direction: English resume matching Chinese JD
        zh_jd = "招聘后端与AI专家：熟悉大模型、提示词、微服务、性能优化、项目管理与数据分析。"
        en_resume = (
            "Staff Engineer with 7 years building scalable backend systems.\n"
            "- Architected LLM and prompt engineering workflows improving task accuracy by 41%.\n"
            "- Led microservices migration and performance optimization cutting p99 latency by 55%.\n"
            "- Directed project management and data analysis initiatives saving $180k annually."
        )
        res_rev = analyze_job_fit(en_resume, zh_jd)
        for expected_zh in ("大模型", "提示词", "微服务", "性能优化", "项目管理", "数据分析"):
            self.assertIn(expected_zh, res_rev["matched_keywords"])
        self.assertGreaterEqual(res_rev["fit_score"], 4.0)

    def test_lint_resume_bullets_and_analyze_job_fit_integration(self) -> None:
        resume_with_weak = (
            "- 负责日常需求跟进和跨部门沟通协调\n"
            "- 参与后台管理系统开发与文档整理\n"
            "- Responsible for maintaining weekly analytics reports for operations\n"
            "- 主导用户增长漏斗重构，推动次日留存提升 32%，带来 ¥200 万新增营收\n"
            "- Architected Go microservices reducing p99 latency by 45% across 3x traffic\n"
        )
        findings = lint_resume_bullets(resume_with_weak)
        self.assertEqual(len(findings), 3)
        self.assertLessEqual(len(findings), 5)

        flagged_lines = [item["line"] for item in findings]
        self.assertTrue(any("负责" in ln for ln in flagged_lines))
        self.assertTrue(any("参与" in ln for ln in flagged_lines))
        self.assertTrue(any("Responsible for" in ln for ln in flagged_lines))
        # Strong STAR bullets with metrics must pass cleanly
        self.assertFalse(any("主导用户增长漏斗重构" in ln for ln in flagged_lines))
        self.assertFalse(any("Architected Go microservices" in ln for ln in flagged_lines))

        for item in findings:
            self.assertIn("weak_verb", item["issues"])
            self.assertIn("missing_metric", item["issues"])
            self.assertTrue(item["hint"])
            self.assertTrue(item["hint_en"])
            self.assertRegex(item["hint_en"], r"[A-Za-z]{4,}")

        # Empty input returns empty list
        self.assertEqual(lint_resume_bullets(""), [])

        # Verify max 5 cap on noisy resume
        many_weak = "\n".join(f"- 负责第 {i} 项日常事务跟进与配合" for i in range(1, 9))
        self.assertEqual(len(lint_resume_bullets(many_weak)), 5)

        # Verify analyze_job_fit returns weak_bullets + weak-verb suggestion + English outputs + backward-compat fields
        result = analyze_job_fit(resume_with_weak, "Hiring Go backend engineer for microservices and growth.")
        self.assertIn("weak_bullets", result)
        self.assertEqual(len(result["weak_bullets"]), 3)
        self.assertTrue(
            any("弱动词" in s for s in result["suggestions"]),
            f"Expected weak verb suggestion in {result['suggestions']}",
        )
        self.assertTrue(result["suggestions_en"])
        self.assertTrue(
            any("weak passive verbs" in s.lower() for s in result["suggestions_en"]),
            f"Expected English weak verb suggestion in {result['suggestions_en']}",
        )
        self.assertEqual(len(result["interview_questions_en"]), 3)
        for q in result["interview_questions_en"]:
            self.assertRegex(q, r"[A-Za-z]{4,}")
        for legacy_key in (
            "fit_score", "ats_pct", "verdict", "verdict_en", "verdict_level",
            "jd_keyword_count", "matched_keywords", "missing_keywords",
            "metric_bullet_count", "suggestions", "suggestions_en",
            "interview_questions", "interview_questions_en",
        ):
            self.assertIn(legacy_key, result)

    def test_backend_english_outputs_across_all_lint_and_fit_branches(self) -> None:
        # Weak verb WITH metric + bullet missing metric only
        mixed_resume = (
            "- 负责核心转化漏斗优化，推动次月留存提升 22%\n"
            "- Worked on SQL analytics pipeline improving query latency by 40%\n"
            "- Built internal dashboard for weekly executive review across product teams\n"
        )
        findings = lint_resume_bullets(mixed_resume)
        self.assertEqual(len(findings), 3)
        for item in findings:
            self.assertIn("hint", item)
            self.assertIn("hint_en", item)
            self.assertTrue(item["hint_en"].strip())
            self.assertRegex(item["hint_en"], r"[A-Za-z]{4,}")

        # Strong resume with all keywords matched and >= 3 metrics -> positive English advice
        strong_resume = (
            "Senior Software Engineer with 8 years of production experience building high-throughput systems.\n"
            "- Architected Python and SQL microservices handling 120k+ requests per minute with 99.99% uptime.\n"
            "- Led Docker and Kubernetes migration cutting infrastructure spend by $240k annually and latency by 42%.\n"
            "- Delivered automated CI/CD pipelines accelerating release velocity by 3x across 18 engineering squads.\n"
            "- Designed observability platform reducing incident recovery time by 65% over 4 quarters.\n"
        )
        res = analyze_job_fit(strong_resume, "Hiring Python SQL Docker Kubernetes CI/CD microservices engineer.")
        self.assertEqual(res["missing_keywords"], [])
        self.assertTrue(res["suggestions_en"])
        self.assertIn("ATS-safe single-column PDF", res["suggestions_en"][0])
        self.assertEqual(len(res["interview_questions_en"]), 3)

    def test_frontend_offline_analyzer_parity_and_i18n_pairs(self) -> None:
        app_js_path = WEB_DIR / "app.js"
        text = app_js_path.read_text(encoding="utf-8")

        # Static checks for bilingual aliases, hyphen boundary, weak bullets lint & rendering
        self.assertIn("BILINGUAL_ALIASES", text)
        self.assertIn("function lintResumeBullets(", text)
        self.assertIn("weak_bullets", text)
        self.assertIn("a-z0-9-", text)
        self.assertIn("setAnalysisCardsVisible", text)

        # Run real behavioral checks in Node or macOS JSC when available
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + text
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();
const sampleRes = core.analyzeOffline(core.SAMPLE_RESUME, core.SAMPLE_JD);
const standaloneGo = core.analyzeOffline(
  "- Architected Go microservices cutting p99 latency by 45% across 3x traffic.",
  "Hiring backend engineer with Go, go-to-market, and microservices experience."
);
const weakCheck = core.analyzeOffline(
  "- 负责日常需求跟进和跨部门沟通协调\\n- Responsible for weekly status reports",
  "Hiring Product Manager with retention, funnel, and pricing."
);
const out = {
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  zhOnly: zhKeys.filter(k => !enKeys.includes(k)),
  enOnly: enKeys.filter(k => !zhKeys.includes(k)),
  sampleMatched: sampleRes.matched_keywords,
  sampleMissing: sampleRes.missing_keywords,
  sampleWeakBullets: sampleRes.weak_bullets,
  sampleSuggestionsEn: sampleRes.suggestions_en,
  sampleInterviewEn: sampleRes.interview_questions_en,
  standaloneGoMatched: standaloneGo.matched_keywords,
  standaloneGoMissing: standaloneGo.missing_keywords,
  weakCheckBullets: weakCheck.weak_bullets,
  weakCheckSuggestionsEn: weakCheck.suggestions_en
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        if proc is not None:
            self.assertEqual(proc.returncode, 0, f"JS behavioral probe failed:\n{proc.stderr}")
            data = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertTrue(
                data["i18nEqual"],
                f"I18N zh/en key mismatch: zhOnly={data['zhOnly']} enOnly={data['enOnly']}",
            )

            # SAMPLE_JD contains "go-to-market" -> must NOT mis-extract "go"
            all_sample_terms = [k.lower() for k in data["sampleMatched"] + data["sampleMissing"]]
            self.assertNotIn("go", all_sample_terms)
            self.assertIn("go-to-market", all_sample_terms)

            # Cross-language synonyms in SAMPLE_RESUME must match English terms in SAMPLE_JD
            sample_matched_lower = [k.lower() for k in data["sampleMatched"]]
            for expected in ("retention", "funnel", "pricing", "stakeholder", "sql analytics", "growth"):
                self.assertIn(expected, sample_matched_lower)

            # Standalone "Go" must still match
            self.assertIn("go", [k.lower() for k in data["standaloneGoMatched"]])
            self.assertIn("go-to-market", [k.lower() for k in data["standaloneGoMissing"]])

            # Offline lintResumeBullets & English suggestions/interview outputs
            self.assertTrue(len(data["sampleWeakBullets"]) >= 1)
            self.assertEqual(len(data["weakCheckBullets"]), 2)
            for item in data["weakCheckBullets"]:
                self.assertIn("weak_verb", item["issues"])
                self.assertIn("missing_metric", item["issues"])
                self.assertTrue(item["hint"])
                self.assertTrue(item["hint_en"])
            self.assertTrue(data["sampleSuggestionsEn"])
            self.assertEqual(len(data["sampleInterviewEn"]), 3)
            self.assertTrue(any("weak passive verbs" in s.lower() for s in data["weakCheckSuggestionsEn"]))

    def test_star_rewrite_studio_html_i18n_and_offline_logic(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. HTML structure: inside #resultSection, has no-print, zero http(s):// links
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)
        res_idx = html.index('id="resultSection"')
        star_idx = html.index('id="starStudioCard"')
        ats_idx = html.index('id="atsPreview"')
        self.assertLess(res_idx, star_idx)
        self.assertLess(star_idx, ats_idx)
        self.assertRegex(html, r'<article[^>]*id="starStudioCard"[^>]*class="[^"]*\bno-print\b[^"]*"')

        for required_id in (
            'id="btnStarOffline"',
            'id="btnStarByok"',
            'id="btnToggleByokConfig"',
            'id="byokConfigPanel"',
            'id="byokProvider"',
            'id="byokBaseUrl"',
            'id="byokModel"',
            'id="byokApiKey"',
            'id="starScoreDelta"',
            'id="starRewriteList"',
        ):
            self.assertIn(required_id, html)
        for provider in ('value="deepseek"', 'value="openai"', 'value="gemini"', 'value="ollama"'):
            self.assertIn(provider, html)
        self.assertRegex(html, r'<input[^>]*id="byokApiKey"[^>]*type="password"')

        # 2. All STAR-related data-i18n keys exist in both zh and en blocks
        star_keys = [
            "starHeading", "starBadgeOffline", "btnStarOffline", "btnStarByok",
            "btnByokConfig", "byokPrivacyNote", "byokProviderLabel", "byokBaseUrlLabel",
            "byokBaseUrlPlaceholder", "byokModelLabel", "byokModelPlaceholder",
            "byokApiKeyLabel", "byokApiKeyPlaceholder", "starEmptyHint",
        ]
        for key in star_keys:
            self.assertIn(f'"{key}"', html)
            matches = re.findall(rf"\b{re.escape(key)}\s*:", app_js)
            self.assertGreaterEqual(len(matches), 2, f"Missing zh/en pair for STAR i18n key: {key}")

        # 3. BYOK storage keys & endpoint handling present in app.js
        for storage_key in (
            "offerforge_byok_provider",
            "offerforge_byok_base_url",
            "offerforge_byok_model",
            "offerforge_byok_api_key",
            "/chat/completions",
        ):
            self.assertIn(storage_key, app_js)

        # 4. Behavioral verification in Node or macOS JSC when available
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhResume = [
  "张三 | 产品经理",
  "- 负责日常需求跟进和跨部门沟通协调",
  "- 参与后台管理系统功能迭代与上线",
  "- 协助运营团队策划季度拉新活动",
  "- 配合研发排查线上偶发性能问题"
].join("\\n");
const zhRewrites = core.generateOfflineStarRewrites(zhResume, ["LLM", "OKR", "A/B testing"], "zh");

const enResume = [
  "Alex | Product Manager",
  "- Responsible for maintaining weekly analytics dashboards for stakeholders",
  "- Worked on onboarding flow redesign with engineering team"
].join("\\n");
const enRewrites = core.generateOfflineStarRewrites(enResume, ["retention", "LLM", "pricing"], "en");

const emptyRewrites = core.generateOfflineStarRewrites("", ["LLM"], "zh");
const appliedReplace = core.applyRewriteToResume(
  zhResume,
  "- 负责日常需求跟进和跨部门沟通协调",
  "- 主导日常需求跟进，推动核心效率提升 30%"
);
const appliedAppend = core.applyRewriteToResume(
  zhResume,
  "- 不存在的原句",
  "- 新增 STAR 经历要点，推动转化率提升 20%"
);
const parsedFence = core.parseByokRewriteResponse(
  '```json\\n[{"original":"- old","rewritten":"- new STAR","addedKeywords":["LLM"]}]\\n```'
);
const parsedBad = core.parseByokRewriteResponse("not valid json at all");

const out = {
  zhCount: zhRewrites.length,
  zhFirst: zhRewrites[0],
  enCount: enRewrites.length,
  enFirst: enRewrites[0],
  emptyCount: emptyRewrites.length,
  appliedReplaceHasNew: appliedReplace.includes("主导日常需求跟进，推动核心效率提升 30%"),
  appliedReplaceRemovedOld: !appliedReplace.includes("负责日常需求跟进和跨部门沟通协调"),
  appliedAppendEndsWithNew: appliedAppend.trim().endsWith("- 新增 STAR 经历要点，推动转化率提升 20%"),
  urlNorm1: core.normalizeChatCompletionsUrl("https://api.deepseek.com/v1/"),
  urlNorm2: core.normalizeChatCompletionsUrl("https://api.openai.com/v1/chat/completions"),
  parsedFenceLen: parsedFence.length,
  parsedFenceMode: parsedFence[0] ? parsedFence[0].mode : "",
  parsedBadLen: parsedBad.length,
  providers: Object.keys(core.BYOK_PROVIDERS).sort()
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        if proc is not None:
            self.assertEqual(proc.returncode, 0, f"STAR JS behavioral probe failed:\n{proc.stderr}")
            data = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertEqual(data["zhCount"], 3)
            self.assertNotIn("负责", data["zhFirst"]["rewritten"])
            self.assertIn("主导", data["zhFirst"]["rewritten"])
            self.assertIn("[X%]", data["zhFirst"]["rewritten"])
            self.assertTrue(len(data["zhFirst"]["addedKeywords"]) >= 1)

            self.assertEqual(data["enCount"], 2)
            self.assertNotIn("Responsible for", data["enFirst"]["rewritten"])
            self.assertIn("Owned", data["enFirst"]["rewritten"])
            self.assertIn("[X%]", data["enFirst"]["rewritten"])
            self.assertTrue(len(data["enFirst"]["addedKeywords"]) >= 1)

            self.assertEqual(data["emptyCount"], 0)
            self.assertTrue(data["appliedReplaceHasNew"])
            self.assertTrue(data["appliedReplaceRemovedOld"])
            self.assertTrue(data["appliedAppendEndsWithNew"])
            self.assertEqual(data["urlNorm1"], "https://api.deepseek.com/v1/chat/completions")
            self.assertEqual(data["urlNorm2"], "https://api.openai.com/v1/chat/completions")
            self.assertEqual(data["parsedFenceLen"], 1)
            self.assertEqual(data["parsedFenceMode"], "byok")
            self.assertEqual(data["parsedBadLen"], 0)
            self.assertEqual(data["providers"], ["deepseek", "gemini", "ollama", "openai"])

    def test_job_tracker_html_i18n_crud_and_csv_security(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. HTML zero external links & tracker structure
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)
        res_idx = html.index('id="resultSection"')
        save_btn_idx = html.index('id="btnSaveToTracker"')
        tracker_idx = html.index('id="trackerSection"')
        self.assertLess(res_idx, save_btn_idx)
        self.assertLess(save_btn_idx, tracker_idx)

        self.assertRegex(html, r'<button[^>]*class="[^"]*\bno-print\b[^"]*"[^>]*id="btnSaveToTracker"')
        self.assertRegex(html, r'<section[^>]*id="trackerSection"[^>]*class="[^"]*\bcard\b[^"]*\bno-print\b[^"]*"')
        for required_id in (
            'id="btnSaveToTracker"',
            'id="trackerSection"',
            'id="trackerCountBadge"',
            'id="btnExportTrackerCsv"',
            'id="trackerFilterBar"',
            'id="trackerList"',
        ):
            self.assertIn(required_id, html)
        for status_filter in ("all", "saved", "applied", "interview", "offer", "skipped"):
            self.assertIn(f'data-tracker-filter="{status_filter}"', html)

        # 2. Storage key & bilingual i18n pairs
        self.assertIn("offerforge_tracker_items", app_js)
        tracker_i18n_keys = [
            "btnSaveToTracker", "trackerHeading", "trackerCountBadge",
            "btnExportTrackerCsv", "trackerFilterAll", "trackerStatusSaved",
            "trackerStatusApplied", "trackerStatusInterview", "trackerStatusOffer",
            "trackerStatusSkipped", "trackerUntitledRole", "trackerEmptyAll",
            "trackerEmptyFilter", "trackerMissingBadge", "trackerStatusLabel",
            "trackerNotePlaceholder", "btnTrackerDelete", "toastTrackerNeedAnalysis",
            "toastTrackerSaved", "toastTrackerStatusUpdated", "toastTrackerDeleted",
            "toastTrackerExportEmpty", "toastTrackerExported", "csvColRole",
            "csvColStatus", "csvColFitScore", "csvColAtsPct", "csvColVerdict",
            "csvColMissingCount", "csvColNote", "csvColCreatedAt",
        ]
        for key in tracker_i18n_keys:
            matches = re.findall(rf"\b{re.escape(key)}\s*:", app_js)
            self.assertGreaterEqual(len(matches), 2, f"Missing zh/en pair for tracker i18n key: {key}")

        # 3. Node / macOS JSC behavioral verification
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();

const titleEn = core.extractRoleTitleFromJd(core.SAMPLE_JD);
const titleZh = core.extractRoleTitleFromJd("职位：高级后端工程师（Go / 微服务）\\n岗位职责：...");
const titleMd = core.extractRoleTitleFromJd("## Role: Staff Frontend Architect\\nDetails");
const titleEmpty = core.extractRoleTitleFromJd("   \\n  ");

const sampleRes = core.analyzeOffline(core.SAMPLE_RESUME, core.SAMPLE_JD);
const rec1 = core.createTrackerRecord(core.SAMPLE_JD, sampleRes, "saved");
const rec2 = core.createTrackerRecord("职位：AI 产品总监\\n负责大模型落地", {
  fit_score: 4.5,
  ats_pct: 91,
  verdict_level: "strong",
  missing_keywords: ["OKR"]
}, "interview");

let items = core.upsertTrackerItem([], rec1);
items = core.upsertTrackerItem(items, rec2);
items = core.updateTrackerItem(items, rec1.id, { status: "applied", note: 'Referral from "Alice", L6\\nNext week' });
const appliedOnly = core.filterTrackerItems(items, "applied");
const serialized = JSON.parse(JSON.stringify(items));
const afterDelete = core.deleteTrackerItem(serialized, rec2.id);

const dangerRecords = [
  {
    id: "d1",
    roleTitle: '=HYPERLINK("http://evil.example","Click")',
    status: "saved",
    fit_score: 3.8,
    ats_pct: 76,
    verdict_level: "moderate",
    missing_count: 2,
    note: '+SUM(A1:A2), "quoted"\\nline2',
    created_at: "2026-11-30T10:00:00.000Z"
  },
  {
    id: "d2",
    roleTitle: "-2+3*cmd|' /C calc'!A0",
    status: "skipped",
    fit_score: 2.1,
    ats_pct: 40,
    verdict_level: "skip",
    missing_count: 5,
    note: "@SUM(1+1)",
    created_at: "2026-11-30T11:00:00.000Z"
  }
];
const csvZh = core.formatTrackerCsv(dangerRecords, "zh");
const csvEn = core.formatTrackerCsv(dangerRecords, "en");

const out = {
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  storageKey: core.TRACKER_STORAGE_KEY,
  titleEn,
  titleZh,
  titleMd,
  titleEmpty,
  rec1: {
    roleTitle: rec1.roleTitle,
    status: rec1.status,
    fit_score: rec1.fit_score,
    ats_pct: rec1.ats_pct,
    verdict_level: rec1.verdict_level,
    missing_count: rec1.missing_count,
    hasCreatedAt: Boolean(rec1.created_at)
  },
  totalAfterUpsert: items.length,
  appliedCount: appliedOnly.length,
  appliedNote: appliedOnly[0] ? appliedOnly[0].note : "",
  afterDeleteCount: afterDelete.length,
  csvStartsWithBom: csvZh.startsWith("\\uFEFF"),
  csvZh,
  csvEn
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        if proc is not None:
            self.assertEqual(proc.returncode, 0, f"Tracker JS behavioral probe failed:\n{proc.stderr}")
            data = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertTrue(data["i18nEqual"])
            self.assertEqual(data["storageKey"], "offerforge_tracker_items")
            self.assertEqual(data["titleEn"], "Senior Product Manager — AI SaaS & Growth (Bilingual)")
            self.assertEqual(data["titleZh"], "高级后端工程师（Go / 微服务）")
            self.assertEqual(data["titleMd"], "Staff Frontend Architect")
            self.assertEqual(data["titleEmpty"], "")

            self.assertEqual(data["rec1"]["status"], "saved")
            self.assertGreater(data["rec1"]["fit_score"], 0)
            self.assertGreater(data["rec1"]["ats_pct"], 0)
            self.assertIn(data["rec1"]["verdict_level"], ("strong", "moderate", "skip"))
            self.assertTrue(data["rec1"]["hasCreatedAt"])

            self.assertEqual(data["totalAfterUpsert"], 2)
            self.assertEqual(data["appliedCount"], 1)
            self.assertIn('"Alice"', data["appliedNote"])
            self.assertEqual(data["afterDeleteCount"], 1)

            # CSV UTF-8 BOM, RFC-4180 quoting, and formula injection neutralization
            self.assertTrue(data["csvStartsWithBom"])
            csv_zh = data["csvZh"]
            csv_en = data["csvEn"]
            self.assertIn("\r\n", csv_zh)
            self.assertIn("\"'=HYPERLINK(\"\"http://evil.example\"\",\"\"Click\"\")\"", csv_zh)
            self.assertIn("\"'+SUM(A1:A2), \"\"quoted\"\"\nline2\"", csv_zh)
            self.assertIn("'-2+3*cmd|' /C calc'!A0", csv_zh)
            self.assertIn("'@SUM(1+1)", csv_zh)
            self.assertIn("Role Title,Status,Fit Score", csv_en)

    def test_offline_license_generation_and_tamper_detection(self) -> None:
        key = generate_key("PRO")
        ok, tier = verify_key(key)
        self.assertTrue(ok)
        self.assertEqual(tier, "PRO")

        # Tamper last hex char -> must fail
        tampered = key[:-1] + ("0" if key[-1] != "0" else "1")
        ok2, _ = verify_key(tampered)
        self.assertFalse(ok2)

    def test_static_web_zero_cdn_and_print_stylesheet(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)
        self.assertIn("@media print", css)

    def test_bilingual_ui_toggle_and_i18n_dictionary(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # HTML toggle button, i18n attributes, and zero external links
        self.assertIn('id="btnLangToggle"', html)
        self.assertIn("data-i18n=", html)
        self.assertIn("data-i18n-placeholder=", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)

        # App JS persistence, English verdict, English sample, and bilingual dictionary
        self.assertIn("offerforge_lang", app_js)
        self.assertIn("verdict_en", app_js)
        self.assertIn("SAMPLE_RESUME_EN", app_js)
        self.assertIn("SAMPLE_JD_EN", app_js)
        self.assertIn("const I18N = {", app_js)
        self.assertRegex(app_js, r"\bzh\s*:\s*\{")
        self.assertRegex(app_js, r"\ben\s*:\s*\{")

        # Verify every data-i18n / data-i18n-placeholder key in HTML appears in both zh and en blocks
        i18n_keys = set(re.findall(r'data-i18n(?:-placeholder)?="([^"]+)"', html))
        self.assertGreaterEqual(len(i18n_keys), 15)
        for key in i18n_keys:
            matches = re.findall(rf"\b{re.escape(key)}\s*:", app_js)
            self.assertGreaterEqual(
                len(matches),
                2,
                f"Expected bilingual key '{key}' to be defined in both zh and en dictionaries",
            )

    def test_frontend_app_js_integrity_and_syntax(self) -> None:
        app_js_path = WEB_DIR / "app.js"
        raw = app_js_path.read_bytes()

        # 1. No illegal control bytes (byte < 32 except \t, \n, \r, or byte == 127)
        bad_bytes = [
            (idx, b)
            for idx, b in enumerate(raw)
            if (b < 32 and b not in (9, 10, 13)) or b == 127
        ]
        self.assertEqual(bad_bytes, [], f"Found illegal control bytes in web/app.js: {bad_bytes[:5]}")

        text = raw.decode("utf-8")

        # 2. Static checks for broken regex character-class escape & multiline regex literal
        self.assertNotIn(r"[\]\]", text, "Broken character-class escape found in web/app.js")
        self.assertNotRegex(text, r"\.split\(/\r?\n", "Multiline regex literal found in web/app.js")
        self.assertIn(r"/[^\u0000-\u007f]/", text)
        self.assertIn(r"resClean.split(/\r?\n+/)", text)

        # 3. Real JS engine syntax check if node or macOS jsc is available
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        if node_bin:
            proc = subprocess.run(
                [node_bin, "--check", str(app_js_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"node --check failed:\n{proc.stderr}")
        elif Path(jsc_bin).exists():
            proc = subprocess.run(
                [jsc_bin, "-e", f"new Function(read({json.dumps(str(app_js_path))}));"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"jsc syntax check failed:\n{proc.stderr}")

    def test_local_http_server_serves_web_and_analyze_api(self) -> None:
        srv = create_server("127.0.0.1", 0)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            base = f"http://127.0.0.1:{port}"
            with urllib.request.urlopen(f"{base}/", timeout=5) as r:
                self.assertEqual(r.status, 200)
                self.assertIn("OfferForge", r.read().decode("utf-8"))

            req = urllib.request.Request(
                f"{base}/api/analyze",
                data=json.dumps({
                    "resume": "Python & SQL engineer improved latency by 45% across 3 microservices with Docker.",
                    "jd": "Hiring Python SQL Docker engineer for backend microservices.",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as r:
                data = json.loads(r.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertGreaterEqual(data["result"]["fit_score"], 3.5)

            key = generate_key("MAX")
            vreq = urllib.request.Request(
                f"{base}/api/verify-license",
                data=json.dumps({"key": key}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(vreq, timeout=5) as r:
                vdata = json.loads(r.read().decode("utf-8"))
                self.assertTrue(vdata["ok"])
                self.assertEqual(vdata["tier"], "MAX")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_local_http_server_security_head_and_error_boundaries(self) -> None:
        srv = create_server("127.0.0.1", 0)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            def request(method: str, path: str, body: bytes | None = None) -> tuple[int, dict[str, str], bytes]:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                try:
                    headers = {}
                    if body is not None:
                        headers["Content-Type"] = "application/json"
                    conn.request(method, path, body=body, headers=headers)
                    resp = conn.getresponse()
                    return resp.status, dict(resp.getheaders()), resp.read()
                finally:
                    conn.close()

            # 1. Path traversal & null-byte rejection
            for bad_path in ("/../offerforge/license.py", "/%2e%2e/README.md", "/%00index.html"):
                status, _, _ = request("GET", bad_path)
                self.assertIn(status, (400, 404), f"Expected 400/404 for {bad_path}, got {status}")

            # 2. HEAD / returns 200 with headers and empty body
            status, headers, raw = request("HEAD", "/")
            self.assertEqual(status, 200)
            self.assertEqual(raw, b"")
            self.assertIn("text/html", headers.get("Content-Type", ""))
            self.assertGreater(int(headers.get("Content-Length", "0")), 0)

            # 3. POST /api/analyze with non-object JSON, invalid JSON, and empty fields -> 400 JSON
            for payload in (b"[]", b"null", b"123"):
                status, _, raw = request("POST", "/api/analyze", payload)
                self.assertEqual(status, 400)
                data = json.loads(raw.decode("utf-8"))
                self.assertFalse(data["ok"])
                self.assertEqual(data["error"], "JSON body must be an object")

            status, _, raw = request("POST", "/api/analyze", b"{invalid-json")
            self.assertEqual(status, 400)
            self.assertFalse(json.loads(raw.decode("utf-8"))["ok"])

            status, _, raw = request("POST", "/api/analyze", json.dumps({"resume": "", "jd": ""}).encode("utf-8"))
            self.assertEqual(status, 400)
            self.assertFalse(json.loads(raw.decode("utf-8"))["ok"])

            # 4. POST /api/verify-license with non-object JSON and invalid key -> 400 JSON
            for payload in (b"[]", b"null"):
                status, _, raw = request("POST", "/api/verify-license", payload)
                self.assertEqual(status, 400)
                data = json.loads(raw.decode("utf-8"))
                self.assertFalse(data["ok"])
                self.assertEqual(data["error"], "JSON body must be an object")

            status, _, raw = request("POST", "/api/verify-license", json.dumps({"key": "INVALID-KEY"}).encode("utf-8"))
            self.assertEqual(status, 400)
            vdata = json.loads(raw.decode("utf-8"))
            self.assertFalse(vdata["ok"])
            self.assertTrue(vdata["error"])

            # 5. Unknown API path -> 404 JSON
            status, _, raw = request("POST", "/api/unknown", json.dumps({}).encode("utf-8"))
            self.assertEqual(status, 404)
            udata = json.loads(raw.decode("utf-8"))
            self.assertFalse(udata["ok"])
            self.assertEqual(udata["error"], "Not Found")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_metric_regex_boundaries_and_star_idempotency_and_cache(self) -> None:
        from offerforge.analyzer import _METRIC_RE

        false_positive_cases = [
            "2022 May - 2024 Mar Product Manager",
            "Managed 10 members across engineering and design",
            "Presented at 2023 Keynote conference",
        ]
        true_positive_cases = [
            "Increased conversion by 32%",
            "Improved throughput by 2.4x",
            "Scaled to 100k+ monthly active users",
            "Generated $240k in annual recurring revenue",
            "实现 ¥320 万年度新增营收",
            "在 3 个月内完成核心重构",
            "将发布耗时缩短至 5 小时",
        ]

        # 1. Python backend regex & analyze_fit verification
        for line in false_positive_cases:
            self.assertIsNone(_METRIC_RE.search(line), f"Python _METRIC_RE falsely matched: {line}")
        for line in true_positive_cases:
            self.assertIsNotNone(_METRIC_RE.search(line), f"Python _METRIC_RE missed valid metric: {line}")

        py_fp_res = analyze_job_fit("\n".join(false_positive_cases), "Hiring Product Manager")
        py_tp_res = analyze_job_fit("\n".join(true_positive_cases), "Hiring Product Manager")
        self.assertEqual(py_fp_res["metric_bullet_count"], 0)
        self.assertEqual(py_tp_res["metric_bullet_count"], len(true_positive_cases))

        # 2. Frontend web/app.js static cache-guard & i18n checks
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("btnStarApplied", app_js)
        self.assertIn("lastAnalysis.resumeText === r && lastAnalysis.jdText === j", app_js)
        self.assertGreaterEqual(
            app_js.count("lastAnalysis.resumeText === r && lastAnalysis.jdText === j"),
            2,
            "Both runOfflineStar and btnStarByok must validate resumeText and jdText before reusing cache",
        )

        # 3. Node / macOS JSC behavioral verification for JS METRIC_RE & applyRewriteToResume idempotency
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + f"""
const core = globalThis.__OFFERFORGE_TEST__;
const fpLines = {json.dumps(false_positive_cases)};
const tpLines = {json.dumps(true_positive_cases)};
const jsFpRes = core.analyzeOffline(fpLines.join("\\n"), "Hiring Product Manager");
const jsTpRes = core.analyzeOffline(tpLines.join("\\n"), "Hiring Product Manager");

const baseResume = "Summary\\n- Responsible for backend API maintenance\\n- Led team";
const origLine = "- Responsible for backend API maintenance";
const rewLine = "- Architected backend API platform, cutting p99 latency by 40%";
const appliedOnce = core.applyRewriteToResume(baseResume, origLine, rewLine);
const appliedTwice = core.applyRewriteToResume(appliedOnce, origLine, rewLine);
const appliedWithSpaces = core.applyRewriteToResume(appliedOnce, origLine, "  " + rewLine + "  ");

const subOrig = "Responsible for backend API maintenance";
const subRew = "Architected backend API platform, cutting p99 latency by 40%";
const subOnce = core.applyRewriteToResume(baseResume, subOrig, subRew);
const subTwice = core.applyRewriteToResume(subOnce, subOrig, subRew);

const out = {{
  jsFpMetricLines: jsFpRes.metric_bullet_count,
  jsTpMetricLines: jsTpRes.metric_bullet_count,
  appliedOnce,
  appliedTwice,
  appliedWithSpaces,
  idempotent: appliedOnce === appliedTwice && appliedOnce === appliedWithSpaces,
  subIdempotent: subOnce === subTwice && subTwice.includes("- " + subRew) && subTwice.split("\\n").length === baseResume.split("\\n").length,
  rewCount: appliedTwice.split("\\n").filter(l => l.trim() === rewLine).length,
  zhAppliedLabel: core.I18N.zh.btnStarApplied,
  enAppliedLabel: core.I18N.en.btnStarApplied,
}};
if (typeof console !== "undefined" && console.log) {{
  console.log(JSON.stringify(out));
}} else if (typeof print === "function") {{
  print(JSON.stringify(out));
}}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        if proc is not None:
            self.assertEqual(proc.returncode, 0, f"JS regression probe failed:\n{proc.stderr}")
            data = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertEqual(data["jsFpMetricLines"], py_fp_res["metric_bullet_count"])
            self.assertEqual(data["jsTpMetricLines"], py_tp_res["metric_bullet_count"])
            self.assertTrue(data["idempotent"])
            self.assertTrue(data["subIdempotent"])
            self.assertEqual(data["rewCount"], 1)
            self.assertEqual(data["zhAppliedLabel"], "已应用")
            self.assertEqual(data["enAppliedLabel"], "Applied")

    def test_interview_flashcard_studio_html_i18n_and_behavior(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. HTML structure: zero external links, no-print, preserved block order & required controls
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)

        res_idx = html.index('id="resultSection"')
        interview_card_idx = html.index('id="interviewCard"')
        interview_list_idx = html.index('id="interviewList"')
        star_idx = html.index('id="starStudioCard"')
        self.assertLess(res_idx, interview_card_idx)
        self.assertLess(interview_card_idx, interview_list_idx)
        self.assertLess(interview_list_idx, star_idx)

        self.assertRegex(html, r'<article[^>]*id="interviewCard"[^>]*class="[^"]*\bno-print\b[^"]*"')
        for required_attr in (
            'id="interviewProgressBadge"',
            'id="btnToggleAllFlashcards"',
            'id="interviewList"',
            'data-i18n="interviewHeading"',
            'data-i18n="interviewProgressInit"',
            'data-i18n="btnExpandAllFlashcards"',
        ):
            self.assertIn(required_attr, html)

        # 2. Bilingual i18n keys symmetry in app.js
        flashcard_keys = [
            "interviewQ4", "interviewQ5",
            "interviewFallbackTradeoff", "interviewFallbackCollab", "interviewFallbackMetric",
            "interviewProgressInit", "interviewProgressBadge",
            "btnExpandAllFlashcards", "btnCollapseAllFlashcards",
            "btnShowStarScaffold", "btnHideStarScaffold",
            "btnFlashcardMarkPracticed", "btnFlashcardPracticed",
            "btnCopyFlashcardOutline", "toastFlashcardCopied", "toastFlashcardCopyFail",
            "fcCatBehavioral", "fcCatGapBridge", "fcCatMetrics", "fcCatTradeoff", "fcCatCollab",
            "starLabelS", "starLabelT", "starLabelA", "starLabelR",
            "fcCoreS", "fcCoreT", "fcCoreA", "fcCoreR",
            "fcGapS", "fcGapT", "fcGapA", "fcGapR",
            "fcMetricS", "fcMetricT", "fcMetricA", "fcMetricR",
            "fcTradeoffS", "fcTradeoffT", "fcTradeoffA", "fcTradeoffR",
            "fcCollabS", "fcCollabT", "fcCollabA", "fcCollabR",
        ]
        for key in flashcard_keys:
            matches = re.findall(rf"\b{re.escape(key)}\s*:", app_js)
            self.assertGreaterEqual(len(matches), 2, f"Missing zh/en pair for flashcard i18n key: {key}")

        # 3. Node / macOS JSC behavioral verification
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();
const sampleRes = core.analyzeOffline(core.SAMPLE_RESUME, core.SAMPLE_JD);

const zhCards = core.buildInterviewFlashcards(sampleRes, "zh");
const zhCardsAgain = core.buildInterviewFlashcards(sampleRes, "zh");
const enCards = core.buildInterviewFlashcards(sampleRes, "en");
const emptyZhCards = core.buildInterviewFlashcards({ matched_keywords: [], missing_keywords: [] }, "zh");
const emptyEnCards = core.buildInterviewFlashcards(null, "en");

const outlineZh = core.formatFlashcardOutline(zhCards[0], "zh");
const outlineEn = core.formatFlashcardOutline(enCards[0], "en");

const out = {
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  zhOnly: zhKeys.filter(k => !enKeys.includes(k)),
  enOnly: enKeys.filter(k => !zhKeys.includes(k)),
  deterministic: JSON.stringify(zhCards) === JSON.stringify(zhCardsAgain),
  zhCards,
  enCards,
  emptyZhCards,
  emptyEnCards,
  outlineZh,
  outlineEn
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        if proc is not None:
            self.assertEqual(proc.returncode, 0, f"Flashcard JS behavioral probe failed:\n{proc.stderr}")
            data = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertTrue(
                data["i18nEqual"],
                f"I18N zh/en key mismatch: zhOnly={data['zhOnly']} enOnly={data['enOnly']}",
            )
            self.assertTrue(data["deterministic"])

            expected_cats = [
                "behavioral",
                "gap_bridge",
                "metrics_deepdive",
                "scenario_tradeoff",
                "cross_collab",
            ]
            zh_cards = data["zhCards"]
            en_cards = data["enCards"]
            self.assertEqual(len(zh_cards), 5)
            self.assertEqual(len(en_cards), 5)
            self.assertEqual([c["categoryKey"] for c in zh_cards], expected_cats)
            self.assertEqual([c["categoryKey"] for c in en_cards], expected_cats)
            # Stable IDs across zh/en so practiced state persists across language toggle
            self.assertEqual([c["id"] for c in zh_cards], [c["id"] for c in en_cards])

            for group_name, cards in (
                ("zh", zh_cards),
                ("en", en_cards),
                ("emptyZh", data["emptyZhCards"]),
                ("emptyEn", data["emptyEnCards"]),
            ):
                self.assertEqual(len(cards), 5, f"Expected 5 cards for {group_name}")
                for card in cards:
                    self.assertTrue(card["id"])
                    self.assertTrue(card["categoryLabel"])
                    self.assertTrue(card["question"])
                    self.assertNotIn("{term}", card["question"])
                    self.assertNotIn("undefined", card["question"].lower())
                    sc = card["starScaffold"]
                    for part in ("s", "t", "a", "r"):
                        self.assertTrue(sc[part].strip(), f"Empty STAR '{part}' in {group_name}/{card['id']}")
                        self.assertNotIn("{term}", sc[part])
                        self.assertNotIn("undefined", sc[part].lower())

            for card in en_cards:
                self.assertRegex(card["question"], r"[A-Za-z]{4,}")
                self.assertRegex(card["categoryLabel"], r"[A-Za-z]{4,}")

            self.assertIn("S · 情境", data["outlineZh"])
            self.assertIn("R · 结果", data["outlineZh"])
            self.assertIn("S · Situation", data["outlineEn"])
            self.assertIn("R · Result", data["outlineEn"])

    def test_offline_dynamic_keywords_dual_engine_parity_and_i18n_dollar_safety(self) -> None:
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("EN_STOPWORDS", app_js)
        self.assertIn("function extractKeywordsOffline(", app_js)

        custom_jd = (
            "Responsibilities:\n"
            "- Build high-throughput services with FastAPI and Kafka.\n"
            "- Manage cloud infrastructure using Terraform and monitor with Datadog.\n"
            "- Design analytics pipelines on Snowflake.\n"
        )
        custom_resume = (
            "Senior Platform Engineer with 6 years of backend and data infrastructure experience.\n"
            "- Architected FastAPI microservices and Kafka event streams handling 80k+ events/sec with 99.95% uptime.\n"
            "- Automated Terraform modules cutting provisioning time by 70% and saving $150k/year.\n"
            "- Built observability dashboards reducing incident MTTR by 45% across 12 services.\n"
        )
        long_jd = (
            "Responsibilities & Requirements & Qualifications:\n"
            "- Own A/B testing experiments and go-to-market strategy across global teams.\n"
            "- Tech stack: FastAPI, Kafka, Terraform, Snowflake, Datadog, ClickHouse, RabbitMQ, "
            "Elasticsearch, Prometheus, Grafana, Helm, Istio, Envoy, ArgoCD, Vault, Consul, "
            "Superset, Looker, dbt-core, Polars, DuckDB, Celery, Pydantic, Alembic, Temporal.\n"
        )

        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + "\nconst core = globalThis.__OFFERFORGE_TEST__;\n"
            + f"const customJd = {json.dumps(custom_jd)};\n"
            + f"const customResume = {json.dumps(custom_resume)};\n"
            + f"const longJd = {json.dumps(long_jd)};\n"
            + """
const customRes = core.analyzeOffline(customResume, customJd);
const sampleZhRes = core.analyzeOffline(core.SAMPLE_RESUME, core.SAMPLE_JD);
const sampleEnRes = core.analyzeOffline(core.SAMPLE_RESUME_EN, core.SAMPLE_JD_EN);
const longTerms = core.extractKeywordsOffline(longJd, 20);
const tDollar = core.t("interviewQ1", { term: "$200k $$ $& bonus" }, "en");
const tZhDollar = core.t("toastTrackerSaved", { role: "Staff Engineer ($200k / $$)" }, "zh");

const out = {
  customRes,
  sampleZhRes,
  sampleEnRes,
  sampleResumeZh: core.SAMPLE_RESUME,
  sampleJdZh: core.SAMPLE_JD,
  sampleResumeEn: core.SAMPLE_RESUME_EN,
  sampleJdEn: core.SAMPLE_JD_EN,
  longTerms,
  tDollar,
  tZhDollar
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        self.assertIsNotNone(proc, "Expected node or macOS jsc to be available for JS parity test")
        self.assertEqual(proc.returncode, 0, f"Dual-engine parity probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        # 1. Custom non-dictionary tech stack JD: all 5 terms extracted & exact parity with backend
        py_custom = analyze_job_fit(custom_resume, custom_jd)
        js_custom = data["customRes"]
        custom_all = [k.lower() for k in js_custom["matched_keywords"] + js_custom["missing_keywords"]]
        for expected_tech in ("fastapi", "kafka", "terraform", "snowflake", "datadog"):
            self.assertIn(expected_tech, custom_all)
        for field in ("fit_score", "ats_pct", "matched_keywords", "missing_keywords", "jd_keyword_count"):
            self.assertEqual(js_custom[field], py_custom[field], f"Custom JD mismatch on {field}")

        # 2. Built-in ZH & EN sample pairs: exact dual-engine parity
        py_zh = analyze_job_fit(data["sampleResumeZh"], data["sampleJdZh"])
        js_zh = data["sampleZhRes"]
        for field in ("fit_score", "ats_pct", "matched_keywords", "missing_keywords", "jd_keyword_count"):
            self.assertEqual(js_zh[field], py_zh[field], f"SAMPLE_ZH mismatch on {field}")

        py_en = analyze_job_fit(data["sampleResumeEn"], data["sampleJdEn"])
        js_en = data["sampleEnRes"]
        for field in ("fit_score", "ats_pct", "matched_keywords", "missing_keywords", "jd_keyword_count"):
            self.assertEqual(js_en[field], py_en[field], f"SAMPLE_EN mismatch on {field}")

        # 3. >20-term long JD truncation, stopword filtering, and phrase sub-token suppression
        long_terms = data["longTerms"]
        self.assertEqual(len(long_terms), 20)
        self.assertEqual(long_terms, extract_keywords(long_jd, max_terms=20))
        long_lower = [k.lower() for k in long_terms]
        self.assertIn("a/b testing", long_lower)
        self.assertNotIn("a/b", long_lower)
        for stop in ("responsibilities", "requirements", "qualifications", "own"):
            self.assertNotIn(stop, long_lower)

        # 4. t() dollar-sign safety
        self.assertIn("$200k $$ $& bonus", data["tDollar"])
        self.assertIn("Staff Engineer ($200k / $$)", data["tZhDollar"])

    def test_ats_presets_styles_print_overflow_i18n_and_normalization(self) -> None:
        css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. Zero external CDN/font links in styles.css
        self.assertNotIn("http://", css)
        self.assertNotIn("https://", css)
        self.assertNotIn("@import", css)

        # 2. Mobile 390px overflow prevention on .card and .ats-sheet
        self.assertRegex(css, r"\.card\s*\{[^}]*min-width\s*:\s*0\s*;")
        self.assertRegex(css, r"\.ats-sheet\s*\{[^}]*overflow-wrap\s*:\s*anywhere\s*;")
        self.assertRegex(css, r"\.ats-sheet\s*\{[^}]*word-break\s*:\s*break-word\s*;")

        # 3. Three pure system-font ATS presets in styles.css
        for preset_cls in (".ats-sheet.preset-classic", ".ats-sheet.preset-modern", ".ats-sheet.preset-compact"):
            self.assertIn(preset_cls, css)

        # 4. @media print clears outer .card border/radius/padding/shadow/background and configures 3 presets
        print_idx = css.index("@media print")
        print_block = css[print_idx:]
        self.assertRegex(
            print_block,
            r"\.card\s*\{[^}]*border\s*:\s*0\s*;[^}]*border-radius\s*:\s*0\s*;[^}]*padding\s*:\s*0\s*;[^}]*box-shadow\s*:\s*none\s*;[^}]*background\s*:\s*transparent\s*;",
        )
        for preset_cls in (".ats-sheet.preset-classic", ".ats-sheet.preset-modern", ".ats-sheet.preset-compact"):
            self.assertIn(preset_cls, print_block)

        # 5. JS behavioral probe via Node or macOS jsc: i18n key symmetry + preset exports & normalization
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();
const out = {
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  zhOnly: zhKeys.filter(k => !enKeys.includes(k)),
  enOnly: enKeys.filter(k => !zhKeys.includes(k)),
  storageKey: core.ATS_PRESET_STORAGE_KEY,
  presets: core.ATS_PRESETS,
  normClassic: core.normalizeAtsPreset("classic"),
  normModern: core.normalizeAtsPreset(" MODERN "),
  normCompact: core.normalizeAtsPreset("Compact"),
  normInvalid: core.normalizeAtsPreset("fancy-invalid"),
  normEmpty: core.normalizeAtsPreset(""),
  normNull: core.normalizeAtsPreset(null),
  normUndefined: core.normalizeAtsPreset(undefined),
  normNumber: core.normalizeAtsPreset(42),
  applyCompact: core.applyAtsPreset("compact", false),
  applyBad: core.applyAtsPreset("nope", false),
  hasPresetLabelsZh: Boolean(core.I18N.zh.atsPresetLabel && core.I18N.zh.atsPresetClassic && core.I18N.zh.atsPresetModern && core.I18N.zh.atsPresetCompact),
  hasPresetLabelsEn: Boolean(core.I18N.en.atsPresetLabel && core.I18N.en.atsPresetClassic && core.I18N.en.atsPresetModern && core.I18N.en.atsPresetCompact)
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        self.assertIsNotNone(proc, "Expected node or macOS jsc to be available for ATS preset test")
        self.assertEqual(proc.returncode, 0, f"ATS preset JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(
            data["i18nEqual"],
            f"I18N zh/en key mismatch: zhOnly={data['zhOnly']} enOnly={data['enOnly']}",
        )
        self.assertEqual(data["storageKey"], "offerforge_ats_preset")
        self.assertEqual(data["presets"], ["classic", "modern", "compact"])
        self.assertEqual(data["normClassic"], "classic")
        self.assertEqual(data["normModern"], "modern")
        self.assertEqual(data["normCompact"], "compact")
        self.assertEqual(data["normInvalid"], "classic")
        self.assertEqual(data["normEmpty"], "classic")
        self.assertEqual(data["normNull"], "classic")
        self.assertEqual(data["normUndefined"], "classic")
        self.assertEqual(data["normNumber"], "classic")
        self.assertEqual(data["applyCompact"], "compact")
        self.assertEqual(data["applyBad"], "classic")
        self.assertTrue(data["hasPresetLabelsZh"])
        self.assertTrue(data["hasPresetLabelsEn"])

    def test_local_file_import_drag_drop_and_clear_controls(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. Static HTML checks: zero external links, required buttons & hidden file inputs with accept
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        for required_id in (
            'id="btnImportResume"',
            'id="resumeFileInput"',
            'id="btnClearResume"',
            'id="resumeCount"',
            'id="btnImportJd"',
            'id="jdFileInput"',
            'id="btnClearJd"',
            'id="jdCount"',
        ):
            self.assertIn(required_id, html)

        self.assertRegex(
            html,
            r'<input[^>]*id="resumeFileInput"[^>]*type="file"[^>]*accept="\.txt,\.md,text/plain,text/markdown"[^>]*hidden',
        )
        self.assertRegex(
            html,
            r'<input[^>]*id="jdFileInput"[^>]*type="file"[^>]*accept="\.txt,\.md,text/plain,text/markdown"[^>]*hidden',
        )

        # 2. JS behavioral probe via Node or macOS jsc
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();
const out = {
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  zhOnly: zhKeys.filter(k => !enKeys.includes(k)),
  enOnly: enKeys.filter(k => !zhKeys.includes(k)),
  maxBytes: core.MAX_IMPORT_FILE_BYTES,
  okTxt: core.validateImportFileMeta("resume.txt", 1024),
  okMdUpper: core.validateImportFileMeta("TARGET_JD.MD", 200 * 1024),
  badPdf: core.validateImportFileMeta("resume.pdf", 1024),
  badDocx: core.validateImportFileMeta("resume.docx", 1024),
  tooLarge: core.validateImportFileMeta("huge.txt", 200 * 1024 + 1),
  emptyFile: core.validateImportFileMeta("empty.md", 0),
  normBomCrlf: core.normalizeImportedText("\\uFEFF\\r\\n  \\r\\nLine 1\\r\\nLine 2\\rLine 3\\r\\n\\r\\n"),
  normOnlyBlank: core.normalizeImportedText("\\uFEFF   \\r\\n\\t\\n")
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        self.assertIsNotNone(proc, "Expected node or macOS jsc to be available for file import test")
        self.assertEqual(proc.returncode, 0, f"File import JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(
            data["i18nEqual"],
            f"I18N zh/en key mismatch: zhOnly={data['zhOnly']} enOnly={data['enOnly']}",
        )
        self.assertEqual(data["maxBytes"], 200 * 1024)
        self.assertTrue(data["okTxt"]["ok"])
        self.assertTrue(data["okMdUpper"]["ok"])
        self.assertFalse(data["badPdf"]["ok"])
        self.assertEqual(data["badPdf"]["errorKey"], "toastImportUnsupported")
        self.assertFalse(data["badDocx"]["ok"])
        self.assertEqual(data["badDocx"]["errorKey"], "toastImportUnsupported")
        self.assertFalse(data["tooLarge"]["ok"])
        self.assertEqual(data["tooLarge"]["errorKey"], "toastImportTooLarge")
        self.assertFalse(data["emptyFile"]["ok"])
        self.assertEqual(data["emptyFile"]["errorKey"], "toastImportEmpty")
        self.assertEqual(data["normBomCrlf"], "Line 1\nLine 2\nLine 3")
        self.assertEqual(data["normOnlyBlank"], "")

    def test_cover_letter_studio_html_i18n_and_behavior(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. HTML structure: zero external links, no-print, exact element order & required controls
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)

        res_idx = html.index('id="resultSection"')
        interview_card_idx = html.index('id="interviewCard"')
        star_idx = html.index('id="starStudioCard"')
        cover_letter_idx = html.index('id="coverLetterCard"')
        ats_idx = html.index('id="atsPreview"')
        tracker_idx = html.index('id="trackerSection"')
        self.assertLess(res_idx, interview_card_idx)
        self.assertLess(interview_card_idx, star_idx)
        self.assertLess(star_idx, cover_letter_idx)
        self.assertLess(cover_letter_idx, ats_idx)
        self.assertLess(ats_idx, tracker_idx)

        self.assertRegex(
            html,
            r'<article[^>]*id="coverLetterCard"[^>]*class="[^"]*\bcard\b[^"]*\bno-print\b[^"]*"',
        )
        for required_id in (
            'id="coverLetterModeBadge"',
            'id="coverLetterToneBar"',
            'id="btnCoverLetterOffline"',
            'id="btnCoverLetterByok"',
            'id="btnCopyCoverLetter"',
            'id="btnDownloadCoverLetter"',
            'id="coverLetterOutput"',
        ):
            self.assertIn(required_id, html)
        for tone in ("professional", "concise", "cold_email"):
            self.assertRegex(
                html,
                rf'<button[^>]*data-cl-tone="{tone}"[^>]*aria-pressed="(?:true|false)"',
            )

        # 2. Bilingual i18n keys present in both zh & en blocks
        cl_keys = [
            "coverLetterHeading", "coverLetterBadgeOffline", "coverLetterBadgeByok",
            "coverLetterToneGroupAria", "coverLetterToneLabel",
            "coverLetterToneProfessional", "coverLetterToneConcise", "coverLetterToneColdEmail",
            "btnCoverLetterOffline", "btnCoverLetterByok", "btnCoverLetterByokLoading",
            "btnCopyCoverLetter", "btnDownloadCoverLetter", "coverLetterPlaceholder",
            "coverLetterFallbackRole", "coverLetterFallbackSender", "coverLetterFallbackSkills",
            "toastCoverLetterNeedBoth", "toastCoverLetterOfflineDone", "toastCoverLetterByokDone",
            "toastCoverLetterByokFallbackNoKey", "toastCoverLetterByokFallbackError",
            "toastCoverLetterEmpty", "toastCoverLetterCopied", "toastCoverLetterCopyFail",
            "toastCoverLetterDownloaded",
        ]
        for key in cl_keys:
            matches = re.findall(rf"\b{re.escape(key)}\s*:", app_js)
            self.assertGreaterEqual(len(matches), 2, f"Missing zh/en pair for cover letter i18n key: {key}")

        # 3. JS behavioral probe via Node or macOS jsc
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();

const zhRes = core.analyzeOffline(core.SAMPLE_RESUME, core.SAMPLE_JD);
const enRes = core.analyzeOffline(core.SAMPLE_RESUME_EN, core.SAMPLE_JD_EN);

const zhLetters = {};
const enLetters = {};
for (const tone of core.COVER_LETTER_TONES) {
  zhLetters[tone] = core.generateOfflineCoverLetter(core.SAMPLE_RESUME, core.SAMPLE_JD, zhRes, { lang: "zh", tone });
  enLetters[tone] = core.generateOfflineCoverLetter(core.SAMPLE_RESUME_EN, core.SAMPLE_JD_EN, enRes, { lang: "en", tone });
}

const minimalResumeZh = "- 负责日常需求跟进和跨部门沟通协调\\n- 参与后台管理系统功能迭代与上线";
const minimalResumeEn = "- Responsible for maintaining weekly analytics dashboards for stakeholders\\n- Worked on onboarding flow redesign with engineering team";
const degradedZh = core.generateOfflineCoverLetter(minimalResumeZh, "职位：产品运营专家\\n负责日常活动运营", null, { lang: "zh", tone: "professional" });
const degradedEn = core.generateOfflineCoverLetter(minimalResumeEn, "Operations Specialist\\nManage daily workflows", null, { lang: "en", tone: "professional" });

const emptyResume = core.generateOfflineCoverLetter("", core.SAMPLE_JD, zhRes, { lang: "zh", tone: "professional" });
const emptyJd = core.generateOfflineCoverLetter(core.SAMPLE_RESUME, "   ", zhRes, { lang: "zh", tone: "professional" });

const fnTraversal = core.formatCoverLetterFilename("../../etc/passwd:evil*?", "en");
const fnSpecialZh = core.formatCoverLetterFilename("职位：高级后端工程师 (Go/K8s) <test>|bad", "zh");
const fnEmptyEn = core.formatCoverLetterFilename("   ///...   ", "en");
const fnEmptyZh = core.formatCoverLetterFilename("", "zh");

const out = {
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  zhOnly: zhKeys.filter(k => !enKeys.includes(k)),
  enOnly: enKeys.filter(k => !zhKeys.includes(k)),
  tones: core.COVER_LETTER_TONES,
  zhLetters,
  enLetters,
  degradedZh,
  degradedEn,
  emptyResume,
  emptyJd,
  fnTraversal,
  fnSpecialZh,
  fnEmptyEn,
  fnEmptyZh
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        self.assertIsNotNone(proc, "Expected node or macOS jsc to be available for cover letter test")
        self.assertEqual(proc.returncode, 0, f"Cover letter JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(
            data["i18nEqual"],
            f"I18N zh/en key mismatch: zhOnly={data['zhOnly']} enOnly={data['enOnly']}",
        )
        self.assertEqual(data["tones"], ["professional", "concise", "cold_email"])

        # All 3 ZH tones distinct, include role title, candidate name, quantified metrics, and zero placeholders
        zh_values = list(data["zhLetters"].values())
        self.assertEqual(len(set(zh_values)), 3)
        for tone, text in data["zhLetters"].items():
            self.assertTrue(text.strip(), f"Empty ZH cover letter for tone={tone}")
            self.assertIn("Senior Product Manager", text)
            self.assertIn("林晓明", text)
            self.assertIn("24%", text)
            self.assertIn("$180k", text)
            self.assertNotIn("undefined", text.lower())
            self.assertNotIn("{", text)
        self.assertIn("主题：", data["zhLetters"]["cold_email"])

        # All 3 EN tones distinct, include role title, candidate name, quantified metrics, and zero placeholders
        en_values = list(data["enLetters"].values())
        self.assertEqual(len(set(en_values)), 3)
        for tone, text in data["enLetters"].items():
            self.assertTrue(text.strip(), f"Empty EN cover letter for tone={tone}")
            self.assertIn("Senior Product Manager", text)
            self.assertIn("Alex Chen", text)
            self.assertIn("26%", text)
            self.assertIn("$320k", text)
            self.assertNotIn("undefined", text.lower())
            self.assertNotIn("{", text)
        self.assertIn("Subject:", data["enLetters"]["cold_email"])

        # Degraded inputs (no name, no metrics) still produce clean letters with neutral sign-off
        self.assertIn("产品运营专家", data["degradedZh"])
        self.assertIn("应聘者", data["degradedZh"])
        self.assertNotIn("undefined", data["degradedZh"].lower())
        self.assertIn("Operations Specialist", data["degradedEn"])
        self.assertIn("Prospective Candidate", data["degradedEn"])
        self.assertNotIn("undefined", data["degradedEn"].lower())

        # Empty boundaries
        self.assertEqual(data["emptyResume"], "")
        self.assertEqual(data["emptyJd"], "")

        # Safe filename sanitization
        for fn in (data["fnTraversal"], data["fnSpecialZh"], data["fnEmptyEn"], data["fnEmptyZh"]):
            self.assertTrue(fn.endswith(".txt"), f"Filename must end with .txt: {fn}")
            self.assertNotIn("..", fn)
            for bad_ch in ("/", "\\", ":", "*", "?", '"', "<", ">", "|"):
                self.assertNotIn(bad_ch, fn)

    def test_byok_url_normalization_clipboard_fallback_and_modal_clear_guards(self) -> None:
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # Static checks for draft reset & Pro license modal UX guards
        self.assertIn("function resetDraftAnalysisState(isResume)", app_js)
        self.assertIn("resetDraftAnalysisState(isResume);", app_js)
        self.assertIn("licenseInput.focus()", app_js)
        self.assertIn('e.key === "Escape"', app_js)
        self.assertIn('e.key === "Enter"', app_js)
        self.assertIn("e.target === licenseModal", app_js)

        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const urlCases = {
  httpsTrailing: core.normalizeChatCompletionsUrl("https://api.deepseek.com/v1/"),
  httpLocal: core.normalizeChatCompletionsUrl("http://localhost:11434/v1"),
  alreadyComplete: core.normalizeChatCompletionsUrl("https://api.openai.com/v1/chat/completions"),
  noProtoPublic: core.normalizeChatCompletionsUrl("api.deepseek.com/v1"),
  noProtoPublicComplete: core.normalizeChatCompletionsUrl("api.deepseek.com/v1/chat/completions"),
  noProtoLocalhostLookalike: core.normalizeChatCompletionsUrl("localhost.evil.com/v1"),
  noProtoLocalhost: core.normalizeChatCompletionsUrl("localhost:11434/v1"),
  noProtoLoopback: core.normalizeChatCompletionsUrl("127.0.0.1:11434/v1"),
  noProtoIpv6: core.normalizeChatCompletionsUrl("[::1]:11434/v1"),
  noProtoLocalhostNoPort: core.normalizeChatCompletionsUrl("localhost/v1"),
  dangerJs: core.normalizeChatCompletionsUrl("javascript:alert(1)"),
  dangerData: core.normalizeChatCompletionsUrl("data:text/plain,hello"),
  dangerFile: core.normalizeChatCompletionsUrl("file:///etc/passwd"),
  dangerFtp: core.normalizeChatCompletionsUrl("ftp://example.com/v1"),
  empty: core.normalizeChatCompletionsUrl("   ")
};

let execCalls = 0;
let execReturn = true;
let appended = 0;
let removed = 0;
let lastCopiedVal = "";
let readonlySet = false;

globalThis.document = {
  body: {
    appendChild(el) { appended += 1; },
    removeChild(el) { removed += 1; }
  },
  createElement(tag) {
    return {
      tag,
      value: "",
      style: {},
      setAttribute(k, v) { if (k === "readonly") readonlySet = true; },
      select() { lastCopiedVal = this.value; }
    };
  },
  execCommand(cmd) {
    if (cmd === "copy") execCalls += 1;
    return execReturn;
  }
};

(async () => {
  Object.defineProperty(globalThis, "navigator", {
    value: {
      clipboard: {
        writeText() { return Promise.reject(new Error("denied")); }
      }
    },
    configurable: true,
    writable: true
  });
  const rejectFallbackOk = await core.copyTextToClipboard("hello-reject");

  Object.defineProperty(globalThis, "navigator", {
    value: {
      clipboard: {
        writeText() { throw new Error("sync-fail"); }
      }
    },
    configurable: true,
    writable: true
  });
  const throwFallbackOk = await core.copyTextToClipboard("hello-throw");

  execReturn = false;
  const fallbackFail = await core.copyTextToClipboard("hello-fail");

  const out = {
    urlCases,
    rejectFallbackOk,
    throwFallbackOk,
    fallbackFail,
    execCalls,
    appended,
    removed,
    lastCopiedVal,
    readonlySet
  };
  if (typeof console !== "undefined" && console.log) {
    console.log(JSON.stringify(out));
  } else if (typeof print === "function") {
    print(JSON.stringify(out));
  }
})();
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available for JS behavioral tests")

        self.assertEqual(proc.returncode, 0, f"JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        u = data["urlCases"]
        self.assertEqual(u["httpsTrailing"], "https://api.deepseek.com/v1/chat/completions")
        self.assertEqual(u["httpLocal"], "http://localhost:11434/v1/chat/completions")
        self.assertEqual(u["alreadyComplete"], "https://api.openai.com/v1/chat/completions")
        self.assertEqual(u["noProtoPublic"], "https://api.deepseek.com/v1/chat/completions")
        self.assertEqual(u["noProtoPublicComplete"], "https://api.deepseek.com/v1/chat/completions")
        self.assertEqual(u["noProtoLocalhostLookalike"], "https://localhost.evil.com/v1/chat/completions")
        self.assertEqual(u["noProtoLocalhost"], "http://localhost:11434/v1/chat/completions")
        self.assertEqual(u["noProtoLoopback"], "http://127.0.0.1:11434/v1/chat/completions")
        self.assertEqual(u["noProtoIpv6"], "http://[::1]:11434/v1/chat/completions")
        self.assertEqual(u["noProtoLocalhostNoPort"], "http://localhost/v1/chat/completions")
        self.assertEqual(u["dangerJs"], "")
        self.assertEqual(u["dangerData"], "")
        self.assertEqual(u["dangerFile"], "")
        self.assertEqual(u["dangerFtp"], "")
        self.assertEqual(u["empty"], "")

        self.assertTrue(data["rejectFallbackOk"])
        self.assertTrue(data["throwFallbackOk"])
        self.assertFalse(data["fallbackFail"])
        self.assertEqual(data["execCalls"], 3)
        self.assertEqual(data["appended"], 3)
        self.assertEqual(data["removed"], 3)
        self.assertEqual(data["lastCopiedVal"], "hello-fail")
        self.assertTrue(data["readonlySet"])

    def test_slash_tokens_urls_emails_abbreviations_and_dual_engine_parity(self) -> None:
        noisy_jd = (
            "Acme Inc. (LLC / Ltd.) is hiring a remote/hybrid Engineer.\n"
            "- Strong Python/SQL, React/TypeScript, and AWS/GCP experience.\n"
            "- Build services with FastAPI/Kafka, Next.js, Node.js, Vue.js, C++, CI/CD, and A/B testing.\n"
            "- Collaborate on UI/UX and AI/ML initiatives (e.g. RAG, i.e. retrieval, etc., n/a, w/o vs legacy).\n"
            "- Apply at https://jobs.acme.com/apply or https://go.acme.com/apply or "
            "https://careers.acme.com/growth or www.acme.org/careers or email careers@growth.io (acme.io).\n"
        )
        matching_resume = (
            "Staff Engineer with 8 years of experience shipping scalable web and data systems.\n"
            "- Built Python and SQL analytics services with FastAPI and Kafka handling 50k+ req/s (+35% throughput).\n"
            "- Delivered React, TypeScript, Next.js, Node.js, and Vue.js apps on AWS and GCP reducing latency by 40%.\n"
            "- Maintained C++ core modules, CI/CD pipelines, A/B testing, UI/UX design systems, and AI/ML workflows ($200k saved).\n"
        )

        py_terms = extract_keywords(noisy_jd, max_terms=20)
        py_terms_lower = [k.lower() for k in py_terms]

        # Slash known skills & dynamic tech stack split cleanly
        for expected in ("python", "sql", "react", "typescript", "aws", "gcp", "fastapi", "kafka"):
            self.assertIn(expected, py_terms_lower)
        for tech_keep in ("next.js", "node.js", "vue", "ci/cd", "c++", "a/b testing", "ui/ux", "ai/ml"):
            self.assertIn(tech_keep, py_terms_lower)

        # Compound slash tokens, stopwords, URLs, emails, domains, abbreviations, and URL-embedded skills excluded
        for forbidden in (
            "python/sql", "react/typescript", "aws/gcp", "fastapi/kafka", "remote/hybrid",
            "remote", "hybrid", "https://jobs.acme.com/apply", "jobs.acme.com", "acme.com",
            "acme.io", "acme.org", "careers@growth.io", "e.g", "i.e", "etc", "n/a", "w/o",
            "vs", "inc", "llc", "ltd", "go", "growth",
        ):
            self.assertNotIn(forbidden, py_terms_lower)

        py_fit = analyze_job_fit(matching_resume, noisy_jd)
        matched_lower = [k.lower() for k in py_fit["matched_keywords"]]
        missing_lower = [k.lower() for k in py_fit["missing_keywords"]]
        self.assertIn("fastapi", matched_lower)
        self.assertIn("kafka", matched_lower)
        for forbidden in ("python/sql", "fastapi/kafka", "remote/hybrid", "e.g", "i.e", "go", "growth"):
            self.assertNotIn(forbidden, missing_lower)

        # Dual-engine parity with Node / macOS JSC
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + "\nconst core = globalThis.__OFFERFORGE_TEST__;\n"
            + f"const noisyJd = {json.dumps(noisy_jd)};\n"
            + f"const matchingResume = {json.dumps(matching_resume)};\n"
            + """
const out = {
  terms: core.extractKeywordsOffline(noisyJd, 20),
  fit: core.analyzeOffline(matchingResume, noisyJd)
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        self.assertIsNotNone(proc, "Expected node or macOS jsc to be available for JS parity test")
        self.assertEqual(proc.returncode, 0, f"Dual-engine slash/URL parity probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertEqual(data["terms"], py_terms)
        for field in ("fit_score", "ats_pct", "matched_keywords", "missing_keywords", "jd_keyword_count"):
            self.assertEqual(data["fit"][field], py_fit[field], f"Dual-engine mismatch on {field}")

    def test_share_card_studio_html_i18n_and_behavior(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. HTML structure: zero external links, no-print, exact element order & required controls
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)

        res_idx = html.index('id="resultSection"')
        interview_idx = html.index('id="interviewCard"')
        star_idx = html.index('id="starStudioCard"')
        share_idx = html.index('id="shareCardStudio"')
        cover_idx = html.index('id="coverLetterCard"')
        ats_idx = html.index('id="atsPreview"')
        tracker_idx = html.index('id="trackerSection"')
        self.assertLess(res_idx, interview_idx)
        self.assertLess(interview_idx, star_idx)
        self.assertLess(star_idx, share_idx)
        self.assertLess(share_idx, cover_idx)
        self.assertLess(cover_idx, ats_idx)
        self.assertLess(ats_idx, tracker_idx)

        self.assertRegex(
            html,
            r'<article[^>]*id="shareCardStudio"[^>]*class="[^"]*\bcard\b[^"]*\bno-print\b[^"]*"',
        )
        for required_id in (
            'id="shareCardModeBadge"',
            'id="btnDownloadShareCard"',
            'id="btnCopyShareSummary"',
            'id="btnResetShareBaseline"',
            'id="shareCardPreview"',
        ):
            self.assertIn(required_id, html)

        # 2. Bilingual i18n keys present in both zh & en blocks
        share_keys = [
            "shareCardHeading", "shareCardModeSingle", "shareCardModeCompare",
            "btnDownloadShareCard", "btnCopyShareSummary", "btnResetShareBaseline",
            "shareCardBeforeLabel", "shareCardAfterLabel", "shareCardFitLabel",
            "shareCardAtsLabel", "shareCardAddedKwLabel", "shareCardMatchedKwLabel",
            "shareCardCompareHint", "shareCardUntitledRole", "shareCardFooterTag",
            "shareCardSummaryTitleSingle", "shareCardSummaryTitleCompare",
            "shareCardSummaryVerdictLabel", "toastShareNeedAnalysis",
            "toastShareBaselineReset", "toastShareSummaryCopied",
            "toastShareSummaryCopyFail", "toastSharePngDone", "toastSharePngFail",
        ]
        for key in share_keys:
            matches = re.findall(rf"\b{re.escape(key)}\s*:", app_js)
            self.assertGreaterEqual(len(matches), 2, f"Missing zh/en pair for share card i18n key: {key}")

        # 3. Node / macOS JSC behavioral verification
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();

const jd = core.SAMPLE_JD;
const beforeResume = [
  "林晓明 | Product Manager",
  "- 负责日常 SaaS 产品迭代与团队沟通协调",
  "- 使用 SQL 进行基础数据统计"
].join("\\n");
const afterResume = [
  beforeResume,
  "- 主导 LLM / Agent 工作流与 Prompt Engineering 质量评估体系建设，推动 A/B testing 与留存率提升 32%。",
  "- 统筹 roadmap、PRD、go-to-market (GTM)、pricing 与 OKR 落地，季度 ARR 增长 $260k。"
].join("\\n");

const beforeRes = core.analyzeOffline(beforeResume, jd);
const afterRes = core.analyzeOffline(afterResume, jd);
const baseline = core.createShareBaseline(jd, beforeRes);

const singleNull = core.buildShareCardModel(beforeRes, null, { lang: "zh", jdText: jd });
const singleSame = core.buildShareCardModel(beforeRes, baseline, { lang: "en", jdText: jd });
const compareZh = core.buildShareCardModel(afterRes, baseline, { lang: "zh", jdText: jd });
const compareEn = core.buildShareCardModel(afterRes, baseline, { lang: "en", jdText: jd });
const diffJdModel = core.buildShareCardModel(afterRes, baseline, {
  lang: "zh",
  jdText: "Staff Backend Engineer (Go / Kubernetes)\\nBuild distributed systems."
});

const summarySingleZh = core.formatShareSummaryText(singleNull, "zh");
const summarySingleEn = core.formatShareSummaryText(singleSame, "en");
const summaryCompareZh = core.formatShareSummaryText(compareZh, "zh");
const summaryCompareEn = core.formatShareSummaryText(compareEn, "en");
const summaryEmpty = core.formatShareSummaryText(null, "zh");

const fnCompareTraversal = core.formatShareCardFilename("../../etc/passwd:evil*?", "en", true);
const fnSingleZh = core.formatShareCardFilename("职位：AI 产品总监 (LLM/Agent) <bad>|?", "zh", false);
const fnEmptyEn = core.formatShareCardFilename("   ///...   ", "en", false);
const fnEmptyZh = core.formatShareCardFilename("", "zh", true);

const out = {
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  zhOnly: zhKeys.filter(k => !enKeys.includes(k)),
  enOnly: enKeys.filter(k => !zhKeys.includes(k)),
  baseline,
  singleNull,
  singleSame,
  compareZh,
  compareEn,
  diffJdModel,
  summarySingleZh,
  summarySingleEn,
  summaryCompareZh,
  summaryCompareEn,
  summaryEmpty,
  fnCompareTraversal,
  fnSingleZh,
  fnEmptyEn,
  fnEmptyZh
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        self.assertIsNotNone(proc, "Expected node or macOS jsc to be available for share card test")
        self.assertEqual(proc.returncode, 0, f"Share card JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(
            data["i18nEqual"],
            f"I18N zh/en key mismatch: zhOnly={data['zhOnly']} enOnly={data['enOnly']}",
        )

        # Baseline snapshot integrity
        b = data["baseline"]
        self.assertEqual(b["roleTitle"], "Senior Product Manager — AI SaaS & Growth (Bilingual)")
        self.assertGreater(b["fit_score"], 0)
        self.assertGreater(b["ats_pct"], 0)
        self.assertIn(b["verdict_level"], ("strong", "moderate", "skip"))
        self.assertTrue(b["jdKey"])

        # Single mode when baseline is null or identical
        self.assertEqual(data["singleNull"]["mode"], "single")
        self.assertFalse(data["singleNull"]["isComparison"])
        self.assertIsNone(data["singleNull"]["before"])
        self.assertEqual(data["singleSame"]["mode"], "single")
        self.assertFalse(data["singleSame"]["isComparison"])

        # Compare mode when same JD improves
        cz = data["compareZh"]
        ce = data["compareEn"]
        self.assertEqual(cz["mode"], "compare")
        self.assertTrue(cz["isComparison"])
        self.assertIsNotNone(cz["before"])
        self.assertGreater(cz["delta"]["fit_score"], 0)
        self.assertGreater(cz["delta"]["ats_pct"], 0)
        added_lower = [k.lower() for k in cz["delta"]["added_keywords"]]
        self.assertIn("llm", added_lower)
        self.assertIn("okr", added_lower)
        self.assertEqual(ce["delta"], cz["delta"])

        # Different JD resets to single mode
        self.assertEqual(data["diffJdModel"]["mode"], "single")
        self.assertFalse(data["diffJdModel"]["isComparison"])
        self.assertEqual(data["diffJdModel"]["roleTitle"], "Staff Backend Engineer (Go / Kubernetes)")

        # Summary formatting (ZH & EN, single & compare)
        for text in (
            data["summarySingleZh"],
            data["summarySingleEn"],
            data["summaryCompareZh"],
            data["summaryCompareEn"],
        ):
            self.assertTrue(text.strip())
            self.assertIn("Senior Product Manager", text)
            self.assertNotIn("undefined", text.lower())
            self.assertNotIn("{", text)
        self.assertIn("→", data["summaryCompareZh"])
        self.assertIn("+", data["summaryCompareZh"])
        self.assertIn("新增命中关键词", data["summaryCompareZh"])
        self.assertIn("→", data["summaryCompareEn"])
        self.assertIn("Newly Matched Keywords", data["summaryCompareEn"])
        self.assertEqual(data["summaryEmpty"], "")

        # Safe PNG filename sanitization
        self.assertTrue(data["fnCompareTraversal"].startswith("offerforge-compare-en-"))
        self.assertTrue(data["fnSingleZh"].startswith("offerforge-report-zh-"))
        self.assertTrue(data["fnEmptyEn"].startswith("offerforge-report-en-"))
        self.assertTrue(data["fnEmptyZh"].startswith("offerforge-compare-zh-"))
        for fn in (
            data["fnCompareTraversal"],
            data["fnSingleZh"],
            data["fnEmptyEn"],
            data["fnEmptyZh"],
        ):
            self.assertTrue(fn.endswith(".png"), f"Filename must end with .png: {fn}")
            self.assertNotIn("..", fn)
            for bad_ch in ("/", "\\", ":", "*", "?", '"', "<", ">", "|"):
                self.assertNotIn(bad_ch, fn)

    def test_resume_metadata_filtering_and_dual_engine_parity(self) -> None:
        from offerforge.analyzer import _is_resume_metadata_line

        metadata_cases = [
            ("林晓明 | Senior Product Manager (Bilingual ZH/EN)", True),
            ("Email: demo@example.com | Portfolio: github.com/demo", True),
            ("Phone: +1-415-555-0199", True),
            ("电话：13800138000", True),
            ("核心经历：", True),
            ("EXPERIENCE", True),
            ("EDUCATION:", True),
            ("Senior Product Manager, CloudPulse SaaS (2022–Present)", True),
            ("Product Manager, MetricFlow Analytics (2019–2022)", True),
            ("字节跳动 资深产品经理 2021.03 - 至今", True),
            ("Senior Product Manager, CloudPulse SaaS", True),
            ("- 负责 SaaS 增长与用户留存，主导核心引导流程重构", False),
            ("- Email: should still be treated as bullet when prefixed with dash", False),
            ("Architected distributed caching layer for checkout workflows", False),
            ("负责日常需求跟进和跨部门沟通协调", False),
            ("使用 SQL 与 Tableau 搭建漏斗数据分析体系，转化率提升 18%", False),
        ]
        for line, expected in metadata_cases:
            self.assertEqual(
                _is_resume_metadata_line(line),
                expected,
                f"Unexpected _is_resume_metadata_line result for: {line!r}",
            )

        custom_resume = (
            "Zhang Wei | Staff Backend Engineer\n"
            "Email: zhang.wei@example.com | Portfolio: https://github.com/zhangwei\n"
            "Location: Shanghai, China\n"
            "\n"
            "WORK EXPERIENCE:\n"
            "Staff Backend Engineer, CloudScale Inc (2021–Present)\n"
            "- Architected Python and Go microservices handling 80k+ QPS with 99.95% uptime.\n"
            "- Responsible for maintaining legacy billing scripts and weekly sync notes\n"
            "负责后台权限系统日常维护、接口联调与跨部门沟通协调\n"
            "Architected internal observability dashboard for platform teams\n"
        )
        custom_jd = (
            "Staff Backend Engineer\n"
            "- Build Python and Go microservices with SQL, Docker, and Kubernetes.\n"
            "- Drive performance optimization and stakeholder alignment.\n"
        )

        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + "\nconst core = globalThis.__OFFERFORGE_TEST__;\n"
            + f"const caseLines = {json.dumps([c[0] for c in metadata_cases])};\n"
            + f"const customResume = {json.dumps(custom_resume)};\n"
            + f"const customJd = {json.dumps(custom_jd)};\n"
            + """
const out = {
  hasHelper: typeof core.isResumeMetadataLine === "function",
  metaFlags: caseLines.map(ln => core.isResumeMetadataLine(ln)),
  sampleZh: core.SAMPLE_RESUME,
  sampleJdZh: core.SAMPLE_JD,
  sampleEn: core.SAMPLE_RESUME_EN,
  sampleJdEn: core.SAMPLE_JD_EN,
  fitZh: core.analyzeOffline(core.SAMPLE_RESUME, core.SAMPLE_JD),
  fitEn: core.analyzeOffline(core.SAMPLE_RESUME_EN, core.SAMPLE_JD_EN),
  fitCustom: core.analyzeOffline(customResume, customJd),
  starZh: core.generateOfflineStarRewrites(core.SAMPLE_RESUME, ["LLM", "OKR"], "zh"),
  starEn: core.generateOfflineStarRewrites(core.SAMPLE_RESUME_EN, ["LLM", "OKR"], "en"),
  starCustom: core.generateOfflineStarRewrites(customResume, ["Docker", "Kubernetes"], "en")
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=True)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=True)
        else:
            self.skipTest("Neither node nor jsc available")

        js_out = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(js_out["hasHelper"])
        self.assertEqual(js_out["metaFlags"], [c[1] for c in metadata_cases])

        # Dual-engine parity on SAMPLE_RESUME, SAMPLE_RESUME_EN, and custom_resume
        for py_res, js_res, label in (
            (analyze_job_fit(js_out["sampleZh"], js_out["sampleJdZh"]), js_out["fitZh"], "SAMPLE_RESUME"),
            (analyze_job_fit(js_out["sampleEn"], js_out["sampleJdEn"]), js_out["fitEn"], "SAMPLE_RESUME_EN"),
            (analyze_job_fit(custom_resume, custom_jd), js_out["fitCustom"], "custom_resume"),
        ):
            self.assertEqual(py_res["fit_score"], js_res["fit_score"], f"fit_score mismatch on {label}")
            self.assertEqual(py_res["ats_pct"], js_res["ats_pct"], f"ats_pct mismatch on {label}")
            self.assertEqual(py_res["weak_bullets"], js_res["weak_bullets"], f"weak_bullets mismatch on {label}")

        # Built-in ZH sample: metadata lines excluded, real weak verb bullet still caught
        zh_flagged = [w["line"] for w in js_out["fitZh"]["weak_bullets"]]
        self.assertFalse(any("林晓明" in ln or "demo@example.com" in ln or "核心经历" in ln for ln in zh_flagged))
        self.assertTrue(any("负责 SaaS 增长" in ln for ln in zh_flagged))

        # Built-in EN sample: metadata & role/date headers excluded
        en_flagged = [w["line"] for w in js_out["fitEn"]["weak_bullets"]]
        for forbidden in (
            "Alex Chen",
            "alex.chen@example.com",
            "EXPERIENCE",
            "Senior Product Manager, CloudPulse SaaS (2022–Present)",
            "Product Manager, MetricFlow Analytics (2019–2022)",
        ):
            self.assertFalse(any(forbidden in ln for ln in en_flagged), f"Unexpected lint flag: {forbidden}")

        # STAR rewrites on EN sample must not rewrite role/date headers or contact lines
        en_star_origs = [item["original"] for item in js_out["starEn"]]
        self.assertTrue(en_star_origs)
        for orig in en_star_origs:
            self.assertNotIn("CloudPulse SaaS (2022–Present)", orig)
            self.assertNotIn("MetricFlow Analytics (2019–2022)", orig)
            self.assertNotIn("alex.chen@example.com", orig)
            self.assertNotIn("Alex Chen |", orig)

        # Custom resume: metadata excluded, unbulleted real narrative & weak bullets still detected
        custom_flagged = [w["line"] for w in js_out["fitCustom"]["weak_bullets"]]
        self.assertFalse(any("Zhang Wei" in ln or "zhang.wei@example.com" in ln or "CloudScale Inc" in ln for ln in custom_flagged))
        self.assertTrue(any("Responsible for maintaining legacy billing" in ln for ln in custom_flagged))
        self.assertTrue(any("负责后台权限系统日常维护" in ln for ln in custom_flagged))
        self.assertTrue(any("Architected internal observability dashboard" in ln for ln in custom_flagged))

    def test_pricing_faq_section_i18n_and_pro_status_logic(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. Strictly zero http:// or https:// strings in web/index.html
        self.assertNotIn("http://", html.lower())
        self.assertNotIn("https://", html.lower())

        # 2. Verify #pricingFaqSection has no-print and required sub-elements
        self.assertRegex(
            html,
            r'<section[^>]+id="pricingFaqSection"[^>]+class="[^"]*\bno-print\b[^"]*"',
        )
        for required_id in (
            'id="pricingFreeCard"',
            'id="pricingProCard"',
            'id="pricingProStatusBadge"',
            'id="btnPricingOpenLicense"',
            'id="faqList"',
        ):
            self.assertIn(required_id, html, f"Missing {required_id} in web/index.html")

        # 3. Verify node order: resultSection -> interviewCard -> starStudioCard -> shareCardStudio -> coverLetterCard -> atsPreview -> trackerSection -> pricingFaqSection
        ordered_ids = [
            'id="resultSection"',
            'id="interviewCard"',
            'id="starStudioCard"',
            'id="shareCardStudio"',
            'id="coverLetterCard"',
            'id="atsPreview"',
            'id="trackerSection"',
            'id="pricingFaqSection"',
        ]
        positions = [html.index(marker) for marker in ordered_ids]
        self.assertEqual(positions, sorted(positions), f"Unexpected section order: {positions}")

        # 4. Verify >= 4 native <details><summary> FAQ items inside #faqList
        faq_start = html.index('id="faqList"')
        faq_end = html.index("</section>", faq_start)
        faq_block = html[faq_start:faq_end]
        details_count = len(re.findall(r"<details\b", faq_block))
        summary_count = len(re.findall(r"<summary\b", faq_block))
        self.assertGreaterEqual(details_count, 4)
        self.assertEqual(details_count, summary_count)

        # 5. Extract all data-i18n keys inside #pricingFaqSection
        pricing_start = html.index('id="pricingFaqSection"')
        pricing_end = html.index("</section>", pricing_start)
        pricing_block = html[pricing_start:pricing_end]
        pricing_i18n_keys = sorted(set(re.findall(r'data-i18n="([^"]+)"', pricing_block)))
        self.assertGreaterEqual(len(pricing_i18n_keys), 20)

        # 6. Verify #btnPricingOpenLicense click handler opens #licenseModal
        self.assertIn('document.getElementById("btnPricingOpenLicense")', app_js)
        self.assertIn("openLicenseModal()", app_js)

        # 7. Run JS probe to verify symmetric I18N keys and dynamic Free/Pro state switching
        pro_key = generate_key("PRO")
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "const store = {};\n"
            "globalThis.localStorage = {\n"
            "  getItem: k => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),\n"
            "  setItem: (k, v) => { store[k] = String(v); },\n"
            "  removeItem: k => { delete store[k]; }\n"
            "};\n"
            "const makeEl = (id) => ({ id, textContent: '', innerHTML: '', className: '', hidden: false, value: '', style: {}, attrs: {}, children: [], "
            "setAttribute(k, v) { this.attrs[k] = v; }, getAttribute(k) { return this.attrs[k] || null; }, "
            "appendChild(c) { this.children.push(c); return c; }, addEventListener() {} });\n"
            "const els = {\n"
            "  planBadge: makeEl('planBadge'),\n"
            "  pricingProStatusBadge: makeEl('pricingProStatusBadge'),\n"
            "  btnPricingOpenLicense: makeEl('btnPricingOpenLicense'),\n"
            "  btnLangToggle: makeEl('btnLangToggle'),\n"
            "  resumeInput: makeEl('resumeInput'),\n"
            "  jdInput: makeEl('jdInput'),\n"
            "  resumeCount: makeEl('resumeCount'),\n"
            "  jdCount: makeEl('jdCount'),\n"
            "  resultSection: makeEl('resultSection'),\n"
            "  trackerList: makeEl('trackerList'),\n"
            "  trackerCountBadge: makeEl('trackerCountBadge')\n"
            "};\n"
            "els.resultSection.hidden = true;\n"
            "globalThis.document = {\n"
            "  documentElement: { lang: 'zh-CN' },\n"
            "  title: '',\n"
            "  createElement: tag => makeEl(tag),\n"
            "  getElementById: id => els[id] || null,\n"
            "  querySelectorAll: () => [],\n"
            "  addEventListener: () => {}\n"
            "};\n"
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + "\nconst core = globalThis.__OFFERFORGE_TEST__;\n"
            + f"const pricingKeys = {json.dumps(pricing_i18n_keys)};\n"
            + f"const proKey = {json.dumps(pro_key)};\n"
            + """
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();
const missingInZh = pricingKeys.filter(k => !Object.prototype.hasOwnProperty.call(core.I18N.zh, k));
const missingInEn = pricingKeys.filter(k => !Object.prototype.hasOwnProperty.call(core.I18N.en, k));

// Free state in ZH
core.applyLanguage("zh", false);
const freeZh = {
  badgeText: els.pricingProStatusBadge.textContent,
  badgeClass: els.pricingProStatusBadge.className,
  btnText: els.btnPricingOpenLicense.textContent,
  btnClass: els.btnPricingOpenLicense.className
};

// Free state in EN
core.applyLanguage("en", false);
const freeEn = {
  badgeText: els.pricingProStatusBadge.textContent,
  badgeClass: els.pricingProStatusBadge.className,
  btnText: els.btnPricingOpenLicense.textContent,
  btnClass: els.btnPricingOpenLicense.className
};

// Pro state in ZH and EN
globalThis.localStorage.setItem("offerforge_pro_key", proKey);
core.applyLanguage("zh", false);
const proZh = {
  badgeText: els.pricingProStatusBadge.textContent,
  badgeClass: els.pricingProStatusBadge.className,
  btnText: els.btnPricingOpenLicense.textContent,
  btnClass: els.btnPricingOpenLicense.className
};

core.applyLanguage("en", false);
const proEn = {
  badgeText: els.pricingProStatusBadge.textContent,
  badgeClass: els.pricingProStatusBadge.className,
  btnText: els.btnPricingOpenLicense.textContent,
  btnClass: els.btnPricingOpenLicense.className
};

const out = { zhKeys, enKeys, missingInZh, missingInEn, freeZh, freeEn, proZh, proEn };
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=True)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=True)
        else:
            self.skipTest("Neither node nor jsc available")

        data = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(data["zhKeys"], data["enKeys"], "I18N.zh and I18N.en keys must be 100% symmetric")
        self.assertEqual(data["missingInZh"], [])
        self.assertEqual(data["missingInEn"], [])

        # Free state checks
        self.assertEqual(data["freeZh"]["badgeClass"], "pill warn")
        self.assertEqual(data["freeZh"]["btnClass"], "btn btn-primary")
        self.assertIn("一次买断", data["freeZh"]["badgeText"])
        self.assertEqual(data["freeEn"]["badgeClass"], "pill warn")
        self.assertEqual(data["freeEn"]["btnClass"], "btn btn-primary")
        self.assertIn("One-Time", data["freeEn"]["badgeText"])

        # Pro state checks
        self.assertEqual(data["proZh"]["badgeClass"], "pill ok")
        self.assertEqual(data["proZh"]["btnClass"], "btn")
        self.assertIn("PRO", data["proZh"]["badgeText"])
        self.assertIn("已激活", data["proZh"]["btnText"])
        self.assertEqual(data["proEn"]["badgeClass"], "pill ok")
        self.assertEqual(data["proEn"]["btnClass"], "btn")
        self.assertIn("PRO", data["proEn"]["badgeText"])
        self.assertIn("Active", data["proEn"]["btnText"])

    def test_tracker_jd_snapshot_funnel_counts_and_backward_compat(self) -> None:
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;

// 1. jd_text persistence & 8000-char truncation + trim
const longJd = "   Senior Backend Engineer\\n" + "x".repeat(9000) + "   ";
const recLong = core.createTrackerRecord(longJd, { fit_score: 4.3, ats_pct: 84, missing_keywords: ["k8s", "grpc", "redis", "kafka", "go", "rust"] }, "saved");
const recNormal = core.createTrackerRecord("  Staff Frontend Engineer\\nReact TypeScript  ", { fit_score: 3.6, ats_pct: 72, missing_keywords: ["graphql"] }, "interview");

// 2. Legacy localStorage records without jd_text normalize safely to ""
const legacyRaw = [
  {
    id: "trk_legacy_1",
    roleTitle: "Legacy PM",
    status: "applied",
    fit_score: 3.9,
    ats_pct: 78,
    verdict_level: "moderate",
    missing_count: 2,
    missing_keywords: ["sql", "python"],
    note: "=HYPERLINK(bad)",
    created_at: "2026-01-01T00:00:00.000Z"
  },
  {
    id: "trk_legacy_2",
    roleTitle: "Legacy Offer",
    status: "offer",
    fit_score: 4.8,
    ats_pct: 92,
    verdict_level: "strong",
    missing_count: 0,
    missing_keywords: [],
    jd_text: "  " + "y".repeat(8500) + "  ",
    note: "",
    created_at: "2026-01-02T00:00:00.000Z"
  },
  {
    id: "trk_legacy_3",
    roleTitle: "Legacy Skipped",
    status: "skipped",
    fit_score: 1.9,
    ats_pct: 40,
    verdict_level: "skip",
    missing_count: 5,
    missing_keywords: ["java"],
    note: "",
    created_at: "2026-01-03T00:00:00.000Z"
  }
];
const normalizedLegacy = core.normalizeTrackerItems(legacyRaw);

// 3. getTrackerStatusCounts accuracy
const allItems = [recLong, recNormal, ...normalizedLegacy];
const counts = core.getTrackerStatusCounts(allItems);
const emptyCounts = core.getTrackerStatusCounts(null);

// 4. CSV export backward compatibility (same 8 columns + formula injection guard)
const csvZh = core.formatTrackerCsv(allItems, "zh");
const csvEn = core.formatTrackerCsv(allItems, "en");
const csvZhLines = csvZh.replace(/^\\uFEFF/, "").split("\\r\\n");
const csvEnLines = csvEn.replace(/^\\uFEFF/, "").split("\\r\\n");

// 5. I18N symmetry & new keys
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();
const newKeys = ["btnTrackerReload", "toastTrackerReloaded", "toastTrackerReloadNeedResume"];
const newKeysPresent = newKeys.every(k => typeof core.I18N.zh[k] === "string" && core.I18N.zh[k].length > 0 && typeof core.I18N.en[k] === "string" && core.I18N.en[k].length > 0);

const out = {
  longJdLen: recLong.jd_text.length,
  longJdStartsWith: recLong.jd_text.slice(0, 23),
  normalJdText: recNormal.jd_text,
  legacyMissingJd: normalizedLegacy[0].jd_text,
  legacyLongJdLen: normalizedLegacy[1].jd_text.length,
  counts,
  emptyCounts,
  csvZhHeaderCols: csvZhLines[0].split(",").length,
  csvEnHeaderCols: csvEnLines[0].split(",").length,
  csvFormulaGuarded: csvZh.includes("'=HYPERLINK(bad)"),
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  newKeysPresent,
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"Tracker upgrade JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertEqual(data["longJdLen"], 8000)
        self.assertEqual(data["longJdStartsWith"], "Senior Backend Engineer")
        self.assertEqual(data["normalJdText"], "Staff Frontend Engineer\nReact TypeScript")
        self.assertEqual(data["legacyMissingJd"], "")
        self.assertEqual(data["legacyLongJdLen"], 8000)
        self.assertEqual(
            data["counts"],
            {"all": 5, "saved": 1, "applied": 1, "interview": 1, "offer": 1, "skipped": 1},
        )
        self.assertEqual(
            data["emptyCounts"],
            {"all": 0, "saved": 0, "applied": 0, "interview": 0, "offer": 0, "skipped": 0},
        )
        self.assertEqual(data["csvZhHeaderCols"], 8)
        self.assertEqual(data["csvEnHeaderCols"], 8)
        self.assertTrue(data["csvFormulaGuarded"])
        self.assertTrue(data["i18nEqual"], "I18N.zh and I18N.en keys must be 100% symmetric")
        self.assertTrue(data["newKeysPresent"])

    def test_ats_structured_preview_parser_xss_safety_and_styles(self) -> None:
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")

        # 1. Static checks on app.js: renderAtsPreview exists, uses createElement/textContent only (no innerHTML),
        #    and is wired into renderResult, syncAtsPreviewIfOpen, btnPrintPdf, and resetDraftAnalysisState.
        self.assertIn("function parseAtsResumeBlocks(", app_js)
        self.assertIn("function renderAtsPreview(", app_js)
        fn_start = app_js.index("function renderAtsPreview(")
        fn_end = app_js.index("function lintResumeBullets(", fn_start)
        render_fn_body = app_js[fn_start:fn_end]
        self.assertIn("document.createElement", render_fn_body)
        self.assertIn("textContent", render_fn_body)
        self.assertNotIn("innerHTML", render_fn_body)
        self.assertGreaterEqual(app_js.count("renderAtsPreview("), 5)

        # 2. Static checks on styles.css: zero CDN links, semantic ATS classes, overflow protection, @media print rules
        self.assertNotIn("http://", css)
        self.assertNotIn("https://", css)
        self.assertNotIn("@import", css)
        self.assertRegex(css, r"\.card\s*\{[^}]*min-width\s*:\s*0\s*;")
        self.assertRegex(css, r"\.ats-sheet\s*\{[^}]*overflow-wrap\s*:\s*anywhere\s*;")
        self.assertRegex(css, r"\.ats-sheet\s*\{[^}]*word-break\s*:\s*break-word\s*;")

        for cls in (".ats-name", ".ats-contact", ".ats-section", ".ats-role", ".ats-bullets", ".ats-para"):
            self.assertIn(cls, css, f"Expected semantic ATS class {cls} in web/styles.css")

        print_idx = css.index("@media print")
        print_block = css[print_idx:]
        self.assertRegex(
            print_block,
            r"\.card\s*\{[^}]*border\s*:\s*0\s*;[^}]*border-radius\s*:\s*0\s*;[^}]*padding\s*:\s*0\s*;[^}]*box-shadow\s*:\s*none\s*;[^}]*background\s*:\s*transparent\s*;",
        )
        self.assertIn("break-after: avoid", print_block)
        for cls in (
            ".ats-sheet.preset-classic",
            ".ats-sheet.preset-modern",
            ".ats-sheet.preset-compact",
            ".ats-name",
            ".ats-contact",
            ".ats-section",
            ".ats-role",
            ".ats-bullets",
            ".ats-para",
        ):
            self.assertIn(cls, print_block, f"Expected {cls} inside @media print")

        # 3. Behavioral JS probe via Node or macOS jsc
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;

const zhSampleBlocks = core.parseAtsResumeBlocks(core.SAMPLE_RESUME);
const enSampleBlocks = core.parseAtsResumeBlocks(core.SAMPLE_RESUME_EN);
const emptyBlocks = core.parseAtsResumeBlocks("");
const spaceBlocks = core.parseAtsResumeBlocks("   \\n\\t  ");
const nullBlocks = core.parseAtsResumeBlocks(null);

const customZh = [
  "张三",
  "北京 | 138-0000-0000 | 6年经验",
  "工作经历：",
  "星云科技 高级前端工程师 (2021.06 - 至今)",
  "- 主导核心页面重构，首屏加载提速 40%。",
  "* 搭建组件库与自动化测试流程。",
  "• 优化构建链路，发布耗时缩短 50%。",
  "· 指导 3 名校招生完成项目落地。",
  "个人简介",
  "热爱工程效率与单栏可读性设计。"
].join("\\n");
const customZhBlocks = core.parseAtsResumeBlocks(customZh);

const noNameResume = [
  "EXPERIENCE",
  "- Built distributed cache handling 50k RPS"
].join("\\n");
const noNameBlocks = core.parseAtsResumeBlocks(noNameResume);

const xssResume = [
  '<script>alert("xss")</script>',
  'Email: <img src=x onerror=alert(1)>@example.com',
  'EXPERIENCE',
  '- Built <b onclick="evil()">XSS-safe</b> renderer'
].join("\\n");
const xssBlocks = core.parseAtsResumeBlocks(xssResume);

// Minimal DOM stub to verify renderAtsPreview only uses createElement + textContent (zero innerHTML)
let innerHtmlTouched = false;
function makeNode(tag) {
  const node = {
    tagName: tag.toUpperCase(),
    className: "",
    children: [],
    _text: "",
    get textContent() { return this._text; },
    set textContent(v) {
      this._text = String(v);
      if (this._text === "") this.children = [];
    },
    get innerHTML() { innerHtmlTouched = true; return ""; },
    set innerHTML(_) { innerHtmlTouched = true; },
    appendChild(child) { this.children.push(child); return child; }
  };
  return node;
}
globalThis.document = { createElement: tag => makeNode(tag) };
const container = makeNode("div");
core.renderAtsPreview(container, xssResume);

const renderedSummary = container.children.map(ch => ({
  tag: ch.tagName,
  cls: ch.className,
  text: ch.textContent,
  items: ch.children.map(li => ({ tag: li.tagName, text: li.textContent }))
}));

core.renderAtsPreview(container, "");
const clearedChildCount = container.children.length;

const out = {
  zhSampleTypes: zhSampleBlocks.map(b => b.type),
  zhSampleBulletCount: zhSampleBlocks.find(b => b.type === "bullets")?.items.length || 0,
  zhSampleFirstBullet: zhSampleBlocks.find(b => b.type === "bullets")?.items[0] || "",
  enSampleTypes: enSampleBlocks.map(b => b.type),
  enSampleRoles: enSampleBlocks.filter(b => b.type === "role").map(b => b.text),
  emptyLen: emptyBlocks.length,
  spaceLen: spaceBlocks.length,
  nullLen: nullBlocks.length,
  customZhTypes: customZhBlocks.map(b => b.type),
  customZhBullets: customZhBlocks.find(b => b.type === "bullets")?.items || [],
  customZhPara: customZhBlocks.find(b => b.type === "paragraph")?.text || "",
  noNameTypes: noNameBlocks.map(b => b.type),
  xssTypes: xssBlocks.map(b => b.type),
  xssNameText: xssBlocks[0] ? xssBlocks[0].text : "",
  innerHtmlTouched,
  renderedSummary,
  clearedChildCount
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"ATS structured preview JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        # Chinese sample
        self.assertEqual(data["zhSampleTypes"], ["name", "contact", "section", "bullets"])
        self.assertEqual(data["zhSampleBulletCount"], 3)
        self.assertFalse(data["zhSampleFirstBullet"].startswith("-"))

        # English sample
        self.assertEqual(
            data["enSampleTypes"],
            ["name", "contact", "section", "role", "bullets", "role", "bullets"],
        )
        self.assertEqual(len(data["enSampleRoles"]), 2)
        self.assertIn("CloudPulse SaaS", data["enSampleRoles"][0])

        # Empty / whitespace / null inputs
        self.assertEqual(data["emptyLen"], 0)
        self.assertEqual(data["spaceLen"], 0)
        self.assertEqual(data["nullLen"], 0)

        # Custom Chinese resume: pipe metadata after name, all 4 bullet markers merged, paragraph
        self.assertEqual(
            data["customZhTypes"],
            ["name", "contact", "section", "role", "bullets", "section", "paragraph"],
        )
        self.assertEqual(len(data["customZhBullets"]), 4)
        for item in data["customZhBullets"]:
            self.assertFalse(re.match(r"^[-*•·]", item), f"Bullet marker not stripped: {item}")
        self.assertEqual(data["customZhPara"], "热爱工程效率与单栏可读性设计。")

        # Resume starting with section heading does not misclassify it as name
        self.assertEqual(data["noNameTypes"], ["section", "bullets"])

        # XSS input: parsed as literal text and rendered via textContent without touching innerHTML
        self.assertEqual(data["xssTypes"], ["name", "contact", "section", "bullets"])
        self.assertEqual(data["xssNameText"], '<script>alert("xss")</script>')
        self.assertFalse(data["innerHtmlTouched"])
        self.assertEqual(len(data["renderedSummary"]), 4)
        self.assertEqual(data["renderedSummary"][0]["cls"], "ats-name")
        self.assertEqual(data["renderedSummary"][0]["text"], '<script>alert("xss")</script>')
        self.assertEqual(data["renderedSummary"][3]["tag"], "UL")
        self.assertEqual(data["renderedSummary"][3]["cls"], "ats-bullets")
        self.assertEqual(
            data["renderedSummary"][3]["items"][0]["text"],
            'Built <b onclick="evil()">XSS-safe</b> renderer',
        )
        self.assertEqual(data["clearedChildCount"], 0)

    def test_star_placeholders_inline_edit_and_revert_idempotency(self) -> None:
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        app_js = (Path(__file__).resolve().parents[1] / "web" / "app.js").read_text(encoding="utf-8")

        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;

// 1. findStarPlaceholders
const phZh = core.findStarPlaceholders("优化流程，推动指标提升 [X%]（或节省 [Y 小时/周]），再次提升 [X%] 并覆盖 [Y+] 场景。");
const phEn = core.findStarPlaceholders("Lift core KPIs by [X%] (saving [Y hrs/wk]) across [Y+] workflows.");
const phCleared = core.findStarPlaceholders("Lift core KPIs by 32% (saving 6 hrs/wk) across 10+ workflows using [YAML] and [Next.js] ([25%]).");
const phEmpty = core.findStarPlaceholders("");
const phNull = core.findStarPlaceholders(null);

// 2. revertRewriteInResume: replace rollback with indentation
const baseIndented = "Experience\\n  - Built backend APIs\\n  - Maintained docs";
const appliedIndented = core.applyRewriteToResume(baseIndented, "- Built backend APIs", "- Architected Go APIs lifting throughput by 35%");
const revertedIndented = core.revertRewriteInResume(appliedIndented, "- Built backend APIs", "- Architected Go APIs lifting throughput by 35%");
const revertedIndentedTwice = core.revertRewriteInResume(revertedIndented, "- Built backend APIs", "- Architected Go APIs lifting throughput by 35%");

// 3. revertRewriteInResume: append removal when original line did not exist
const baseAppend = "Summary\\n- Senior Engineer";
const appliedAppend = core.applyRewriteToResume(baseAppend, "", "- Delivered Kubernetes migration cutting latency by 40%");
const revertedAppend = core.revertRewriteInResume(appliedAppend, "", "- Delivered Kubernetes migration cutting latency by 40%");
const revertedAppendTwice = core.revertRewriteInResume(revertedAppend, "", "- Delivered Kubernetes migration cutting latency by 40%");

// 4. revertRewriteInResume: missing / empty appliedLine idempotency
const revertMissing = core.revertRewriteInResume(baseIndented, "- Built backend APIs", "- Nonexistent line");
const revertEmpty = core.revertRewriteInResume(baseIndented, "- Built backend APIs", "");

// 5. I18N symmetry & required keys
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();
const zhOnly = zhKeys.filter(k => !enKeys.includes(k));
const enOnly = enKeys.filter(k => !zhKeys.includes(k));

const out = {
  phZh,
  phEn,
  phCleared,
  phEmpty,
  phNull,
  baseIndented,
  appliedIndented,
  revertedIndented,
  revertedIndentedTwice,
  baseAppend,
  appliedAppend,
  revertedAppend,
  revertedAppendTwice,
  revertMissing,
  revertEmpty,
  zhOnly,
  enOnly,
  zhBtnApplied: core.I18N.zh.btnStarApplied,
  enBtnApplied: core.I18N.en.btnStarApplied,
  zhBtnUndo: core.I18N.zh.btnStarUndo,
  enBtnUndo: core.I18N.en.btnStarUndo,
  zhWarn: core.I18N.zh.starPlaceholderWarn,
  enWarn: core.I18N.en.starPlaceholderWarn,
  zhToastRevert: core.I18N.zh.toastStarReverted,
  enToastRevert: core.I18N.en.toastStarReverted,
  zhDeltaRevert: core.I18N.zh.starScoreDeltaRevertText,
  enDeltaRevert: core.I18N.en.starScoreDeltaRevertText
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"STAR placeholder/revert JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertEqual(data["phZh"], ["[X%]", "[Y 小时/周]", "[Y+]"])
        self.assertEqual(data["phEn"], ["[X%]", "[Y hrs/wk]", "[Y+]"])
        self.assertEqual(data["phCleared"], [])
        self.assertEqual(data["phEmpty"], [])
        self.assertEqual(data["phNull"], [])

        self.assertEqual(
            data["appliedIndented"],
            "Experience\n  - Architected Go APIs lifting throughput by 35%\n  - Maintained docs",
        )
        self.assertEqual(data["revertedIndented"], data["baseIndented"])
        self.assertEqual(data["revertedIndentedTwice"], data["baseIndented"])

        self.assertEqual(
            data["appliedAppend"],
            "Summary\n- Senior Engineer\n- Delivered Kubernetes migration cutting latency by 40%",
        )
        self.assertEqual(data["revertedAppend"], data["baseAppend"])
        self.assertEqual(data["revertedAppendTwice"], data["baseAppend"])

        self.assertEqual(data["revertMissing"], data["baseIndented"])
        self.assertEqual(data["revertEmpty"], data["baseIndented"])

        self.assertEqual(data["zhOnly"], [])
        self.assertEqual(data["enOnly"], [])
        self.assertEqual(data["zhBtnApplied"], "已应用")
        self.assertEqual(data["enBtnApplied"], "Applied")
        self.assertTrue(data["zhBtnUndo"])
        self.assertTrue(data["enBtnUndo"])
        self.assertIn("{placeholders}", data["zhWarn"])
        self.assertIn("{placeholders}", data["enWarn"])
        self.assertTrue(data["zhToastRevert"])
        self.assertTrue(data["enToastRevert"])
        self.assertTrue(data["zhDeltaRevert"])
        self.assertTrue(data["enDeltaRevert"])

    def test_render_star_rewrites_dom_inline_edit_badge_and_undo(self) -> None:
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        app_js = (Path(__file__).resolve().parents[1] / "web" / "app.js").read_text(encoding="utf-8")

        js_probe = (
            """
function makeEl(tag, id) {
  const listeners = {};
  const attrs = {};
  const el = {
    tagName: String(tag || "div").toUpperCase(),
    id: id || "",
    className: "",
    textContent: "",
    _innerHTML: "",
    get innerHTML() { return this._innerHTML; },
    set innerHTML(v) { this._innerHTML = String(v || ""); if (!this._innerHTML) this.children = []; },
    value: "",
    hidden: false,
    disabled: false,
    rows: 0,
    type: "",
    style: {},
    children: [],
    dataset: {},
    classList: {
      add() {},
      remove() {},
      toggle() {},
      contains() { return false; }
    },
    setAttribute(k, v) { attrs[k] = String(v); },
    getAttribute(k) { return attrs[k]; },
    appendChild(child) { this.children.push(child); return child; },
    addEventListener(ev, fn) {
      if (!listeners[ev]) listeners[ev] = [];
      listeners[ev].push(fn);
    },
    async trigger(ev) {
      for (const fn of (listeners[ev] || [])) {
        await fn({ target: this, preventDefault() {} });
      }
    }
  };
  return el;
}

const byId = {};
const ids = [
  "starRewriteList", "starScoreDelta", "resumeInput", "jdInput",
  "resumeCount", "jdCount", "toast"
];
for (const id of ids) byId[id] = makeEl("div", id);
byId["resumeInput"].value = "Experience\\n  - Built backend APIs\\n  - Maintained docs";
byId["jdInput"].value = "Looking for Go Kubernetes backend engineer";

globalThis.document = {
  getElementById(id) {
    if (!byId[id]) byId[id] = makeEl("div", id);
    return byId[id];
  },
  createElement(tag) { return makeEl(tag); },
  createDocumentFragment() { return makeEl("fragment"); },
  addEventListener() {},
  querySelectorAll() { return []; },
  querySelector() { return null; }
};
globalThis.window = {
  location: { protocol: "file:", hostname: "" },
  localStorage: { getItem() { return null; }, setItem() {} }
};
Object.defineProperty(globalThis, "navigator", { value: {}, configurable: true, writable: true });
if (typeof globalThis.setTimeout === "undefined") globalThis.setTimeout = () => 0;
if (typeof globalThis.clearTimeout === "undefined") globalThis.clearTimeout = () => {};
globalThis.__OFFERFORGE_TEST__ = true;
"""
            + app_js
            + """
(async () => {
  const core = globalThis.__OFFERFORGE_TEST__;
  const items = [
    {
      original: "- Built backend APIs",
      rewritten: "- Architected Go APIs lifting throughput by [X%]",
      addedKeywords: ["go"],
      applied: false
    },
    {
      original: "- Nonexistent bullet in resume",
      rewritten: "- Delivered Kubernetes rollout saving [Y hrs/wk]",
      addedKeywords: ["kubernetes"],
      applied: false
    }
  ];

  core.renderStarRewrites(items, "offline");
  const cards = byId["starRewriteList"].children;

  // Card 0: replace mode
  const c0 = cards[0];
  const c0PhPill = c0.children[2].children[2];
  const c0Textarea = c0.children[3];
  const c0ApplyBtn = c0.children[4].children[1];
  const c0UndoBtn = c0.children[4].children[2];

  const initPhHidden = c0PhPill.hidden;
  const initPhDisplay = c0PhPill.style.display;
  const initUndoHidden = c0UndoBtn.hidden;
  const initUndoDisplay = c0UndoBtn.style.display;
  const textareaRadius = c0Textarea.style.borderRadius;

  // Replace placeholder with real number -> badge must hide with style.display = "none"
  c0Textarea.value = "- Architected Go APIs lifting throughput by 38%";
  await c0Textarea.trigger("input");
  const clearedPhHidden = c0PhPill.hidden;
  const clearedPhDisplay = c0PhPill.style.display;

  // Apply replace-mode card
  await c0ApplyBtn.trigger("click");
  const afterApplyResume0 = byId["resumeInput"].value;
  const afterApplyDisabled0 = c0Textarea.disabled;
  const afterApplyUndoHidden0 = c0UndoBtn.hidden;
  const afterApplyUndoDisplay0 = c0UndoBtn.style.display;

  // Undo replace-mode card
  await c0UndoBtn.trigger("click");
  const afterUndoResume0 = byId["resumeInput"].value;
  const afterUndoDisabled0 = c0Textarea.disabled;
  const afterUndoHidden0 = c0UndoBtn.hidden;
  const afterUndoDisplay0 = c0UndoBtn.style.display;

  // Card 1: append mode (original line not in resume)
  const c1 = cards[1];
  const c1Textarea = c1.children[3];
  const c1ApplyBtn = c1.children[4].children[1];
  const c1UndoBtn = c1.children[4].children[2];
  c1Textarea.value = "- Delivered Kubernetes rollout saving 6 hrs/wk";
  await c1Textarea.trigger("input");

  const beforeAppendResume = byId["resumeInput"].value;
  await c1ApplyBtn.trigger("click");
  const afterAppendApplyResume = byId["resumeInput"].value;
  await c1UndoBtn.trigger("click");
  const afterAppendUndoResume = byId["resumeInput"].value;

  const out = {
    initPhHidden,
    initPhDisplay,
    initUndoHidden,
    initUndoDisplay,
    textareaRadius,
    clearedPhHidden,
    clearedPhDisplay,
    afterApplyResume0,
    afterApplyDisabled0,
    afterApplyUndoHidden0,
    afterApplyUndoDisplay0,
    afterUndoResume0,
    afterUndoDisabled0,
    afterUndoHidden0,
    afterUndoDisplay0,
    beforeAppendResume,
    afterAppendApplyResume,
    afterAppendUndoResume
  };
  if (typeof console !== "undefined" && console.log) {
    console.log(JSON.stringify(out));
  } else if (typeof print === "function") {
    print(JSON.stringify(out));
  }
})().catch(err => {
  const msg = String(err) + " | " + String(err && err.stack ? err.stack : "");
  if (typeof console !== "undefined" && console.error) console.error(msg);
  else if (typeof print === "function") print("ASYNC_ERR: " + msg);
});
if (typeof drainMicrotasks === "function") drainMicrotasks();
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"renderStarRewrites DOM probe failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        self.assertNotIn("ASYNC_ERR:", proc.stdout, proc.stdout)
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertFalse(data["initPhHidden"])
        self.assertEqual(data["initPhDisplay"], "")
        self.assertTrue(data["initUndoHidden"])
        self.assertEqual(data["initUndoDisplay"], "none")
        self.assertEqual(data["textareaRadius"], "10px")

        self.assertTrue(data["clearedPhHidden"])
        self.assertEqual(data["clearedPhDisplay"], "none")

        self.assertEqual(
            data["afterApplyResume0"],
            "Experience\n  - Architected Go APIs lifting throughput by 38%\n  - Maintained docs",
        )
        self.assertTrue(data["afterApplyDisabled0"])
        self.assertFalse(data["afterApplyUndoHidden0"])
        self.assertEqual(data["afterApplyUndoDisplay0"], "")

        self.assertEqual(
            data["afterUndoResume0"],
            "Experience\n  - Built backend APIs\n  - Maintained docs",
        )
        self.assertFalse(data["afterUndoDisabled0"])
        self.assertTrue(data["afterUndoHidden0"])
        self.assertEqual(data["afterUndoDisplay0"], "none")

        self.assertEqual(
            data["afterAppendApplyResume"],
            data["beforeAppendResume"] + "\n- Delivered Kubernetes rollout saving 6 hrs/wk",
        )
        self.assertEqual(data["afterAppendUndoResume"], data["beforeAppendResume"])

    def test_plural_matching_and_go_boundary_dual_engine_parity(self) -> None:
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"

        jd_plural = (
            "Requirements:\n"
            "- Build LLMs, Agents, REST APIs, and data pipelines for production.\n"
            "- Define OKRs, PRDs, KPIs, roadmaps, and Embeddings for search.\n"
            "- Lead go-to-market launches and DevOps / Redis / SaaS / Analytics.\n"
        )
        resume_singular = (
            "Alex Lin\n"
            "Email: alex@example.com\n"
            "Experience\n"
            "- Built LLM Agent backend and REST API with data pipeline throughput +40%.\n"
            "- Owned OKR, PRD, KPI, roadmap, and Embedding retrieval cutting latency 2x.\n"
            "- Shipped go-to-market launch with DevOps, Redis, SaaS, and Analytics saving $120k.\n"
        )
        jd_singular = (
            "Requirements:\n"
            "- Experience with LLM, Agent, REST API, data pipeline, OKR, PRD, KPI, roadmap, and Go.\n"
        )
        resume_plural = (
            "Alex Lin\n"
            "- Built LLMs, Agents, REST APIs, and data pipelines improving conversion +35%.\n"
            "- Tracked OKRs, PRDs, KPIs, and roadmaps delivering 3x efficiency and $80k revenue.\n"
            "- Handled gos and go-to-market campaigns.\n"
        )

        py_p2s = analyze_job_fit(resume_singular, jd_plural)
        py_s2p = analyze_job_fit(resume_plural, jd_singular)

        p2s_matched = [k.lower() for k in py_p2s["matched_keywords"]]
        for expected in ("llm", "agent", "rest api", "data pipeline", "okr", "prd", "kpi", "roadmap", "embeddings", "go-to-market"):
            self.assertIn(expected, p2s_matched)
        self.assertNotIn("go", p2s_matched)
        self.assertNotIn("go", [k.lower() for k in py_p2s["missing_keywords"]])
        # Must not duplicate plural tokens when singular known skill is already extracted
        for dup in ("llms", "agents", "okrs", "prds", "kpis", "apis", "pipelines"):
            self.assertNotIn(dup, p2s_matched)
            self.assertNotIn(dup, [k.lower() for k in py_p2s["missing_keywords"]])

        s2p_matched = [k.lower() for k in py_s2p["matched_keywords"]]
        s2p_missing = [k.lower() for k in py_s2p["missing_keywords"]]
        for expected in ("llm", "agent", "rest api", "data pipeline", "okr", "prd", "kpi", "roadmap"):
            self.assertIn(expected, s2p_matched)
        # "go" must NOT match "gos" or "go-to-market"
        self.assertIn("go", s2p_missing)
        self.assertNotIn("go", s2p_matched)

        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        app_js_exposed = app_js.replace(
            "  function analyzeOffline(resume, jd) {",
            "  globalThis.__analyzeOffline = analyzeOffline;\n  function analyzeOffline(resume, jd) {",
            1,
        )
        js_probe = (
            "const noop = () => {};\n"
            "const makeEl = () => ({ value: '', textContent: '', innerHTML: '', hidden: false, disabled: false, style: {}, dataset: {}, classList: { add: noop, remove: noop, toggle: noop, contains: () => false }, addEventListener: noop, setAttribute: noop, appendChild: noop, querySelectorAll: () => [], focus: noop });\n"
            "globalThis.window = globalThis;\n"
            "globalThis.document = { documentElement: { lang: 'zh-CN' }, title: '', getElementById: () => makeEl(), querySelector: () => makeEl(), querySelectorAll: () => [], createElement: () => makeEl(), addEventListener: noop };\n"
            "globalThis.localStorage = { getItem: () => null, setItem: noop, removeItem: noop };\n"
            "Object.defineProperty(globalThis, 'navigator', { value: { language: 'zh-CN' }, configurable: true, writable: true });\n"
            "globalThis.fetch = () => Promise.reject(new Error('offline'));\n"
            + app_js_exposed
            + "\nconst res = {\n"
            f"  p2s: globalThis.__analyzeOffline({json.dumps(resume_singular)}, {json.dumps(jd_plural)}),\n"
            f"  s2p: globalThis.__analyzeOffline({json.dumps(resume_plural)}, {json.dumps(jd_singular)})\n"
            "};\n"
            "if (typeof console !== 'undefined' && console.log) console.log(JSON.stringify(res));\n"
            "else if (typeof print === 'function') print(JSON.stringify(res));\n"
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"JS parity probe failed:\n{proc.stdout}\n{proc.stderr}")
        js_out = json.loads(proc.stdout.strip().splitlines()[-1])

        for label, py_res, js_res in (("p2s", py_p2s, js_out["p2s"]), ("s2p", py_s2p, js_out["s2p"])):
            self.assertEqual(py_res["fit_score"], js_res["fit_score"], label)
            self.assertEqual(py_res["ats_pct"], js_res["ats_pct"], label)
            self.assertEqual(py_res["matched_keywords"], js_res["matched_keywords"], label)
            self.assertEqual(py_res["missing_keywords"], js_res["missing_keywords"], label)
            self.assertEqual(py_res["metric_bullet_count"], js_res["metric_bullet_count"], label)

    def test_metadata_lines_excluded_from_metrics_and_cover_letter_highlights(self) -> None:
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"

        jd = "Senior Backend Engineer with Python, SQL, and Docker."
        resume = (
            "Taylor Chen\n"
            "Email: dev10k@example.com\n"
            "GitHub: https://github.com/app3x\n"
            "Phone: +86 138-0000-0000\n"
            "Address: 123 Market St, Shanghai\n"
            "2021.03 - 2024.06 Senior Backend Engineer @ Acme\n"
            "- Built Python and SQL services in Docker reducing latency by 42%.\n"
        )

        py_res = analyze_job_fit(resume, jd)
        # Only the 1 genuine bullet has a metric; dev10k@example.com & github.com/app3x must NOT count
        self.assertEqual(py_res["metric_bullet_count"], 1)

        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        app_js_exposed = app_js.replace(
            "  function analyzeOffline(resume, jd) {",
            "  globalThis.__analyzeOffline = analyzeOffline;\n  globalThis.__extractCoverLetterHighlights = extractCoverLetterHighlights;\n  function analyzeOffline(resume, jd) {",
            1,
        )
        js_probe = (
            "const noop = () => {};\n"
            "const makeEl = () => ({ value: '', textContent: '', innerHTML: '', hidden: false, disabled: false, style: {}, dataset: {}, classList: { add: noop, remove: noop, toggle: noop, contains: () => false }, addEventListener: noop, setAttribute: noop, appendChild: noop, querySelectorAll: () => [], focus: noop });\n"
            "globalThis.window = globalThis;\n"
            "globalThis.document = { documentElement: { lang: 'zh-CN' }, title: '', getElementById: () => makeEl(), querySelector: () => makeEl(), querySelectorAll: () => [], createElement: () => makeEl(), addEventListener: noop };\n"
            "globalThis.localStorage = { getItem: () => null, setItem: noop, removeItem: noop };\n"
            "Object.defineProperty(globalThis, 'navigator', { value: { language: 'zh-CN' }, configurable: true, writable: true });\n"
            "globalThis.fetch = () => Promise.reject(new Error('offline'));\n"
            + app_js_exposed
            + "\nconst res = {\n"
            f"  analysis: globalThis.__analyzeOffline({json.dumps(resume)}, {json.dumps(jd)}),\n"
            f"  highlights: globalThis.__extractCoverLetterHighlights({json.dumps(resume)}, 3)\n"
            "};\n"
            "if (typeof console !== 'undefined' && console.log) console.log(JSON.stringify(res));\n"
            "else if (typeof print === 'function') print(JSON.stringify(res));\n"
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"JS metadata/cover-letter probe failed:\n{proc.stdout}\n{proc.stderr}")
        js_out = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertEqual(js_out["analysis"]["metric_bullet_count"], 1)
        self.assertEqual(py_res["fit_score"], js_out["analysis"]["fit_score"])
        self.assertEqual(py_res["ats_pct"], js_out["analysis"]["ats_pct"])

        highlights = js_out["highlights"]
        self.assertEqual(len(highlights), 1)
        self.assertIn("reducing latency by 42%", highlights[0])
        joined = "\n".join(highlights)
        for forbidden in ("dev10k@example.com", "github.com/app3x", "138-0000-0000", "123 Market St", "2021.03 - 2024.06"):
            self.assertNotIn(forbidden, joined)

    def test_markdown_resume_dividers_headings_parity_ats_and_cover_letter(self) -> None:
        jd = (
            "Senior Product Manager & Data Lead with SQL, Python, C++, A/B testing, "
            "retention, and funnel optimization."
        )
        md_resume = (
            "# Alex Chen\n"
            "Email: alex.chen@example.com | [GitHub](https://github.com/alexchen)\n"
            "---\n"
            "## Professional Experience\n"
            "### Senior Engineer\n"
            "- **Owned** [SQL](https://example.com) & `Python` analytics in C++, lifting retention by 28% across 120k+ active users.\n"
            "- Led `A/B testing` funnel redesign across 3x traffic, unlocking $240k incremental ARR within two quarters.\n"
            "***\n"
            "**工作经历**\n"
            "___\n"
            "===\n"
            "- Built automated `SQL` data pipeline cutting query latency by 45% for core growth and product teams.\n"
        )
        plain_resume = (
            "Alex Chen\n"
            "Email: alex.chen@example.com | GitHub\n"
            "Professional Experience\n"
            "Senior Engineer\n"
            "- Owned SQL & Python analytics in C++, lifting retention by 28% across 120k+ active users.\n"
            "- Led A/B testing funnel redesign across 3x traffic, unlocking $240k incremental ARR within two quarters.\n"
            "工作经历\n"
            "- Built automated SQL data pipeline cutting query latency by 45% for core growth and product teams.\n"
        )

        custom_md_resume = (
            "**Alex Chen**\n"
            "Email: alex.chen@example.com\n"
            "---\n"
            "**Work Experience**:\n"
            "## Open Source Contributions & Talks\n"
            "### Core Platform Architecture & Reliability\n"
            "- **Owned** [SQL](https://example.com) & `Python` analytics in C++, lifting retention by 28% across 120k+ active users.\n"
            "**Key Achievements**\n"
            "- Led `A/B testing` funnel redesign across 3x traffic, unlocking $240k incremental ARR within two quarters.\n"
            "**开源项目**\n"
            "- Built automated `SQL` data pipeline cutting query latency by 45% for core growth and product teams.\n"
        )

        # 1. Python backend: dividers & Markdown headings (including custom ATX & bold headings) must not trigger weak_bullets or hurt quant_ratio
        py_md = analyze_job_fit(md_resume, jd)
        py_plain = analyze_job_fit(plain_resume, jd)
        py_custom = analyze_job_fit(custom_md_resume, jd)
        self.assertEqual(py_md["weak_bullets"], [])
        self.assertEqual(py_md["metric_bullet_count"], 3)
        self.assertEqual(py_md["fit_score"], py_plain["fit_score"])
        self.assertEqual(py_md["ats_pct"], py_plain["ats_pct"])
        self.assertEqual(py_custom["weak_bullets"], [])
        self.assertEqual(py_custom["metric_bullet_count"], 3)
        self.assertEqual(py_custom["fit_score"], py_plain["fit_score"])
        self.assertEqual(py_custom["ats_pct"], py_plain["ats_pct"])

        # 2. JS frontend parity + stripInlineMarkdown + parseAtsResumeBlocks + extractCandidateName + cover letter
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        # Verify renderAtsPreview never uses innerHTML
        render_fn_match = re.search(r"function renderAtsPreview\b[\s\S]*?\n  \}", app_js)
        self.assertIsNotNone(render_fn_match)
        self.assertNotIn("innerHTML", render_fn_match.group(0))

        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + f"""
const core = globalThis.__OFFERFORGE_TEST__;
const mdResume = {json.dumps(md_resume)};
const customMdResume = {json.dumps(custom_md_resume)};
const jd = {json.dumps(jd)};
const jsMd = core.analyzeOffline(mdResume, jd);
const jsCustom = core.analyzeOffline(customMdResume, jd);
const blocks = core.parseAtsResumeBlocks(mdResume);
const xssBlocks = core.parseAtsResumeBlocks("Jane Doe\\n- <script>alert(1)</script> & <b>bold</b>");
const stripped = core.stripInlineMarkdown("**Owned** [SQL](https://example.com) & `Python` in C++ <script>x</script>");
const nameBold = core.extractCandidateName("**Alex Chen**\\nEmail: a@b.com");
const nameUnder = core.extractCandidateName("__Alex Chen__ | Senior PM\\nEmail: a@b.com");
const nameHashBold = core.extractCandidateName("# **Alex Chen**\\nEmail: a@b.com");
const coverLetter = core.generateOfflineCoverLetter(
  "**Alex Chen**\\nEmail: alex@example.com\\n---\\n## Professional Experience\\n- **Owned** SQL analytics lifting retention by 28%.",
  jd,
  jsMd,
  {{ tone: "professional", lang: "en" }}
);
const out = {{
  jsMd: {{
    fit_score: jsMd.fit_score,
    ats_pct: jsMd.ats_pct,
    weak_bullets: jsMd.weak_bullets,
    metric_bullet_count: jsMd.metric_bullet_count
  }},
  jsCustom: {{
    fit_score: jsCustom.fit_score,
    ats_pct: jsCustom.ats_pct,
    weak_bullets: jsCustom.weak_bullets,
    metric_bullet_count: jsCustom.metric_bullet_count
  }},
  blocks,
  xssBlocks,
  stripped,
  nameBold,
  nameUnder,
  nameHashBold,
  coverLetter
}};
if (typeof console !== "undefined" && console.log) console.log(JSON.stringify(out));
else if (typeof print === "function") print(JSON.stringify(out));
"""
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"JS markdown probe failed:\n{proc.stderr}")
        js_out = json.loads(proc.stdout.strip().splitlines()[-1])

        # Dual-engine parity (built-in & custom ATX/bold headings)
        self.assertEqual(js_out["jsMd"]["fit_score"], py_md["fit_score"])
        self.assertEqual(js_out["jsMd"]["ats_pct"], py_md["ats_pct"])
        self.assertEqual(js_out["jsMd"]["weak_bullets"], [])
        self.assertEqual(js_out["jsMd"]["metric_bullet_count"], 3)
        self.assertEqual(js_out["jsCustom"]["fit_score"], py_custom["fit_score"])
        self.assertEqual(js_out["jsCustom"]["ats_pct"], py_custom["ats_pct"])
        self.assertEqual(js_out["jsCustom"]["weak_bullets"], [])
        self.assertEqual(js_out["jsCustom"]["metric_bullet_count"], 3)

        # stripInlineMarkdown preserves C++ and HTML angle brackets
        self.assertEqual(js_out["stripped"], "Owned SQL & Python in C++ <script>x</script>")

        # parseAtsResumeBlocks skips dividers & cleans headings/inline markdown
        blocks = js_out["blocks"]
        self.assertEqual(blocks[0], {"type": "name", "text": "Alex Chen"})
        self.assertEqual(blocks[1], {"type": "contact", "text": "Email: alex.chen@example.com | GitHub"})
        self.assertEqual(blocks[2], {"type": "section", "text": "Professional Experience"})
        self.assertEqual(blocks[3], {"type": "role", "text": "Senior Engineer"})
        self.assertEqual(blocks[4]["type"], "bullets")
        self.assertEqual(
            blocks[4]["items"][0],
            "Owned SQL & Python analytics in C++, lifting retention by 28% across 120k+ active users.",
        )
        self.assertEqual(blocks[5], {"type": "section", "text": "工作经历"})
        self.assertEqual(blocks[6]["type"], "bullets")
        self.assertEqual(
            blocks[6]["items"][0],
            "Built automated SQL data pipeline cutting query latency by 45% for core growth and product teams.",
        )
        # No divider tokens leaked into any block
        serialized_blocks = json.dumps(blocks, ensure_ascii=False)
        for divider in ("---", "***", "___", "==="):
            self.assertNotIn(divider, serialized_blocks)

        # XSS literal text preserved intact
        self.assertEqual(
            js_out["xssBlocks"][1]["items"][0],
            "<script>alert(1)</script> & <b>bold</b>",
        )

        # extractCandidateName & cover letter sign-off have no residual ** or __
        self.assertEqual(js_out["nameBold"], "Alex Chen")
        self.assertEqual(js_out["nameUnder"], "Alex Chen")
        self.assertEqual(js_out["nameHashBold"], "Alex Chen")
        self.assertIn("Dear Hiring Team,", js_out["coverLetter"])
        self.assertIn("Alex Chen", js_out["coverLetter"])
        self.assertNotIn("**Alex Chen**", js_out["coverLetter"])
        self.assertNotIn("Alex Chen**", js_out["coverLetter"])

    def test_resume_version_library_html_i18n_crud_and_dom_switch(self) -> None:
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. HTML structure & zero external links
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)

        resume_head_idx = html.index('data-i18n="resumeHeading"')
        bar_idx = html.index('id="resumeVersionBar"')
        resume_input_idx = html.index('id="resumeInput"')
        self.assertLess(resume_head_idx, bar_idx)
        self.assertLess(bar_idx, resume_input_idx)

        self.assertRegex(html, r'<div[^>]*id="resumeVersionBar"[^>]*flex-wrap:\s*wrap')
        for required_id in (
            'id="resumeVersionBar"',
            'id="resumeVersionSelect"',
            'id="resumeVersionName"',
            'id="btnSaveResumeVersion"',
            'id="btnDeleteResumeVersion"',
        ):
            self.assertIn(required_id, html)
        self.assertRegex(html, r'<input[^>]*id="resumeVersionName"[^>]*maxlength="40"')

        # 2. All resume-version i18n keys present in both zh & en
        rv_i18n_keys = [
            "resumeVersionSelectAria",
            "resumeVersionSelectEmpty",
            "resumeVersionSelectPlaceholder",
            "resumeVersionNamePlaceholder",
            "btnSaveResumeVersion",
            "btnDeleteResumeVersion",
            "toastResumeVersionNeedContent",
            "toastResumeVersionSaved",
            "toastResumeVersionUpdated",
            "toastResumeVersionLoaded",
            "toastResumeVersionDeleted",
            "toastResumeVersionSelectFirst",
        ]
        for key in rv_i18n_keys:
            matches = re.findall(rf"\b{re.escape(key)}\s*:", app_js)
            self.assertGreaterEqual(len(matches), 2, f"Missing zh/en pair for resume version key: {key}")

        # 3. Node / macOS JSC behavioral tests (pure functions + corrupt storage + DOM switch/save/delete)
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "const store = Object.create(null);\n"
            "globalThis.localStorage = {\n"
            "  getItem: k => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),\n"
            "  setItem: (k, v) => { store[k] = String(v); },\n"
            "  removeItem: k => { delete store[k]; }\n"
            "};\n"
            "const listeners = Object.create(null);\n"
            "function makeEl(tag, id) {\n"
            "  const el = {\n"
            "    tagName: (tag || 'DIV').toUpperCase(),\n"
            "    id: id || '',\n"
            "    value: '',\n"
            "    textContent: '',\n"
            "    innerHTML: '',\n"
            "    hidden: false,\n"
            "    disabled: false,\n"
            "    style: {},\n"
            "    dataset: {},\n"
            "    attrs: {},\n"
            "    children: [],\n"
            "    classList: {\n"
            "      _set: new Set(),\n"
            "      add(c) { this._set.add(c); },\n"
            "      remove(c) { this._set.delete(c); },\n"
            "      toggle(c, f) { if (f === undefined) { if (this._set.has(c)) this._set.delete(c); else this._set.add(c); } else if (f) this._set.add(c); else this._set.delete(c); },\n"
            "      contains(c) { return this._set.has(c); }\n"
            "    },\n"
            "    _listeners: {},\n"
            "    addEventListener(ev, fn) { (this._listeners[ev] = this._listeners[ev] || []).push(fn); },\n"
            "    dispatch(ev, extra) { (this._listeners[ev] || []).forEach(fn => fn(extra || { target: this, preventDefault() {} })); },\n"
            "    setAttribute(k, v) { this.attrs[k] = String(v); },\n"
            "    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },\n"
            "    appendChild(child) { this.children.push(child); child.parentNode = this; return child; },\n"
            "    insertBefore(child) { this.children.unshift(child); child.parentNode = this; return child; },\n"
            "    querySelectorAll() { return []; },\n"
            "    focus() {}\n"
            "  };\n"
            "  Object.defineProperty(el, 'textContent', {\n"
            "    get() { return el._text || ''; },\n"
            "    set(v) { el._text = String(v); if (v === '') el.children = []; }\n"
            "  });\n"
            "  return el;\n"
            "}\n"
            "const byId = Object.create(null);\n"
            "const getEl = id => {\n"
            "  if (!byId[id]) byId[id] = makeEl('DIV', id);\n"
            "  return byId[id];\n"
            "};\n"
            "getEl('resultSection').hidden = false;\n"
            "getEl('atsPreview').parentNode = makeEl('ARTICLE', 'atsCard');\n"
            "globalThis.window = globalThis;\n"
            "globalThis.setTimeout = () => 1;\n"
            "globalThis.clearTimeout = () => {};\n"
            "Object.defineProperty(globalThis, 'navigator', { value: { language: 'zh-CN' }, configurable: true, writable: true });\n"
            "globalThis.fetch = () => Promise.reject(new Error('offline'));\n"
            "globalThis.document = {\n"
            "  documentElement: { lang: 'zh-CN' },\n"
            "  title: '',\n"
            "  getElementById: getEl,\n"
            "  querySelector: () => null,\n"
            "  querySelectorAll: () => [],\n"
            "  createElement: tag => makeEl(tag, ''),\n"
            "  addEventListener: (ev, fn) => { (listeners[ev] = listeners[ev] || []).push(fn); }\n"
            "};\n"
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();

// A. Pure function tests
const normNull = core.normalizeResumeVersions(null);
const normObj = core.normalizeResumeVersions({ a: 1 });
const normDirty = core.normalizeResumeVersions([
  null,
  123,
  { id: "bad1", name: "   ", content: "has content" },
  { id: "bad2", name: "NoContent", content: "   " },
  { id: "v1", name: "Master", content: "Resume A", updated_at: "2026-12-01T01:00:00.000Z" },
  { id: "v1_dup_name", name: "master", content: "Resume A dup", updated_at: "2026-12-01T01:01:00.000Z" },
  { name: "NoId", content: "Resume B" }
]);

// Empty content returns original list unchanged
const emptyUpsert = core.upsertResumeVersion(normDirty, "ShouldIgnore", "   \\n  ");

// Upsert new + overwrite same name & move to top
let list = core.upsertResumeVersion([], "母版", "林晓明\\n- 主导增长留存 +24%");
const masterId = list[0].id;
list = core.upsertResumeVersion(list, "后端定向", "张伟\\n- 主导 Go 微服务性能优化 40%");
const backendId = list[0].id;
list = core.upsertResumeVersion(list, "母版", "林晓明\\n- 更新后的母版简历，留存 +35%");
const topAfterOverwrite = list[0];
const countAfterOverwrite = list.length;

// Cap at MAX_RESUME_VERSIONS (10)
let capped = [];
for (let i = 1; i <= 12; i += 1) {
  capped = core.upsertResumeVersion(capped, "Ver " + i, "Content " + i);
}
const cappedNames = capped.map(v => v.name);

// Delete version
const afterDelete = core.deleteResumeVersion(list, backendId);
const afterDeleteMissing = core.deleteResumeVersion(afterDelete, "nonexistent");

// suggestResumeVersionName checks
const sugCandidateZh = core.suggestResumeVersionName("林晓明 | Senior Product Manager\\nEmail: demo@example.com", "zh");
const sugCandidateEn = core.suggestResumeVersionName("# **Alex Chen**\\nEmail: alex@example.com", "en");
const sugFirstLine = core.suggestResumeVersionName("Senior Backend Engineer — Go & K8s\\n- Built microservices", "en");
const sugFallbackZh = core.suggestResumeVersionName("Email: a@b.com\\n---", "zh");
const sugFallbackEn = core.suggestResumeVersionName("   ", "en");

// Corrupt localStorage resilience
store[core.RESUME_VERSIONS_STORAGE_KEY] = "{corrupt-json";
const loadedCorrupt = core.loadResumeVersions();
delete store[core.RESUME_VERSIONS_STORAGE_KEY];

// B. DOM interaction test: save -> save 2nd -> switch back to 1st -> delete
(listeners["DOMContentLoaded"] || []).forEach(fn => fn());

const rEl = getEl("resumeInput");
const nameEl = getEl("resumeVersionName");
const selectEl = getEl("resumeVersionSelect");
const btnSave = getEl("btnSaveResumeVersion");
const btnDelete = getEl("btnDeleteResumeVersion");
const resumeCountEl = getEl("resumeCount");
const atsPreviewEl = getEl("atsPreview");
const toastEl = getEl("toast");

// Save with empty resume -> blocked
rEl.value = "   ";
btnSave.dispatch("click");
const toastEmptySave = toastEl.textContent;
const countAfterEmptySave = core.loadResumeVersions().length;

// Save version 1 ("母版")
rEl.value = "林晓明 | 产品经理\\n- 主导核心留存提升 28%";
nameEl.value = "母版";
btnSave.dispatch("click");
const v1SavedList = core.loadResumeVersions();
const v1Id = v1SavedList[0].id;
const toastAfterSave1 = toastEl.textContent;

// Save version 2 ("AI产品")
rEl.value = "林晓明 | AI Product Manager\\n- 落地 LLM Agent 提效 3x";
nameEl.value = "AI产品";
btnSave.dispatch("click");
const v2SavedList = core.loadResumeVersions();
const optionCountAfter2 = selectEl.children.length;
const deleteDisabledAfterSave = btnDelete.disabled;

// Switch dropdown to version 1 ("母版")
selectEl.value = v1Id;
selectEl.dispatch("change");
const resumeAfterSwitch = rEl.value;
const nameAfterSwitch = nameEl.value;
const counterAfterSwitch = resumeCountEl.textContent;
const draftAfterSwitch = store["offerforge_draft_resume"];
const atsPreviewChildrenAfterSwitch = atsPreviewEl.children.length;
const toastAfterSwitch = toastEl.textContent;

// Delete version 1 ("母版")
btnDelete.dispatch("click");
const listAfterDomDelete = core.loadResumeVersions();
const deleteDisabledAfterDelete = btnDelete.disabled;
const toastAfterDelete = toastEl.textContent;

const out = {
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  zhOnly: zhKeys.filter(k => !enKeys.includes(k)),
  enOnly: enKeys.filter(k => !zhKeys.includes(k)),
  storageKey: core.RESUME_VERSIONS_STORAGE_KEY,
  maxVersions: core.MAX_RESUME_VERSIONS,
  normNullLen: normNull.length,
  normObjLen: normObj.length,
  normDirtyNames: normDirty.map(v => v.name),
  normDirtyIdsPresent: normDirty.every(v => Boolean(v.id)),
  emptyUpsertLen: emptyUpsert.length,
  masterIdPreserved: topAfterOverwrite.id === masterId,
  topAfterOverwriteName: topAfterOverwrite.name,
  topAfterOverwriteContent: topAfterOverwrite.content,
  countAfterOverwrite,
  cappedLen: capped.length,
  cappedFirst: cappedNames[0],
  cappedLast: cappedNames[cappedNames.length - 1],
  afterDeleteLen: afterDelete.length,
  afterDeleteMissingLen: afterDeleteMissing.length,
  sugCandidateZh,
  sugCandidateEn,
  sugFirstLine,
  sugFallbackZh,
  sugFallbackEn,
  loadedCorruptLen: loadedCorrupt.length,
  toastEmptySave,
  countAfterEmptySave,
  toastAfterSave1,
  v2Count: v2SavedList.length,
  optionCountAfter2,
  deleteDisabledAfterSave,
  resumeAfterSwitch,
  nameAfterSwitch,
  counterAfterSwitch,
  draftAfterSwitch,
  atsPreviewChildrenAfterSwitch,
  toastAfterSwitch,
  listAfterDomDeleteNames: listAfterDomDelete.map(v => v.name),
  deleteDisabledAfterDelete,
  toastAfterDelete
};
if (typeof console !== "undefined" && console.log) console.log(JSON.stringify(out));
else if (typeof print === "function") print(JSON.stringify(out));
"""
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"Resume version JS probe failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(data["i18nEqual"], f"I18N mismatch: zhOnly={data['zhOnly']} enOnly={data['enOnly']}")
        self.assertEqual(data["storageKey"], "offerforge_resume_versions")
        self.assertEqual(data["maxVersions"], 10)
        self.assertEqual(data["normNullLen"], 0)
        self.assertEqual(data["normObjLen"], 0)
        self.assertEqual(data["normDirtyNames"], ["Master", "NoId"])
        self.assertTrue(data["normDirtyIdsPresent"])
        self.assertEqual(data["emptyUpsertLen"], 2)

        self.assertTrue(data["masterIdPreserved"])
        self.assertEqual(data["topAfterOverwriteName"], "母版")
        self.assertIn("留存 +35%", data["topAfterOverwriteContent"])
        self.assertEqual(data["countAfterOverwrite"], 2)

        self.assertEqual(data["cappedLen"], 10)
        self.assertEqual(data["cappedFirst"], "Ver 12")
        self.assertEqual(data["cappedLast"], "Ver 3")

        self.assertEqual(data["afterDeleteLen"], 1)
        self.assertEqual(data["afterDeleteMissingLen"], 1)

        self.assertEqual(data["sugCandidateZh"], "林晓明")
        self.assertEqual(data["sugCandidateEn"], "Alex Chen")
        self.assertEqual(data["sugFirstLine"], "Senior Backend Engineer")
        self.assertRegex(data["sugFallbackZh"], r"^简历版本 \d{2}-\d{2} \d{2}:\d{2}$")
        self.assertRegex(data["sugFallbackEn"], r"^Resume \d{2}-\d{2} \d{2}:\d{2}$")
        self.assertEqual(data["loadedCorruptLen"], 0)

        self.assertIn("简历内容", data["toastEmptySave"])
        self.assertEqual(data["countAfterEmptySave"], 0)
        self.assertIn("母版", data["toastAfterSave1"])
        self.assertEqual(data["v2Count"], 2)
        # 1 placeholder option + 2 saved version options
        self.assertEqual(data["optionCountAfter2"], 3)
        self.assertFalse(data["deleteDisabledAfterSave"])

        expected_switched_resume = "林晓明 | 产品经理\n- 主导核心留存提升 28%"
        self.assertEqual(data["resumeAfterSwitch"], expected_switched_resume)
        self.assertEqual(data["nameAfterSwitch"], "母版")
        self.assertEqual(data["counterAfterSwitch"], f"{len(expected_switched_resume)} 字")
        self.assertEqual(data["draftAfterSwitch"], expected_switched_resume)
        self.assertGreater(data["atsPreviewChildrenAfterSwitch"], 0)
        self.assertIn("母版", data["toastAfterSwitch"])

        self.assertEqual(data["listAfterDomDeleteNames"], ["AI产品"])
        self.assertTrue(data["deleteDisabledAfterDelete"])
        self.assertIn("母版", data["toastAfterDelete"])

    def test_ats_preflight_report_plain_text_export_and_ui_bar(self) -> None:
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
        pro_key = generate_key("PRO")

        # 1. Static CSS checks: zero external links, preflight bar responsive rules, @media print intact
        self.assertNotIn("http://", css)
        self.assertNotIn("https://", css)
        self.assertNotIn("@import", css)
        self.assertIn(".ats-preflight-bar", css)
        self.assertIn(".ats-preflight-pills", css)
        self.assertIn(".ats-preflight-actions", css)
        self.assertRegex(css, r"\.ats-preflight-bar\s*\{[^}]*flex-wrap\s*:\s*wrap\s*;")
        self.assertRegex(css, r"\.ats-preflight-bar\s*\{[^}]*max-width\s*:\s*100%\s*;")
        print_block = css[css.index("@media print"):]
        self.assertIn(".no-print { display: none !important; }", print_block)
        self.assertIn(".ats-sheet.preset-compact", print_block)

        # 2. Behavioral JS + DOM probe
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            f"const PRO_KEY = {json.dumps(pro_key)};\n"
            + """
const storageMap = new Map();
globalThis.localStorage = {
  getItem(k) { return storageMap.has(k) ? storageMap.get(k) : null; },
  setItem(k, v) { storageMap.set(k, String(v)); },
  removeItem(k) { storageMap.delete(k); }
};

function makeClassList(owner) {
  return {
    add(c) {
      const set = new Set(String(owner.className || "").split(/\\s+/).filter(Boolean));
      set.add(c);
      owner.className = Array.from(set).join(" ");
    },
    remove(c) {
      const set = new Set(String(owner.className || "").split(/\\s+/).filter(Boolean));
      set.delete(c);
      owner.className = Array.from(set).join(" ");
    },
    toggle(c, force) {
      const set = new Set(String(owner.className || "").split(/\\s+/).filter(Boolean));
      const has = set.has(c);
      const next = force === undefined ? !has : Boolean(force);
      if (next) set.add(c);
      else set.delete(c);
      owner.className = Array.from(set).join(" ");
      return next;
    },
    contains(c) {
      return String(owner.className || "").split(/\\s+/).filter(Boolean).includes(c);
    }
  };
}

const byId = {};
let lastDownloaded = null;
let lastCopied = "";
let printCount = 0;

function makeEl(tag, id) {
  const listeners = {};
  const attrs = {};
  const el = {
    tagName: String(tag || "div").toUpperCase(),
    _id: id || "",
    get id() { return this._id; },
    set id(v) {
      this._id = String(v || "");
      if (this._id) byId[this._id] = this;
    },
    className: "",
    textContent: "",
    _innerHTML: "",
    get innerHTML() { return this._innerHTML; },
    set innerHTML(v) { this._innerHTML = String(v || ""); if (!this._innerHTML) this.children = []; },
    value: "",
    hidden: false,
    disabled: false,
    type: "",
    href: "",
    download: "",
    style: {},
    children: [],
    parentNode: null,
    setAttribute(k, v) { attrs[k] = String(v); },
    getAttribute(k) { return attrs[k]; },
    appendChild(child) {
      child.parentNode = this;
      this.children.push(child);
      if (child.id) byId[child.id] = child;
      return child;
    },
    removeChild(child) {
      const idx = this.children.indexOf(child);
      if (idx !== -1) this.children.splice(idx, 1);
      return child;
    },
    insertBefore(newNode, refNode) {
      newNode.parentNode = this;
      const idx = this.children.indexOf(refNode);
      if (idx === -1) this.children.push(newNode);
      else this.children.splice(idx, 0, newNode);
      if (newNode.id) byId[newNode.id] = newNode;
      return newNode;
    },
    addEventListener(ev, fn) {
      if (!listeners[ev]) listeners[ev] = [];
      listeners[ev].push(fn);
    },
    click() {
      if (this.tagName === "A" && this.download) {
        lastDownloaded = { filename: this.download, href: this.href };
      }
      for (const fn of (listeners["click"] || [])) {
        fn({ target: this, preventDefault() {} });
      }
    },
    trigger(ev) {
      for (const fn of (listeners[ev] || [])) {
        fn({ target: this, preventDefault() {} });
      }
    }
  };
  el.classList = makeClassList(el);
  if (el._id) byId[el._id] = el;
  return el;
}

const bodyEl = makeEl("body", "body");
const atsCard = makeEl("article", "atsCard");
const atsPreview = makeEl("div", "atsPreview");
atsCard.appendChild(atsPreview);
const resultSection = makeEl("section", "resultSection");
resultSection.hidden = false;
resultSection.appendChild(atsCard);

const requiredIds = [
  "resumeInput", "jdInput", "resumeCount", "jdCount", "toast",
  "planBadge", "licenseModal", "licenseInput", "btnPrintPdf",
  "btnLangToggle", "pricingProStatusBadge", "btnPricingOpenLicense"
];
for (const id of requiredIds) makeEl("div", id);

const docListeners = {};
globalThis.document = {
  documentElement: { lang: "zh-CN" },
  title: "",
  body: bodyEl,
  getElementById(id) { return byId[id] || null; },
  createElement(tag) { return makeEl(tag); },
  querySelectorAll(sel) {
    const out = [];
    const walk = node => {
      if (!node || !Array.isArray(node.children)) return;
      for (const ch of node.children) {
        if (sel === "[data-ats-preset]" && ch.getAttribute && ch.getAttribute("data-ats-preset")) out.push(ch);
        if (sel === "[data-i18n]" && ch.getAttribute && ch.getAttribute("data-i18n")) out.push(ch);
        if (sel === "[data-i18n-placeholder]" && ch.getAttribute && ch.getAttribute("data-i18n-placeholder")) out.push(ch);
        walk(ch);
      }
    };
    walk(resultSection);
    return out;
  },
  addEventListener(ev, fn) {
    if (!docListeners[ev]) docListeners[ev] = [];
    docListeners[ev].push(fn);
  }
};
globalThis.window = {
  location: { protocol: "file:", hostname: "" },
  localStorage: globalThis.localStorage,
  print() { printCount += 1; }
};
Object.defineProperty(globalThis, "navigator", {
  value: {
    clipboard: {
      writeText(text) {
        lastCopied = String(text);
        return Promise.resolve();
      }
    }
  },
  configurable: true,
  writable: true
});
globalThis.Blob = class Blob {
  constructor(parts) { this.text = (parts || []).join(""); }
};
let lastBlobText = "";
globalThis.URL = {
  createObjectURL(blob) { lastBlobText = blob && blob.text ? blob.text : ""; return "blob:mock"; },
  revokeObjectURL() {}
};
if (typeof globalThis.setTimeout === "undefined") globalThis.setTimeout = () => 0;
if (typeof globalThis.clearTimeout === "undefined") globalThis.clearTimeout = () => {};
globalThis.__OFFERFORGE_TEST__ = true;
"""
            + app_js
            + """
(async () => {
  const core = globalThis.__OFFERFORGE_TEST__;

  // 1. I18N symmetry
  const zhKeys = Object.keys(core.I18N.zh).sort();
  const enKeys = Object.keys(core.I18N.en).sort();
  const i18nEqual = JSON.stringify(zhKeys) === JSON.stringify(enKeys);

  // 2. buildAtsPreflightReport across empty, 1-page, and multi-page resumes + 3 presets
  const emptyReport = core.buildAtsPreflightReport("", "classic");
  const sampleReportClassic = core.buildAtsPreflightReport(core.SAMPLE_RESUME_EN, "classic");

  const longBullets = [];
  for (let i = 1; i <= 15; i += 1) {
    longBullets.push("- Led cross-functional SaaS growth experiment #" + i + " across onboarding, funnel analytics, and pricing workflows, lifting 30-day retention by " + (10 + i) + "% and ARR by $" + (20 * i) + "k.");
  }
  const longResume = [
    "Alex Chen | Senior Product Manager",
    "Email: alex.chen@example.com | LinkedIn: linkedin.com/in/alexchen",
    "EXPERIENCE",
    "Senior Product Manager, CloudPulse SaaS (2022-Present)",
    ...longBullets.slice(0, 6),
    "Product Manager, MetricFlow Analytics (2019-2022)",
    ...longBullets.slice(6, 11),
    "PROJECTS",
    "AI Workflow Platform (2023-2024)",
    ...longBullets.slice(11)
  ].join("\\n");

  const longClassic = core.buildAtsPreflightReport(longResume, "classic");
  const longModern = core.buildAtsPreflightReport(longResume, "modern");
  const longCompact = core.buildAtsPreflightReport(longResume, "compact");

  const placeholderNoContactResume = [
    "Zhang San",
    "EXPERIENCE",
    "- Drove funnel redesign lifting conversion by [X%] and saving [Y hrs/wk].",
    "* Built automated pipeline across [Y+] workflows."
  ].join("\\n");
  const phReport = core.buildAtsPreflightReport(placeholderNoContactResume, "classic");

  // 3. formatAtsPlainText
  const messyResume = [
    "**Alex Chen**",
    "Email: alex@example.com",
    "## EXPERIENCE",
    "Senior PM, Acme (2021-Present)",
    "* Built **SQL** funnel lifting retention +24%.",
    "• Shipped [OfferForge](https://example.com) single-column export.",
    "· Mentored 3 junior PMs."
  ].join("\\n");
  const plainText = core.formatAtsPlainText(messyResume);
  const plainEmpty = core.formatAtsPlainText("   ");

  // 4. formatResumeExportFilename safety
  const fnZh = core.formatResumeExportFilename(core.SAMPLE_RESUME, "zh");
  const fnEn = core.formatResumeExportFilename(core.SAMPLE_RESUME_EN, "en");
  const fnTraversal = core.formatResumeExportFilename("../../etc/passwd\\nEXPERIENCE\\n- Built API", "en");
  const fnSymbols = core.formatResumeExportFilename("../../../\\\\:*?\\"<>|\\nEXPERIENCE\\n- Built API", "zh");
  const fnEmptyEn = core.formatResumeExportFilename("", "en");

  // 5. Mount preflight bar & test DOM states + preset switching + copy/download/PDF quota
  core.applyLanguage("zh", false);
  const bar = core.mountAtsPreflightBar();
  const barClass = bar ? bar.className : "";
  const barBeforePreview = atsCard.children.indexOf(bar) < atsCard.children.indexOf(atsPreview);

  byId["resumeInput"].value = placeholderNoContactResume;
  core.renderAtsPreflightBar(placeholderNoContactResume);
  const stateWithPhAndNoContact = {
    pageClass: byId["atsPageEstimatePill"].className,
    pageText: byId["atsPageEstimatePill"].textContent,
    phHidden: byId["atsPlaceholderPill"].hidden,
    phClass: byId["atsPlaceholderPill"].className,
    phText: byId["atsPlaceholderPill"].textContent,
    contactHidden: byId["atsContactWarnPill"].hidden,
    contactClass: byId["atsContactWarnPill"].className
  };

  // Switch to longResume and compare classic vs compact pill state
  byId["resumeInput"].value = longResume;
  core.applyAtsPreset("classic", false);
  const stateLongClassic = {
    pageClass: byId["atsPageEstimatePill"].className,
    pageText: byId["atsPageEstimatePill"].textContent,
    phHidden: byId["atsPlaceholderPill"].hidden,
    contactHidden: byId["atsContactWarnPill"].hidden
  };
  core.applyAtsPreset("compact", false);
  const stateLongCompact = {
    pageClass: byId["atsPageEstimatePill"].className,
    pageText: byId["atsPageEstimatePill"].textContent
  };

  // Language switch to EN updates preflight pills
  core.applyLanguage("en", false);
  const stateLongCompactEn = byId["atsPageEstimatePill"].textContent;

  // Quick Copy Plain Text
  byId["resumeInput"].value = messyResume;
  byId["btnCopyAtsPlain"].click();
  await Promise.resolve();
  await Promise.resolve();
  await Promise.resolve();
  const copiedText = lastCopied;
  const toastAfterCopy = byId["toast"].textContent;

  // Quick Download .txt
  byId["btnDownloadAtsTxt"].click();
  const downloadedMeta = lastDownloaded;
  const downloadedContent = lastBlobText;

  // Quick Print PDF: placeholder warning toast + free quota (2 free, 3rd blocked -> licenseModal opens)
  byId["resumeInput"].value = placeholderNoContactResume;
  byId["btnAtsQuickPrintPdf"].click();
  const toastAfterPrint1 = byId["toast"].textContent;
  const printCountAfter1 = printCount;
  const exportsUsedAfter1 = globalThis.localStorage.getItem("offerforge_exports_used");

  byId["btnAtsQuickPrintPdf"].click();
  const printCountAfter2 = printCount;

  // 3rd free export must be blocked and open licenseModal
  byId["btnAtsQuickPrintPdf"].click();
  const printCountAfter3Blocked = printCount;
  const modalOpenAfter3 = byId["licenseModal"].classList.contains("open");

  // With Pro key, export succeeds again
  globalThis.localStorage.setItem("offerforge_pro_key", PRO_KEY);
  byId["btnAtsQuickPrintPdf"].click();
  const printCountAfterPro = printCount;

  // Real-time edit sync via syncAtsPreviewIfOpen
  byId["resumeInput"].value = core.SAMPLE_RESUME;
  core.syncAtsPreviewIfOpen(core.SAMPLE_RESUME);
  const syncedPreviewCount = atsPreview.children.length;
  const syncedPhHidden = byId["atsPlaceholderPill"].hidden;
  const syncedContactHidden = byId["atsContactWarnPill"].hidden;

  const out = {
    i18nEqual,
    emptyReport,
    sampleReportClassic,
    longClassic,
    longModern,
    longCompact,
    phReport,
    plainText,
    plainEmpty,
    fnZh,
    fnEn,
    fnTraversal,
    fnSymbols,
    fnEmptyEn,
    barClass,
    barBeforePreview,
    stateWithPhAndNoContact,
    stateLongClassic,
    stateLongCompact,
    stateLongCompactEn,
    copiedText,
    toastAfterCopy,
    downloadedMeta,
    downloadedContent,
    toastAfterPrint1,
    printCountAfter1,
    exportsUsedAfter1,
    printCountAfter2,
    printCountAfter3Blocked,
    modalOpenAfter3,
    printCountAfterPro,
    syncedPreviewCount,
    syncedPhHidden,
    syncedContactHidden
  };
  if (typeof console !== "undefined" && console.log) console.log(JSON.stringify(out));
  else if (typeof print === "function") print(JSON.stringify(out));
})();
if (typeof drainMicrotasks === "function") drainMicrotasks();
"""
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(
            proc.returncode,
            0,
            f"ATS preflight JS probe failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(data["i18nEqual"], "I18N.zh and I18N.en keys must be 100% symmetric")

        # Empty & 1-page sample reports
        self.assertEqual(data["emptyReport"]["estimatedPages"], 0)
        self.assertEqual(data["emptyReport"]["pageStatus"], "one_page")
        self.assertEqual(data["emptyReport"]["bulletCount"], 0)
        self.assertFalse(data["emptyReport"]["hasContact"])
        self.assertEqual(data["emptyReport"]["placeholders"], [])

        self.assertEqual(data["sampleReportClassic"]["pageStatus"], "one_page")
        self.assertLessEqual(data["sampleReportClassic"]["estimatedPages"], 1.05)
        self.assertTrue(data["sampleReportClassic"]["hasContact"])
        self.assertEqual(data["sampleReportClassic"]["bulletCount"], 4)
        self.assertEqual(data["sampleReportClassic"]["placeholders"], [])

        # Preset density ordering: classic > modern > compact
        self.assertGreater(data["longClassic"]["estimatedPages"], data["longModern"]["estimatedPages"])
        self.assertGreater(data["longModern"]["estimatedPages"], data["longCompact"]["estimatedPages"])
        self.assertEqual(data["longClassic"]["pageStatus"], "multi_page")
        self.assertIn(data["longCompact"]["pageStatus"], ("one_page", "borderline"))
        self.assertEqual(data["longClassic"]["bulletCount"], 15)

        # Placeholders & missing contact detection
        self.assertFalse(data["phReport"]["hasContact"])
        self.assertEqual(data["phReport"]["placeholders"], ["[X%]", "[Y hrs/wk]", "[Y+]"])

        # Plain text formatting
        self.assertEqual(data["plainEmpty"], "")
        self.assertIn("Alex Chen\nEmail: alex@example.com\n\nEXPERIENCE\nSenior PM, Acme (2021-Present)\n- Built SQL funnel", data["plainText"])
        self.assertIn("- Shipped OfferForge single-column export.", data["plainText"])
        self.assertIn("- Mentored 3 junior PMs.", data["plainText"])
        self.assertNotIn("**", data["plainText"])
        self.assertNotIn("•", data["plainText"])
        self.assertNotIn("·", data["plainText"])

        # Filename safety
        self.assertEqual(data["fnZh"], "offerforge-resume-zh-林晓明.txt")
        self.assertEqual(data["fnEn"], "offerforge-resume-en-Alex-Chen.txt")
        self.assertTrue(data["fnTraversal"].startswith("offerforge-resume-en-"))
        self.assertTrue(data["fnTraversal"].endswith(".txt"))
        self.assertNotIn("..", data["fnTraversal"])
        self.assertNotIn("/", data["fnTraversal"])
        self.assertNotIn("\\", data["fnTraversal"])
        self.assertEqual(data["fnSymbols"], "offerforge-resume-zh-resume.txt")
        self.assertEqual(data["fnEmptyEn"], "offerforge-resume-en-draft.txt")

        # Preflight bar mounting & UI states
        self.assertIn("ats-preflight-bar", data["barClass"])
        self.assertIn("no-print", data["barClass"])
        self.assertTrue(data["barBeforePreview"])

        self.assertEqual(data["stateWithPhAndNoContact"]["pageClass"], "pill ok")
        self.assertFalse(data["stateWithPhAndNoContact"]["phHidden"])
        self.assertEqual(data["stateWithPhAndNoContact"]["phClass"], "pill miss")
        self.assertIn("[X%]", data["stateWithPhAndNoContact"]["phText"])
        self.assertFalse(data["stateWithPhAndNoContact"]["contactHidden"])
        self.assertEqual(data["stateWithPhAndNoContact"]["contactClass"], "pill warn")

        self.assertEqual(data["stateLongClassic"]["pageClass"], "pill warn")
        self.assertIn("紧凑单页", data["stateLongClassic"]["pageText"])
        self.assertTrue(data["stateLongClassic"]["phHidden"])
        self.assertTrue(data["stateLongClassic"]["contactHidden"])
        self.assertIn("page", data["stateLongCompactEn"])

        # Quick Copy & Download
        self.assertEqual(data["copiedText"], data["plainText"])
        self.assertIn("ATS", data["toastAfterCopy"])
        self.assertEqual(data["downloadedMeta"]["filename"], "offerforge-resume-en-Alex-Chen.txt")
        self.assertEqual(data["downloadedContent"], data["plainText"])

        # Quick Print PDF quota + placeholder warning
        self.assertIn("[X%]", data["toastAfterPrint1"])
        self.assertEqual(data["printCountAfter1"], 1)
        self.assertEqual(data["exportsUsedAfter1"], "1")
        self.assertEqual(data["printCountAfter2"], 2)
        self.assertEqual(data["printCountAfter3Blocked"], 2)
        self.assertTrue(data["modalOpenAfter3"])
        self.assertEqual(data["printCountAfterPro"], 3)

        # Real-time sync
        self.assertGreater(data["syncedPreviewCount"], 0)
        self.assertTrue(data["syncedPhHidden"])
        self.assertTrue(data["syncedContactHidden"])

    def test_markdown_star_rewrites_cover_letter_cleanup_and_lang_switch_live_ats_preview(self) -> None:
        js_bin = shutil.which("node") or (
            "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"
            if Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc").exists()
            else None
        )
        self.assertIsNotNone(js_bin, "Node or JSC runtime required for frontend regression probe")

        app_js = (Path(__file__).resolve().parent.parent / "web" / "app.js").read_text(encoding="utf-8")
        probe = (
            """
const emit = typeof console !== "undefined" && console.log ? s => console.log(s) : s => print(s);
const store = {};
globalThis.localStorage = {
  getItem: k => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); },
  removeItem: k => { delete store[k]; }
};

const byId = {};
function makeEl(tag, id) {
  const attrs = {};
  const el = {
    tagName: String(tag || "DIV").toUpperCase(),
    _id: id || "",
    className: "",
    _textContent: "",
    value: "",
    hidden: false,
    disabled: false,
    children: [],
    parentNode: null,
    style: {},
    dataset: {},
    listeners: {},
    set id(v) { this._id = v; if (v) byId[v] = this; },
    get id() { return this._id; },
    set textContent(v) { this.children = []; this._textContent = v == null ? "" : String(v); },
    get textContent() { return this._textContent; },
    set innerHTML(v) { this.children = []; this._textContent = v ? String(v) : ""; },
    get innerHTML() { return this._textContent; },
    appendChild(child) {
      if (child) { child.parentNode = this; this.children.push(child); }
      return child;
    },
    insertBefore(newNode, refNode) {
      if (!newNode) return newNode;
      newNode.parentNode = this;
      const idx = this.children.indexOf(refNode);
      if (idx === -1) this.children.push(newNode);
      else this.children.splice(idx, 0, newNode);
      return newNode;
    },
    removeChild(child) {
      const idx = this.children.indexOf(child);
      if (idx !== -1) this.children.splice(idx, 1);
      return child;
    },
    setAttribute(k, v) { attrs[k] = String(v); if (k === "id") this.id = String(v); },
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null; },
    removeAttribute(k) { delete attrs[k]; },
    addEventListener(ev, fn) {
      if (!this.listeners[ev]) this.listeners[ev] = [];
      this.listeners[ev].push(fn);
    },
    querySelector(sel) {
      if (sel && sel.startsWith("#")) return byId[sel.slice(1)] || null;
      return null;
    },
    querySelectorAll() { return []; },
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } }
  };
  if (el._id) byId[el._id] = el;
  return el;
}

const bodyEl = makeEl("body", "body");
const atsCard = makeEl("article", "atsCard");
const atsPreview = makeEl("div", "atsPreview");
atsCard.appendChild(atsPreview);
const resultSection = makeEl("section", "resultSection");
resultSection.hidden = true;
resultSection.appendChild(atsCard);

const requiredIds = [
  "resumeInput", "jdInput", "resumeCount", "jdCount", "toast",
  "planBadge", "licenseModal", "licenseInput", "btnPrintPdf",
  "btnLangToggle", "pricingProStatusBadge", "btnPricingOpenLicense",
  "fitScoreNum", "verdictLabel", "atsPctLabel", "matchedKw", "missingKw",
  "suggestionsList", "interviewCardList", "interviewCardCount",
  "shareCardPreview", "shareCardStatus", "coverLetterOutput"
];
for (const id of requiredIds) makeEl("div", id);

globalThis.document = {
  documentElement: { lang: "zh-CN" },
  title: "",
  body: bodyEl,
  getElementById(id) { return byId[id] || null; },
  createElement(tag) { return makeEl(tag); },
  querySelectorAll() { return []; },
  addEventListener() {}
};
globalThis.window = {
  location: { protocol: "file:", hostname: "" },
  localStorage: globalThis.localStorage,
  print() {}
};
if (typeof globalThis.setTimeout === "undefined") globalThis.setTimeout = () => 0;
if (typeof globalThis.clearTimeout === "undefined") globalThis.clearTimeout = () => {};
globalThis.__OFFERFORGE_TEST__ = true;
"""
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;

function collectText(node) {
  if (!node) return "";
  let out = node.textContent ? String(node.textContent) : "";
  if (Array.isArray(node.children)) {
    for (const ch of node.children) {
      out += " " + collectText(ch);
    }
  }
  return out;
}

// 1. I18N symmetry
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();
const i18nEqual = JSON.stringify(zhKeys) === JSON.stringify(enKeys);

// 2. generateOfflineStarRewrites on Markdown resume with dividers, bold headings, and inline markdown
const mdResume = [
  "**Alex Chen**",
  "Email: alex.chen@example.com | San Francisco",
  "---",
  "**Experience**",
  "***",
  "- Built **scalable** `Go` [API](https://example.com) handling 50k RPS",
  "**Led** __Redis__ cluster migration cutting p99 latency by 40%"
].join("\\n");

const starItems = core.generateOfflineStarRewrites(mdResume, ["Kubernetes"], "en", []);

const metadataOnlyResume = [
  "**Alex Chen**",
  "Email: alex.chen@example.com",
  "---",
  "***",
  "**Experience**"
].join("\\n");
const starEmpty = core.generateOfflineStarRewrites(metadataOnlyResume, ["Kubernetes"], "en", []);

// 3. extractCoverLetterHighlights & generateOfflineCoverLetter markdown cleanup
const clResume = [
  "**Alex Chen**",
  "Email: alex.chen@example.com",
  "---",
  "**Led** __payment__ rewrite with `Stripe` boosting conversion by 32%",
  "- Built **realtime** `Kafka` [SDK](https://stripe.com) pipeline cutting latency by 45%"
].join("\\n");
const clJd = "Senior Backend Engineer: Go, Stripe, Kafka, Redis, distributed systems.";
const clHighlights = core.extractCoverLetterHighlights(clResume, 2);
const clText = core.generateOfflineCoverLetter(clResume, clJd, null, { lang: "en", tone: "professional" });

// 4. applyLanguage preserves live #resumeInput in #atsPreview & preflight bar
const oldResume = [
  "Alex Chen | Old Analyzed Version",
  "Email: alex@example.com",
  "Experience",
  "- Improved checkout conversion by [X%] across web funnel."
].join("\\n");
const newResume = [
  "Alex Chen | Updated Live Version",
  "Email: alex@example.com",
  "Experience",
  "- Improved checkout conversion by 99.95% across web funnel."
].join("\\n");

core.mountAtsPreflightBar();
byId.resumeInput.value = oldResume;
byId.jdInput.value = clJd;
const oldAnalysis = core.analyzeOffline(oldResume, clJd);
core.renderResult(oldAnalysis, oldResume, clJd);

// Simulate user editing / switching resume version without re-running analyze
byId.resumeInput.value = newResume;
core.applyLanguage("en", false);

const previewTextAfterLangSwitch = collectText(byId.atsPreview);
const phPill = byId.atsPlaceholderPill;
const phHiddenAfterLangSwitch = phPill ? Boolean(phPill.hidden) : null;

emit(JSON.stringify({
  i18nEqual,
  starItems,
  starEmptyLen: starEmpty.length,
  clHighlights,
  clText,
  previewTextAfterLangSwitch,
  phHiddenAfterLangSwitch
}));
"""
        )
        if Path(js_bin).stem.lower() == "node":
            proc = _run_node_script(js_bin, probe, check=False)
        else:
            proc = subprocess.run(
                [js_bin, "-e", probe],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, msg=f"JS probe failed: {proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(data["i18nEqual"], "I18N zh/en keys must remain symmetric")

        # 1. STAR rewrites assertions
        self.assertEqual(len(data["starItems"]), 2)
        originals = [it["original"] for it in data["starItems"]]
        for forbidden in ("---", "***", "**Alex Chen**", "**Experience**"):
            self.assertNotIn(forbidden, originals)
        for it in data["starItems"]:
            rw = it["rewritten"]
            self.assertNotIn("**", rw)
            self.assertNotIn("__", rw)
            self.assertNotIn("`", rw)
            self.assertNotIn("](http", rw)
        self.assertTrue(data["starItems"][0]["rewritten"].startswith("- "))
        self.assertTrue(data["starItems"][1]["rewritten"].startswith("Led Redis cluster migration"))
        self.assertEqual(data["starEmptyLen"], 0)

        # 2. Cover letter highlights & output assertions
        self.assertEqual(len(data["clHighlights"]), 2)
        self.assertTrue(data["clHighlights"][0].startswith("Led payment rewrite with Stripe"))
        self.assertTrue(data["clHighlights"][1].startswith("Built realtime Kafka SDK pipeline"))
        for hl in data["clHighlights"]:
            self.assertNotIn("**", hl)
            self.assertNotIn("__", hl)
            self.assertNotIn("`", hl)
            self.assertNotIn("](http", hl)
        self.assertIn("Led payment rewrite with Stripe", data["clText"])
        self.assertNotIn("**", data["clText"])
        self.assertNotIn("__", data["clText"])
        self.assertNotIn("`", data["clText"])
        self.assertNotIn("](http", data["clText"])

        # 3. applyLanguage live ATS preview & preflight sync assertions
        self.assertIn("Updated Live Version", data["previewTextAfterLangSwitch"])
        self.assertIn("99.95%", data["previewTextAfterLangSwitch"])
        self.assertNotIn("Old Analyzed Version", data["previewTextAfterLangSwitch"])
        self.assertTrue(data["phHiddenAfterLangSwitch"])

    def test_local_backup_export_sanitization_validation_merge_and_dom(self) -> None:
        html_path = Path(__file__).resolve().parent.parent / "web" / "index.html"
        app_js_path = Path(__file__).resolve().parent.parent / "web" / "app.js"
        html_text = html_path.read_text(encoding="utf-8")

        self.assertIn('id="btnExportLocalBackup"', html_text)
        self.assertIn('data-i18n="btnExportLocalBackup"', html_text)
        self.assertIn('id="btnImportLocalBackup"', html_text)
        self.assertIn('data-i18n="btnImportLocalBackup"', html_text)
        self.assertIn('id="localBackupFileInput"', html_text)
        self.assertIn('accept=".json,application/json"', html_text)
        self.assertNotIn("http://", html_text)
        self.assertNotIn("https://", html_text)

        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            "const store = new Map([\n"
            '  ["offerforge_lang", "zh"],\n'
            '  ["offerforge_ats_preset", "modern"],\n'
            '  ["offerforge_draft_resume", "Current Resume Draft"],\n'
            '  ["offerforge_draft_jd", ""],\n'
            '  ["offerforge_byok_api_key", "sk-secret-byok-key-999"],\n'
            '  ["offerforge_pro_key", "OF-PRO-SECRET-KEY-888"],\n'
            '  ["offerforge_resume_versions", JSON.stringify([\n'
            '    { id: "rv_1", name: "Backend", content: "Old Backend Resume", updated_at: "2026-01-01T00:00:00.000Z" },\n'
            '    { id: "rv_2", name: "KeepMe", content: "Keep Existing", updated_at: "2026-02-01T00:00:00.000Z" }\n'
            '  ])],\n'
            '  ["offerforge_tracker_items", JSON.stringify([\n'
            '    { id: "trk_1", roleTitle: "Staff Engineer", status: "applied", fit_score: 82, ats_pct: 85, verdict_level: "strong", missing_count: 2, missing_keywords: ["go"], jd_text: "Build Go systems", note: "Referred by Alice", created_at: "2026-01-10T00:00:00.000Z", updated_at: "2026-01-10T00:00:00.000Z" }\n'
            '  ])]\n'
            "]);\n"
            "globalThis.localStorage = {\n"
            "  getItem(k) { return store.has(k) ? store.get(k) : null; },\n"
            "  setItem(k, v) { store.set(k, String(v)); },\n"
            "  removeItem(k) { store.delete(k); }\n"
            "};\n"
            + app_js_path.read_text(encoding="utf-8")
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();
const i18nEqual = JSON.stringify(zhKeys) === JSON.stringify(enKeys);

// 1. Export payload & credential exclusion
const exported = core.buildLocalBackupPayload();
const exportedJson = JSON.stringify(exported);
const hasByokSecret = exportedJson.includes("sk-secret-byok-key-999") || exportedJson.includes("offerforge_byok_api_key");
const hasProSecret = exportedJson.includes("OF-PRO-SECRET-KEY-888") || exportedJson.includes("offerforge_pro_key");

// 2. Validation boundaries
const valEmpty = core.parseAndValidateBackupJson("   ");
const valBadJson = core.parseAndValidateBackupJson("{not valid json");
const valArray = core.parseAndValidateBackupJson("[]");
const valEmptyObj = core.parseAndValidateBackupJson("{}");
const valWrongApp = core.parseAndValidateBackupJson(JSON.stringify({ app: "other", resume_versions: [] }));
const valTooLarge = core.parseAndValidateBackupJson("x".repeat(core.MAX_BACKUP_FILE_BYTES + 16));
const valValid = core.parseAndValidateBackupJson(exportedJson);

// 3. Merge deduplication, cap, and draft protection
const manyIncomingVersions = [];
for (let i = 0; i < 12; i += 1) {
  manyIncomingVersions.push({
    id: "rv_inc_" + i,
    name: i === 0 ? "backend" : ("Role " + i),
    content: i === 0 ? "Newer Backend Resume" : ("Content " + i),
    updated_at: i === 0 ? "2026-03-28T00:00:00.000Z" : ("2026-03-" + String(i + 10).padStart(2, "0") + "T00:00:00.000Z")
  });
}
const merged = core.mergeLocalBackupData(
  {
    prefs: { lang: "zh", ats_preset: "modern" },
    drafts: { resume: "Non-empty current resume", jd: "" },
    resume_versions: [
      { id: "rv_1", name: "Backend", content: "Old Backend Resume", updated_at: "2026-01-01T00:00:00.000Z" },
      { id: "rv_2", name: "KeepMe", content: "Keep Existing", updated_at: "2026-04-01T00:00:00.000Z" }
    ],
    tracker_items: [
      { id: "trk_1", roleTitle: "Staff Engineer", status: "saved", fit_score: 70, ats_pct: 75, verdict_level: "moderate", missing_count: 3, missing_keywords: ["go"], jd_text: "Old JD", note: "Old note", created_at: "2026-01-10T00:00:00.000Z", updated_at: "2026-01-10T00:00:00.000Z" },
      { id: "trk_2", roleTitle: "Frontend Lead", status: "applied", fit_score: 88, ats_pct: 90, verdict_level: "strong", missing_count: 1, missing_keywords: ["vue"], jd_text: "React/Vue", note: "Phone screen", created_at: "2026-01-12T00:00:00.000Z", updated_at: "2026-01-12T00:00:00.000Z" }
    ]
  },
  {
    app: "offerforge",
    schema_version: 1,
    prefs: { lang: "en", ats_preset: "compact" },
    drafts: { resume: "Backup resume should not overwrite", jd: "Restored JD from backup" },
    resume_versions: manyIncomingVersions,
    tracker_items: [
      { id: "trk_1", roleTitle: "Staff Engineer", status: "interview", fit_score: 85, ats_pct: 88, verdict_level: "strong", missing_count: 1, missing_keywords: ["go"], jd_text: "Updated JD", note: "Onsite", created_at: "2026-01-10T00:00:00.000Z", updated_at: "2026-02-01T00:00:00.000Z" },
      { id: "trk_dup_role_time", roleTitle: "Frontend Lead", status: "offer", fit_score: 91, ats_pct: 92, verdict_level: "strong", missing_count: 0, missing_keywords: [], jd_text: "React/Vue", note: "Offer received", created_at: "2026-01-12T00:00:00.000Z", updated_at: "2026-02-05T00:00:00.000Z" },
      { id: "trk_3", roleTitle: "AI Product Manager", status: "saved", fit_score: 79, ats_pct: 80, verdict_level: "moderate", missing_count: 2, missing_keywords: ["rag"], jd_text: "LLM roadmap", note: "New role", created_at: "2026-02-10T00:00:00.000Z", updated_at: "2026-02-10T00:00:00.000Z" }
    ]
  }
);

const out = {
  i18nEqual,
  exported,
  hasByokSecret,
  hasProSecret,
  valEmpty: valEmpty.error,
  valBadJson: valBadJson.error,
  valArray: valArray.error,
  valEmptyObj: valEmptyObj.error,
  valWrongApp: valWrongApp.error,
  valTooLarge: valTooLarge.error,
  valValidOk: valValid.ok,
  mergedVersionCount: merged.resume_versions.length,
  mergedBackendContent: (merged.resume_versions.find(v => v.name.toLowerCase() === "backend") || {}).content || "",
  mergedKeepMePresent: merged.resume_versions.some(v => v.name === "KeepMe"),
  mergedTrackerCount: merged.tracker_items.length,
  mergedTrk1Status: (merged.tracker_items.find(t => t.id === "trk_1") || {}).status || "",
  mergedTrk2Status: (merged.tracker_items.find(t => t.id === "trk_2") || {}).status || "",
  mergedTrk3Present: merged.tracker_items.some(t => t.id === "trk_3"),
  mergedResumeDraft: merged.drafts.resume,
  mergedJdDraft: merged.drafts.jd,
  addedVersions: merged.addedVersions,
  addedTracker: merged.addedTracker,
  restoredDrafts: merged.restoredDrafts
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available for JS behavioral tests")

        self.assertEqual(proc.returncode, 0, msg=f"JS probe failed:\n{proc.stderr}")
        self.assertTrue(proc.stdout.strip(), msg=f"JS probe produced empty stdout; stderr:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(data["i18nEqual"])
        self.assertEqual(data["exported"]["app"], "offerforge")
        self.assertEqual(data["exported"]["schema_version"], 1)
        self.assertEqual(data["exported"]["prefs"]["lang"], "zh")
        self.assertEqual(data["exported"]["prefs"]["ats_preset"], "modern")
        self.assertEqual(data["exported"]["drafts"]["resume"], "Current Resume Draft")
        self.assertEqual(len(data["exported"]["resume_versions"]), 2)
        self.assertEqual(len(data["exported"]["tracker_items"]), 1)
        self.assertEqual(data["exported"]["tracker_items"][0]["jd_text"], "Build Go systems")
        self.assertEqual(data["exported"]["tracker_items"][0]["note"], "Referred by Alice")
        self.assertFalse(data["hasByokSecret"], "BYOK API key must never enter backup JSON")
        self.assertFalse(data["hasProSecret"], "Pro license key must never enter backup JSON")

        self.assertEqual(data["valEmpty"], "empty")
        self.assertEqual(data["valBadJson"], "invalid_json")
        self.assertEqual(data["valArray"], "invalid_structure")
        self.assertEqual(data["valEmptyObj"], "invalid_structure")
        self.assertEqual(data["valWrongApp"], "invalid_structure")
        self.assertEqual(data["valTooLarge"], "too_large")
        self.assertTrue(data["valValidOk"])

        self.assertEqual(data["mergedVersionCount"], 10)
        self.assertEqual(data["mergedBackendContent"], "Newer Backend Resume")
        self.assertTrue(data["mergedKeepMePresent"])
        self.assertEqual(data["mergedTrackerCount"], 3)
        self.assertEqual(data["mergedTrk1Status"], "interview")
        self.assertEqual(data["mergedTrk2Status"], "offer")
        self.assertTrue(data["mergedTrk3Present"])
        self.assertEqual(data["mergedResumeDraft"], "Non-empty current resume")
        self.assertEqual(data["mergedJdDraft"], "Restored JD from backup")
        self.assertEqual(data["addedTracker"], 1)
        self.assertEqual(data["restoredDrafts"], 1)

    def test_metric_units_numbered_bullets_md_sections_and_jd_title_parity(self) -> None:
        from offerforge.analyzer import _METRIC_RE, _is_bullet_line

        positive_metrics = [
            "Saved ￥50000 in annual cloud spend",
            "Grew ARR by £120k across EMEA",
            "Cut p99 latency to 85ms",
            "Scaled API gateway to 5000 QPS",
            "Processed 1200 TPS during peak",
            "Reduced deploy time to 15 min",
            "将构建耗时缩短至 30 分钟",
            "Automated QA saving 6 hrs/wk",
            "Cut onboarding by 2 hours",
            "Compressed index from 64GB to 10TB pipeline",
        ]
        negative_metrics = [
            "2022 May - 2024 Mar",
            "Managed 10 members",
            "2023 Keynote",
        ]

        for sample in positive_metrics:
            self.assertIsNotNone(_METRIC_RE.search(sample), f"Python _METRIC_RE missed: {sample}")
        for sample in negative_metrics:
            self.assertIsNone(_METRIC_RE.search(sample), f"Python _METRIC_RE false positive: {sample}")

        for ln in ("1. Responsible for backend services", "2) Worked on data pipelines", "1、负责核心订单系统", "2）参与需求评审"):
            self.assertTrue(_is_bullet_line(ln), f"Python _is_bullet_line missed: {ln}")
        for ln in ("2023.05 - 2024.06 Senior Engineer", "2021-2024 Acme Corp", "3.5x throughput gain"):
            self.assertFalse(_is_bullet_line(ln), f"Python _is_bullet_line false positive: {ln}")

        numbered_resume = (
            "Alex Chen\n"
            "alex@example.com | github.com/alex\n"
            "## 开源项目\n"
            "1. Responsible for backend API maintenance\n"
            "2) Cut p99 latency to 85ms at 5000 QPS\n"
            "1、负责核心支付链路开发\n"
            "2）将发布耗时缩短至 30 分钟，节省 ￥50000\n"
            "### Tech Stack\n"
            "Python, Go, Redis\n"
            "### Senior Engineer | 2021-2024\n"
            "2023.05 - 2024.06 Staff Engineer\n"
        )
        sample_jd = "Senior Backend Engineer\nRequirements: Python, Go, Redis, Kubernetes, PostgreSQL"
        py_res = analyze_job_fit(numbered_resume, sample_jd)
        py_weak_lines = [item["line"] for item in py_res["weak_bullets"]]
        self.assertIn("1. Responsible for backend API maintenance", py_weak_lines)
        self.assertIn("1、负责核心支付链路开发", py_weak_lines)
        self.assertNotIn("2) Cut p99 latency to 85ms at 5000 QPS", py_weak_lines)
        self.assertNotIn("2）将发布耗时缩短至 30 分钟，节省 ￥50000", py_weak_lines)
        self.assertNotIn("2023.05 - 2024.06 Staff Engineer", py_weak_lines)

        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + "\n"
            + f"""
const core = globalThis.__OFFERFORGE_TEST__;
const positiveMetrics = {json.dumps(positive_metrics, ensure_ascii=False)};
const negativeMetrics = {json.dumps(negative_metrics, ensure_ascii=False)};
const numberedResume = {json.dumps(numbered_resume, ensure_ascii=False)};
const sampleJd = {json.dumps(sample_jd, ensure_ascii=False)};

const posResults = positiveMetrics.map(s => {{
  const r = core.analyzeOffline("- " + s, sampleJd, "en");
  return r.weak_bullets.length === 0;
}});
const negResults = negativeMetrics.map(s => {{
  const r = core.analyzeOffline("- " + s, sampleJd, "en");
  return r.weak_bullets.length === 1;
}});

const jsRes = core.analyzeOffline(numberedResume, sampleJd, "en");
const starItems = core.generateOfflineStarRewrites(numberedResume, ["Kubernetes"], "en", jsRes.weak_bullets);
const blocks = core.parseAtsResumeBlocks(numberedResume);

const jdTitles = {{
  hrBold: core.extractRoleTitleFromJd("---\\n**Senior Backend Engineer**\\nPython, Go"),
  hrLink: core.extractRoleTitleFromJd("***\\n[Staff Platform Engineer](https://example.com/jobs/42)\\nDetails"),
  prefixedLink: core.extractRoleTitleFromJd("## **职位名称：** [后端架构师](https://example.com/job)")
}};

const out = {{
  posResults,
  negResults,
  jsWeakLines: jsRes.weak_bullets.map(w => w.line),
  starOriginals: starItems.map(i => i.original),
  starRewrites: starItems.map(i => i.rewritten),
  blocks,
  jdTitles
}};
if (typeof console !== "undefined" && console.log) {{
  console.log(JSON.stringify(out));
}} else if (typeof print === "function") {{
  print(JSON.stringify(out));
}}
"""
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available for JS behavioral tests")

        self.assertEqual(proc.returncode, 0, msg=f"JS probe failed:\n{proc.stderr}")
        self.assertTrue(proc.stdout.strip(), msg=f"JS probe produced empty stdout; stderr:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(all(data["posResults"]), f"JS METRIC_RE missed positive sample(s): {data['posResults']}")
        self.assertTrue(all(data["negResults"]), f"JS METRIC_RE false positive on negative sample(s): {data['negResults']}")
        self.assertEqual(data["jsWeakLines"], py_weak_lines)

        # STAR rewrites preserve numbered prefixes
        self.assertTrue(any(r.startswith("1. ") for r in data["starRewrites"]), data["starRewrites"])
        self.assertTrue(any(r.startswith("1、") for r in data["starRewrites"]), data["starRewrites"])

        # ATS blocks: custom ## / ### headings -> section, numbered lines -> bullets, date-role ### -> role
        section_texts = [b["text"] for b in data["blocks"] if b["type"] == "section"]
        self.assertIn("开源项目", section_texts)
        self.assertIn("Tech Stack", section_texts)
        role_texts = [b["text"] for b in data["blocks"] if b["type"] == "role"]
        self.assertIn("Senior Engineer | 2021-2024", role_texts)
        self.assertIn("2023.05 - 2024.06 Staff Engineer", role_texts)
        bullet_items = [item for b in data["blocks"] if b["type"] == "bullets" for item in b["items"]]
        self.assertIn("Responsible for backend API maintenance", bullet_items)
        self.assertIn("Cut p99 latency to 85ms at 5000 QPS", bullet_items)
        self.assertIn("负责核心支付链路开发", bullet_items)
        self.assertIn("将发布耗时缩短至 30 分钟，节省 ￥50000", bullet_items)

        # extractRoleTitleFromJd skips HR and strips inline Markdown
        self.assertEqual(data["jdTitles"]["hrBold"], "Senior Backend Engineer")
        self.assertEqual(data["jdTitles"]["hrLink"], "Staff Platform Engineer")
        self.assertEqual(data["jdTitles"]["prefixedLink"], "后端架构师")

    def test_resume_version_compare_ranking_and_load_flow(self):
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # 1. HTML structure, no-print, hidden default, zero external links
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)

        bar_idx = html.index('id="resumeVersionBar"')
        btn_cmp_idx = html.index('id="btnCompareResumeVersions"')
        panel_idx = html.index('id="resumeVersionComparePanel"')
        resume_input_idx = html.index('id="resumeInput"')
        self.assertLess(bar_idx, btn_cmp_idx)
        self.assertLess(btn_cmp_idx, panel_idx)
        self.assertLess(panel_idx, resume_input_idx)

        self.assertRegex(html, r'<div[^>]*id="resumeVersionBar"[^>]*flex-wrap:\s*wrap')
        self.assertRegex(
            html,
            r'<button[^>]*id="btnCompareResumeVersions"[^>]*data-i18n="btnCompareResumeVersions"',
        )
        self.assertRegex(
            html,
            r'<div[^>]*id="resumeVersionComparePanel"[^>]*class="[^"]*\bno-print\b[^"]*"[^>]*\bhidden\b',
        )

        # 2. Bilingual I18N keys present in both zh & en
        compare_i18n_keys = [
            "btnCompareResumeVersions",
            "resumeVersionCompareTitle",
            "btnCloseResumeCompare",
            "resumeVersionBestBadge",
            "resumeVersionCompareScore",
            "resumeVersionCompareAts",
            "resumeVersionCompareMissing",
            "resumeVersionCompareNoMissing",
            "btnLoadAndAnalyzeVersion",
            "toastResumeVersionCompareNeedJd",
            "toastResumeVersionCompareNeedVersions",
            "toastResumeVersionCompareLoaded",
        ]
        for key in compare_i18n_keys:
            matches = re.findall(rf"\b{re.escape(key)}\s*:", app_js)
            self.assertGreaterEqual(len(matches), 2, f"Missing zh/en pair for compare key: {key}")

        # 3. JS behavioral tests: ranking pure function, empty guards, DOM compare, lang switch, load & analyze, clear JD, delete
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            "const store = Object.create(null);\n"
            "globalThis.localStorage = {\n"
            "  getItem: k => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),\n"
            "  setItem: (k, v) => { store[k] = String(v); },\n"
            "  removeItem: k => { delete store[k]; }\n"
            "};\n"
            "const listeners = Object.create(null);\n"
            "function makeEl(tag, id) {\n"
            "  const el = {\n"
            "    tagName: (tag || 'DIV').toUpperCase(),\n"
            "    id: id || '',\n"
            "    className: '',\n"
            "    value: '',\n"
            "    innerHTML: '',\n"
            "    hidden: false,\n"
            "    disabled: false,\n"
            "    style: {},\n"
            "    dataset: {},\n"
            "    attrs: {},\n"
            "    children: [],\n"
            "    classList: {\n"
            "      _set: new Set(),\n"
            "      add(c) { this._set.add(c); },\n"
            "      remove(c) { this._set.delete(c); },\n"
            "      toggle(c, f) { if (f === undefined) { if (this._set.has(c)) this._set.delete(c); else this._set.add(c); } else if (f) this._set.add(c); else this._set.delete(c); },\n"
            "      contains(c) { return this._set.has(c); }\n"
            "    },\n"
            "    _listeners: {},\n"
            "    addEventListener(ev, fn) { (this._listeners[ev] = this._listeners[ev] || []).push(fn); },\n"
            "    dispatch(ev, extra) { return (this._listeners[ev] || []).map(fn => fn(extra || { target: this, preventDefault() {} })); },\n"
            "    setAttribute(k, v) { this.attrs[k] = String(v); },\n"
            "    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },\n"
            "    appendChild(child) { this.children.push(child); child.parentNode = this; return child; },\n"
            "    insertBefore(child) { this.children.unshift(child); child.parentNode = this; return child; },\n"
            "    querySelectorAll() { return []; },\n"
            "    focus() {}\n"
            "  };\n"
            "  Object.defineProperty(el, 'textContent', {\n"
            "    get() { return el._text || ''; },\n"
            "    set(v) { el._text = String(v); if (v === '') el.children = []; }\n"
            "  });\n"
            "  return el;\n"
            "}\n"
            "function walk(node, pred, acc) {\n"
            "  const out = acc || [];\n"
            "  if (!node) return out;\n"
            "  if (pred(node)) out.push(node);\n"
            "  (node.children || []).forEach(c => walk(c, pred, out));\n"
            "  return out;\n"
            "}\n"
            "function collectText(node) {\n"
            "  if (!node) return '';\n"
            "  const own = node.textContent || '';\n"
            "  const kids = (node.children || []).map(collectText).join(' ');\n"
            "  return (own + ' ' + kids).trim();\n"
            "}\n"
            "const byId = Object.create(null);\n"
            "const getEl = id => {\n"
            "  if (!byId[id]) byId[id] = makeEl('DIV', id);\n"
            "  return byId[id];\n"
            "};\n"
            "getEl('resumeVersionComparePanel').hidden = true;\n"
            "getEl('resultSection').hidden = true;\n"
            "getEl('atsPreview').parentNode = makeEl('ARTICLE', 'atsCard');\n"
            "globalThis.window = globalThis;\n"
            "globalThis.setTimeout = () => 1;\n"
            "globalThis.clearTimeout = () => {};\n"
            "Object.defineProperty(globalThis, 'navigator', { value: { language: 'zh-CN' }, configurable: true, writable: true });\n"
            "globalThis.fetch = () => Promise.reject(new Error('offline'));\n"
            "globalThis.document = {\n"
            "  documentElement: { lang: 'zh-CN' },\n"
            "  title: '',\n"
            "  getElementById: getEl,\n"
            "  querySelector: () => null,\n"
            "  querySelectorAll: () => [],\n"
            "  createElement: tag => makeEl(tag, ''),\n"
            "  addEventListener: (ev, fn) => { (listeners[ev] = listeners[ev] || []).push(fn); }\n"
            "};\n"
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + """
(async () => {
  const core = globalThis.__OFFERFORGE_TEST__;
  const zhKeys = Object.keys(core.I18N.zh).sort();
  const enKeys = Object.keys(core.I18N.en).sort();

  const backendJd = "Senior Backend Engineer\\nRequirements: Go, Kubernetes, Docker, PostgreSQL, Redis, gRPC, Microservices, CI/CD";
  const strongResume = "Alex Chen | Senior Backend Engineer\\nEmail: alex@example.com\\n- Built high-throughput Go microservices with gRPC, Redis, and PostgreSQL handling 20k QPS and cutting latency by 45%.\\n- Orchestrated Kubernetes and Docker deployments with CI/CD pipelines, improving release velocity by 3x and uptime to 99.99%.\\n- Reduced cloud infra cost by $120k per year through Redis caching and query tuning.";
  const midResume = "Alex Chen | Backend Developer\\nEmail: alex@example.com\\n- Developed Go services backed by PostgreSQL and Redis, improving throughput by 30%.";
  const weakResume = "Alex Chen | Graphic Designer\\n- Created marketing posters and brand illustrations.";

  // A. Pure function edge cases
  const emptyNoVersions = core.rankResumeVersionsForJd([], backendJd);
  const emptyNullVersions = core.rankResumeVersionsForJd(null, backendJd);
  const emptyNoJd = core.rankResumeVersionsForJd([{ id: "v1", name: "Strong", content: strongResume }], "   ");

  // B. Pure function ranking & tie-break by updated_at desc
  const rankedPure = core.rankResumeVersionsForJd([
    { id: "v_weak", name: "Design Draft", content: weakResume, updated_at: "2026-12-01T04:00:00.000Z" },
    { id: "v_mid", name: "Backend Lite", content: midResume, updated_at: "2026-12-01T03:00:00.000Z" },
    { id: "v_strong_old", name: "Backend Old", content: strongResume, updated_at: "2026-12-01T01:00:00.000Z" },
    { id: "v_strong_new", name: "Backend New", content: strongResume, updated_at: "2026-12-01T02:00:00.000Z" }
  ], backendJd);

  // C. DOM interaction flow
  (listeners["DOMContentLoaded"] || []).forEach(fn => fn());

  const rEl = getEl("resumeInput");
  const jEl = getEl("jdInput");
  const nameEl = getEl("resumeVersionName");
  const selectEl = getEl("resumeVersionSelect");
  const btnSave = getEl("btnSaveResumeVersion");
  const btnCompare = getEl("btnCompareResumeVersions");
  const btnDelete = getEl("btnDeleteResumeVersion");
  const btnClearJd = getEl("btnClearJd");
  const panelEl = getEl("resumeVersionComparePanel");
  const resultSec = getEl("resultSection");
  const fitScoreEl = getEl("fitScoreNum");
  const resumeCountEl = getEl("resumeCount");
  const atsPreviewEl = getEl("atsPreview");
  const toastEl = getEl("toast");

  // C1. Empty JD guard
  jEl.value = "   ";
  btnCompare.dispatch("click");
  const toastNoJd = toastEl.textContent;
  const panelHiddenNoJd = panelEl.hidden;

  // C2. Empty versions guard
  jEl.value = backendJd;
  btnCompare.dispatch("click");
  const toastNoVersions = toastEl.textContent;
  const panelHiddenNoVersions = panelEl.hidden;

  // C3. Save 2 versions (weak first, strong second) & compare
  rEl.value = weakResume;
  nameEl.value = "设计版";
  btnSave.dispatch("click");

  rEl.value = strongResume;
  nameEl.value = "后端主力版";
  btnSave.dispatch("click");

  // Switch editor back to weak resume so clicking "Load & Analyze" on #1 proves content replacement
  rEl.value = weakResume;
  nameEl.value = "设计版";
  btnCompare.dispatch("click");

  const panelHiddenAfterCompare = panelEl.hidden;
  const ariaExpandedOpen = btnCompare.getAttribute("aria-expanded");
  const zhPanelText = collectText(panelEl);
  const rowsZh = walk(panelEl, n => Boolean(n.dataset && n.dataset.compareVersionId));
  const bestBadgesZh = walk(rowsZh[0], n => n.className === "pill ok" && n.textContent === core.I18N.zh.resumeVersionBestBadge);
  const secondRowBestBadges = walk(rowsZh[1], n => n.textContent === core.I18N.zh.resumeVersionBestBadge);

  // C4. Language switch to EN while panel open -> panel text updates
  core.applyLanguage("en", false);
  const enPanelText = collectText(panelEl);
  const rowsEn = walk(panelEl, n => Boolean(n.dataset && n.dataset.compareVersionId));
  const bestBadgesEn = walk(rowsEn[0], n => n.className === "pill ok" && n.textContent === core.I18N.en.resumeVersionBestBadge);

  // Switch back to ZH and click "Load & Analyze" on #1 (后端主力版)
  core.applyLanguage("zh", false);
  const loadBtns = walk(panelEl, n => Boolean(n.dataset && n.dataset.compareLoadId));
  const topLoadId = loadBtns[0].dataset.compareLoadId;
  await Promise.all(loadBtns[0].dispatch("click"));

  const resumeAfterLoad = rEl.value;
  const selectAfterLoad = selectEl.value;
  const nameAfterLoad = nameEl.value;
  const counterAfterLoad = resumeCountEl.textContent;
  const resultHiddenAfterLoad = resultSec.hidden;
  const fitScoreAfterLoad = fitScoreEl.textContent;
  const atsChildrenAfterLoad = atsPreviewEl.children.length;
  const toastAfterLoad = toastEl.textContent;

  // C5. Collapse button hides panel
  const closeBtn = walk(panelEl, n => n.id === "btnCloseResumeCompare")[0];
  closeBtn.dispatch("click");
  const panelHiddenAfterClose = panelEl.hidden;
  const ariaExpandedAfterClose = btnCompare.getAttribute("aria-expanded");

  // C6. Re-open then clear JD -> panel hides
  btnCompare.dispatch("click");
  const panelOpenBeforeClearJd = !panelEl.hidden;
  btnClearJd.dispatch("click");
  const panelHiddenAfterClearJd = panelEl.hidden;

  // C7. Re-open with JD, delete versions one by one -> panel updates then hides when 0 left
  jEl.value = backendJd;
  btnCompare.dispatch("click");
  const countBeforeDelete = walk(panelEl, n => Boolean(n.dataset && n.dataset.compareVersionId)).length;
  const savedNow = core.loadResumeVersions();
  selectEl.value = savedNow[0].id;
  btnDelete.dispatch("click");
  const countAfterDelete1 = walk(panelEl, n => Boolean(n.dataset && n.dataset.compareVersionId)).length;
  const panelHiddenAfterDelete1 = panelEl.hidden;
  const savedAfter1 = core.loadResumeVersions();
  selectEl.value = savedAfter1[0].id;
  btnDelete.dispatch("click");
  const panelHiddenAfterDeleteAll = panelEl.hidden;

  const out = {
    i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
    zhOnly: zhKeys.filter(k => !enKeys.includes(k)),
    enOnly: enKeys.filter(k => !zhKeys.includes(k)),
    emptyNoVersionsLen: emptyNoVersions.length,
    emptyNullVersionsLen: emptyNullVersions.length,
    emptyNoJdLen: emptyNoJd.length,
    rankedIds: rankedPure.map(x => x.id),
    rankedScores: rankedPure.map(x => x.fit_score),
    rankedMissingCapOk: rankedPure.every(x => Array.isArray(x.missing_keywords) && x.missing_keywords.length <= 3),
    rankedFieldsOk: rankedPure.every(x =>
      typeof x.fit_score === "number" &&
      typeof x.ats_pct === "number" &&
      typeof x.verdict_level === "string" &&
      typeof x.matched_count === "number" &&
      typeof x.missing_count === "number"
    ),
    toastNoJd,
    panelHiddenNoJd,
    toastNoVersions,
    panelHiddenNoVersions,
    panelHiddenAfterCompare,
    ariaExpandedOpen,
    zhPanelText,
    rowCountZh: rowsZh.length,
    bestBadgesZhCount: bestBadgesZh.length,
    secondRowBestBadgesCount: secondRowBestBadges.length,
    enPanelText,
    bestBadgesEnCount: bestBadgesEn.length,
    topLoadId,
    resumeMatchesStrong: resumeAfterLoad === strongResume,
    selectMatchesTopId: selectAfterLoad === topLoadId,
    nameAfterLoad,
    counterAfterLoad,
    resultHiddenAfterLoad,
    fitScoreAfterLoad,
    atsChildrenAfterLoad,
    toastAfterLoad,
    panelHiddenAfterClose,
    ariaExpandedAfterClose,
    panelOpenBeforeClearJd,
    panelHiddenAfterClearJd,
    countBeforeDelete,
    countAfterDelete1,
    panelHiddenAfterDelete1,
    panelHiddenAfterDeleteAll
  };
  if (typeof print === "function") {
    print(JSON.stringify(out));
  } else if (typeof console !== "undefined" && console.log) {
    console.log(JSON.stringify(out));
  }
})().catch(err => {
  if (typeof print === "function") print("JS_ERR: " + String(err && err.stack ? err.stack : err));
  if (typeof console !== "undefined" && console.error) console.error(err);
  if (typeof process !== "undefined" && process.exit) process.exit(1);
});
"""
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available for JS behavioral tests")

        self.assertEqual(proc.returncode, 0, msg=f"JS probe failed:\n{proc.stderr}")
        self.assertTrue(proc.stdout.strip(), msg=f"JS probe produced empty stdout; stderr:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(data["i18nEqual"], f"I18N mismatch: zhOnly={data['zhOnly']} enOnly={data['enOnly']}")
        self.assertEqual(data["emptyNoVersionsLen"], 0)
        self.assertEqual(data["emptyNullVersionsLen"], 0)
        self.assertEqual(data["emptyNoJdLen"], 0)

        # Deterministic ranking: strong (newer updated_at first) -> strong (older) -> mid -> weak
        self.assertEqual(data["rankedIds"], ["v_strong_new", "v_strong_old", "v_mid", "v_weak"])
        self.assertGreater(data["rankedScores"][0], data["rankedScores"][2])
        self.assertGreater(data["rankedScores"][2], data["rankedScores"][3])
        self.assertTrue(data["rankedMissingCapOk"])
        self.assertTrue(data["rankedFieldsOk"])

        # Guard toasts
        self.assertIn("JD", data["toastNoJd"])
        self.assertTrue(data["panelHiddenNoJd"])
        self.assertIn("至少 1 份", data["toastNoVersions"])
        self.assertTrue(data["panelHiddenNoVersions"])

        # Compare panel rendering & language refresh
        self.assertFalse(data["panelHiddenAfterCompare"])
        self.assertEqual(data["ariaExpandedOpen"], "true")
        self.assertEqual(data["rowCountZh"], 2)
        self.assertEqual(data["bestBadgesZhCount"], 1)
        self.assertEqual(data["secondRowBestBadgesCount"], 0)
        self.assertIn("后端主力版", data["zhPanelText"])
        self.assertIn("最佳匹配", data["zhPanelText"])
        self.assertIn("载入并分析", data["zhPanelText"])
        self.assertIn("Best Match", data["enPanelText"])
        self.assertIn("Load & Analyze", data["enPanelText"])
        self.assertIn("Collapse", data["enPanelText"])
        self.assertEqual(data["bestBadgesEnCount"], 1)

        # Load & Analyze linkage
        self.assertTrue(data["resumeMatchesStrong"])
        self.assertTrue(data["selectMatchesTopId"])
        self.assertEqual(data["nameAfterLoad"], "后端主力版")
        self.assertNotEqual(data["counterAfterLoad"], "0 字")
        self.assertFalse(data["resultHiddenAfterLoad"])
        self.assertGreater(float(data["fitScoreAfterLoad"].split("/")[0].strip()), 3.5)
        self.assertGreater(data["atsChildrenAfterLoad"], 0)
        self.assertIn("后端主力版", data["toastAfterLoad"])

        # Collapse, clear JD, and delete synchronization
        self.assertTrue(data["panelHiddenAfterClose"])
        self.assertEqual(data["ariaExpandedAfterClose"], "false")
        self.assertTrue(data["panelOpenBeforeClearJd"])
        self.assertTrue(data["panelHiddenAfterClearJd"])
        self.assertEqual(data["countBeforeDelete"], 2)
        self.assertEqual(data["countAfterDelete1"], 1)
        self.assertFalse(data["panelHiddenAfterDelete1"])
        self.assertTrue(data["panelHiddenAfterDeleteAll"])

    def test_byok_thinking_tags_cn_bullets_name_filter_and_analyze_state_guards(self) -> None:
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        app_js = (Path(__file__).resolve().parent.parent / "web" / "app.js").read_text(encoding="utf-8")

        js_probe = (
            r"""
const storage = {};
globalThis.localStorage = {
  getItem: k => (Object.prototype.hasOwnProperty.call(storage, k) ? storage[k] : null),
  setItem: (k, v) => { storage[k] = String(v); },
  removeItem: k => { delete storage[k]; }
};
const elements = {};
function makeEl(id, tag) {
  const attrs = {};
  const listeners = {};
  const classes = new Set();
  let _innerHTML = "";
  const el = {
    id: id || "",
    tagName: (tag || "DIV").toUpperCase(),
    value: "",
    textContent: "",
    get innerHTML() { return _innerHTML; },
    set innerHTML(v) { _innerHTML = String(v || ""); if (!_innerHTML) el.children = []; },
    hidden: false,
    disabled: false,
    checked: false,
    style: {},
    dataset: {},
    children: [],
    className: "",
    classList: {
      add: (...cs) => cs.forEach(c => classes.add(c)),
      remove: (...cs) => cs.forEach(c => classes.delete(c)),
      toggle: (c, force) => {
        if (force === undefined) {
          if (classes.has(c)) classes.delete(c); else classes.add(c);
        } else if (force) classes.add(c); else classes.delete(c);
      },
      contains: c => classes.has(c)
    },
    setAttribute: (k, v) => { attrs[k] = String(v); },
    getAttribute: k => (Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null),
    removeAttribute: k => { delete attrs[k]; },
    addEventListener: (ev, fn) => {
      listeners[ev] = listeners[ev] || [];
      listeners[ev].push(fn);
    },
    dispatch: (ev, evtObj) => {
      const fns = listeners[ev] || [];
      return fns.map(fn => fn(evtObj || { preventDefault: () => {}, stopPropagation: () => {}, target: el, currentTarget: el }));
    },
    appendChild: child => { el.children.push(child); return child; },
    insertBefore: child => { el.children.push(child); return child; },
    removeChild: child => { el.children = el.children.filter(c => c !== child); },
    querySelector: () => null,
    querySelectorAll: () => [],
    focus: () => {},
    select: () => {},
    scrollIntoView: () => {}
  };
  return el;
}
function getEl(id) {
  if (!elements[id]) elements[id] = makeEl(id, "DIV");
  return elements[id];
}
getEl("atsPreview").parentNode = makeEl("atsCard", "ARTICLE");
globalThis.setTimeout = () => 1;
globalThis.clearTimeout = () => {};
globalThis.document = {
  documentElement: { lang: "zh-CN", setAttribute: () => {} },
  title: "",
  body: makeEl("body", "BODY"),
  getElementById: id => getEl(id),
  querySelector: () => null,
  querySelectorAll: () => [],
  createElement: tag => makeEl("", tag),
  addEventListener: (ev, fn) => {
    if (ev === "DOMContentLoaded") globalThis.__domReadyFn = fn;
  }
};
globalThis.window = globalThis;
globalThis.location = { search: "", pathname: "/", origin: "http://127.0.0.1:8787" };
globalThis.matchMedia = () => ({ matches: false });
globalThis.addEventListener = () => {};
Object.defineProperty(globalThis, "navigator", { value: { language: "zh-CN" }, configurable: true, writable: true });
globalThis.fetch = () => Promise.reject(new Error("offline"));
globalThis.__OFFERFORGE_TEST__ = true;
"""
            + app_js
            + r"""
function walk(node, pred, acc) {
  acc = acc || [];
  if (!node) return acc;
  if (pred(node)) acc.push(node);
  if (Array.isArray(node.children)) {
    for (const c of node.children) walk(c, pred, acc);
  }
  return acc;
}
(async () => {
  const core = globalThis.__OFFERFORGE_TEST__;
  if (typeof globalThis.__domReadyFn === "function") {
    globalThis.__domReadyFn();
  }

  // 1. BYOK thinking tags & OpenAI-style array content
  const thinkJson = "<think>\nAnalyze [1] and [X%] before output.\n</think>\n```json\n[{\"original\":\"负责支付系统开发\",\"rewritten\":\"主导支付系统重构，将 P99 延迟降低 [X%]\",\"addedKeywords\":[\"Redis\"]}]\n```";
  const parsedThinkStar = core.parseByokRewriteResponse(thinkJson);

  const thinkingUpperJson = "<THINKING>Step [1]: check [2]\n</THINKING>\n[{\"original\":\"Built API\",\"rewritten\":\"Architected API reducing latency by [X%]\",\"addedKeywords\":[\"Python\"]}]";
  const parsedThinkingStar = core.parseByokRewriteResponse(thinkingUpperJson);

  const arrayMsgData = {
    choices: [{
      message: {
        content: [
          { type: "thinking", text: "internal reasoning [1]" },
          { type: "text", text: "<think>hidden [X%]</think>\nDear Hiring Manager,\nI drove 35% latency reduction." }
        ]
      }
    }]
  };
  const extractedArrayText = core.extractByokMessageText(arrayMsgData);
  const strippedArrayText = core.stripThinkingTags(extractedArrayText);

  let mockMode = "star";
  globalThis.fetch = async (url) => {
    if (String(url).includes("/api/analyze")) {
      return { ok: false, status: 503, json: async () => ({}) };
    }
    if (mockMode === "star") {
      return {
        ok: true,
        status: 200,
        json: async () => ({
          choices: [{
            message: {
              content: [
                { type: "text", text: "<think>Consider [1] and [X%]</think>" },
                { type: "text", text: "[{\"original\":\"负责订单系统\",\"rewritten\":\"重构订单核心链路，吞吐提升 [X%]\",\"addedKeywords\":[\"Kafka\"]}]" }
              ]
            }
          }]
        })
      };
    }
    return {
      ok: true,
      status: 200,
      json: async () => arrayMsgData
    };
  };

  const byokCfg = { provider: "deepseek", baseUrl: "https://api.deepseek.com/v1", model: "deepseek-reasoner", apiKey: "sk-test" };
  const starFromByok = await core.requestByokStarRewrites("负责订单系统", "需要 Kafka", ["Kafka"], "zh", byokCfg);
  mockMode = "cover";
  const coverFromByok = await core.requestByokCoverLetter("负责订单系统", "后端工程师", { matched_keywords: ["Kafka"] }, "en", "professional", byokCfg);

  // 2. Chinese numbered bullets, date prefix preservation & candidate name filtering
  const cnResume = [
    "资深产品经理 | 6年经验",
    "1、主导核心交易系统重构，峰值 QPS 提升 3 倍",
    "2）负责增长实验平台搭建，转化率提升 18%",
    "2023.06 负责支付网关重构，延迟降低 35%"
  ].join("\n");
  const cnHighlights = core.extractCoverLetterHighlights(cnResume, 3);
  const nameFromTitle = core.extractCandidateName("资深产品经理 | 6年经验\n邮箱: a@b.com");
  const nameFromEngTitle = core.extractCandidateName("高级前端工程师\n邮箱: a@b.com");
  const nameFromNumbered = core.extractCandidateName("1、主导核心交易系统重构\n2、提升转化率 20%");
  const nameAfterHr = core.extractCandidateName("---\n**林晓** | 资深产品经理\n邮箱: lin@example.com");

  // 3. #btnAnalyze empty input guard & same-JD interviewPracticedIds preservation
  const rEl = getEl("resumeInput");
  const jEl = getEl("jdInput");
  const btnAnalyze = getEl("btnAnalyze");
  const toastEl = getEl("toast");
  const starListEl = getEl("starRewriteList");
  const coverOutEl = getEl("coverLetterOutput");
  const interviewListEl = getEl("interviewList");
  const interviewProgressEl = getEl("interviewProgressBadge");

  const jdA = "高级后端工程师\n要求熟练掌握 Python、Redis、Kafka、Docker，具备高并发架构经验。";
  const jdB = "数据科学家\n要求熟练掌握 PyTorch、SQL、机器学习与 A/B 测试。";
  const resume1 = "林晓\n熟悉 Python 与 Redis，负责高并发接口优化，延迟降低 30%。";
  const resume2 = "林晓\n熟悉 Python、Redis 与 Kafka，负责高并发接口优化，延迟降低 40%。";

  rEl.value = resume1;
  jEl.value = jdA;
  await Promise.all(btnAnalyze.dispatch("click"));

  // Populate STAR rewrites, cover letter output, and mark first interview card practiced
  core.renderStarRewrites([{ original: "熟悉 Python", rewritten: "主导 Python 服务优化 [X%]", addedKeywords: ["Kafka"], mode: "offline" }], "offline");
  coverOutEl.value = "尊敬的招聘团队：这是一封已生成的求职信。";
  const practiceBtns1 = walk(interviewListEl, n => n.getAttribute("aria-pressed") !== null);
  if (practiceBtns1.length) practiceBtns1[0].dispatch("click");
  const progressAfterMark = interviewProgressEl.textContent;
  const starCountBeforeEmpty = starListEl.children.length;

  // Empty JD click -> must NOT clear STAR, cover letter, or practiced progress
  jEl.value = "   ";
  await Promise.all(btnAnalyze.dispatch("click"));
  const toastOnEmpty = toastEl.textContent;
  const starCountAfterEmpty = starListEl.children.length;
  const coverAfterEmpty = coverOutEl.value;
  const progressAfterEmpty = interviewProgressEl.textContent;

  // Same JD with edited resume -> practiced progress preserved
  rEl.value = resume2;
  jEl.value = jdA;
  await Promise.all(btnAnalyze.dispatch("click"));
  const progressAfterSameJd = interviewProgressEl.textContent;

  // Different JD -> practiced progress reset to 0
  jEl.value = jdB;
  await Promise.all(btnAnalyze.dispatch("click"));
  const progressAfterNewJd = interviewProgressEl.textContent;

  const out = {
    parsedThinkStarCount: parsedThinkStar.length,
    parsedThinkStarRewritten: parsedThinkStar[0] ? parsedThinkStar[0].rewritten : "",
    parsedThinkingStarCount: parsedThinkingStar.length,
    strippedArrayText,
    starFromByokCount: starFromByok.length,
    starFromByokOriginal: starFromByok[0] ? starFromByok[0].original : "",
    coverFromByok,
    cnHighlights,
    nameFromTitle,
    nameFromEngTitle,
    nameFromNumbered,
    nameAfterHr,
    progressAfterMark,
    starCountBeforeEmpty,
    toastOnEmpty,
    starCountAfterEmpty,
    coverAfterEmpty,
    progressAfterEmpty,
    progressAfterSameJd,
    progressAfterNewJd
  };
  if (typeof print === "function") {
    print(JSON.stringify(out));
  } else if (typeof console !== "undefined" && console.log) {
    console.log(JSON.stringify(out));
  }
})().catch(err => {
  if (typeof print === "function") print("JS_ERR: " + String(err && err.stack ? err.stack : err));
  if (typeof console !== "undefined" && console.error) console.error(err);
  if (typeof process !== "undefined" && process.exit) process.exit(1);
});
"""
        )

        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available for JS behavioral tests")

        self.assertEqual(proc.returncode, 0, msg=f"JS probe failed:\n{proc.stderr}")
        self.assertTrue(proc.stdout.strip(), msg=f"JS probe produced empty stdout; stderr:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        # 1. BYOK thinking tags & array content
        self.assertEqual(data["parsedThinkStarCount"], 1)
        self.assertIn("[X%]", data["parsedThinkStarRewritten"])
        self.assertEqual(data["parsedThinkingStarCount"], 1)
        self.assertNotIn("<think>", data["strippedArrayText"])
        self.assertNotIn("internal reasoning", data["strippedArrayText"])
        self.assertIn("Dear Hiring Manager", data["strippedArrayText"])
        self.assertEqual(data["starFromByokCount"], 1)
        self.assertEqual(data["starFromByokOriginal"], "负责订单系统")
        self.assertNotIn("<think>", data["coverFromByok"])
        self.assertIn("35% latency reduction", data["coverFromByok"])

        # 2. Chinese numbered bullets, date prefix preservation & candidate name filtering
        self.assertEqual(
            data["cnHighlights"],
            [
                "主导核心交易系统重构，峰值 QPS 提升 3 倍",
                "负责增长实验平台搭建，转化率提升 18%",
                "2023.06 负责支付网关重构，延迟降低 35%",
            ],
        )
        self.assertEqual(data["nameFromTitle"], "")
        self.assertEqual(data["nameFromEngTitle"], "")
        self.assertEqual(data["nameFromNumbered"], "")
        self.assertEqual(data["nameAfterHr"], "林晓")

        # 3. #btnAnalyze empty input guard & same-JD interviewPracticedIds preservation
        self.assertIn("1 / ", data["progressAfterMark"])
        self.assertGreater(data["starCountBeforeEmpty"], 0)
        self.assertTrue(len(data["toastOnEmpty"]) > 0)
        self.assertEqual(data["starCountAfterEmpty"], data["starCountBeforeEmpty"])
        self.assertEqual(data["coverAfterEmpty"], "尊敬的招聘团队：这是一封已生成的求职信。")
        self.assertEqual(data["progressAfterEmpty"], data["progressAfterMark"])
        self.assertIn("1 / ", data["progressAfterSameJd"])
        self.assertIn("0 / ", data["progressAfterNewJd"])

    def test_tech_synonyms_dedup_camel_case_csharp_dotnet_and_dual_engine_parity(self) -> None:
        # 1. JS framework variants: React.js/Vue.js/Next.js/Node.js JD vs React/Vue/NextJS/NodeJS resume
        js_jd = (
            "Hiring Frontend Engineer proficient in React.js, Vue.js, Next.js, and Node.js.\n"
            "Requirements: Bachelor or Master degree in Computer Science, Core Web Systems, PTO benefits."
        )
        js_resume = (
            "Senior Frontend Engineer with 6 years building production apps.\n"
            "- Built React and Vue component libraries cutting bundle size by 38% across 120k+ users.\n"
            "- Delivered NextJS and NodeJS SSR services reducing p99 latency by 45% and saving $150k/yr.\n"
            "- Led frontend architecture migrations improving release velocity by 2.5x."
        )
        py_js_terms = extract_keywords(js_jd, max_terms=20)
        py_js_terms_lower = [k.lower() for k in py_js_terms]
        for expected in ("react", "vue", "next.js", "node.js"):
            self.assertIn(expected, py_js_terms_lower)
        self.assertNotIn("react.js", py_js_terms_lower)
        self.assertNotIn("vue.js", py_js_terms_lower)
        for noise in ("bachelor", "master", "pto", "product", "systems", "computer", "science", "core", "web", "qps"):
            self.assertNotIn(noise, py_js_terms_lower)

        py_js_fit = analyze_job_fit(js_resume, js_jd)
        py_js_matched_lower = [k.lower() for k in py_js_fit["matched_keywords"]]
        for expected in ("react", "vue", "next.js", "node.js"):
            self.assertIn(expected, py_js_matched_lower)
        self.assertEqual(py_js_fit["missing_keywords"], [])

        # 1b. Unspaced slash-joined JS frameworks (31 chars) must not truncate into "ode.js"
        js_slash_jd = "Skills: React.js/Vue.js/Next.js/Node.js"
        js_slash_resume = "Built apps with React/Vue/NextJS/NodeJS improving speed by 40%."
        py_js_slash_terms_lower = [k.lower() for k in extract_keywords(js_slash_jd, max_terms=20)]
        for expected in ("react", "vue", "next.js", "node.js"):
            self.assertIn(expected, py_js_slash_terms_lower)
        self.assertNotIn("react.js", py_js_slash_terms_lower)
        self.assertNotIn("vue.js", py_js_slash_terms_lower)
        self.assertNotIn("ode.js", py_js_slash_terms_lower)
        py_js_slash_fit = analyze_job_fit(js_slash_resume, js_slash_jd)
        self.assertEqual(py_js_slash_fit["missing_keywords"], [])

        # 2. Bidirectional matching: Golang/K8s/Postgres/AB测试 vs Go/Kubernetes/PostgreSQL/A/B testing
        syn_jd_a = "熟悉 Golang/K8s/Postgres/AB测试 与 机器学习，具备后端开发经验。"
        syn_res_a = (
            "Senior Backend Engineer with 7 years of experience.\n"
            "- Architected Go services on Kubernetes and PostgreSQL handling 80k+ req/s (+40% throughput).\n"
            "- Designed A/B testing and machine learning ranking pipelines lifting conversion by 19% ($220k ARR).\n"
            "- Automated CI/CD deployments cutting release cycle by 3x."
        )
        py_syn_a_terms_lower = [k.lower() for k in extract_keywords(syn_jd_a, max_terms=20)]
        self.assertNotIn("测试", py_syn_a_terms_lower)
        py_syn_a = analyze_job_fit(syn_res_a, syn_jd_a)
        py_syn_a_matched_lower = [k.lower() for k in py_syn_a["matched_keywords"]]
        for expected in ("golang", "k8s", "postgres", "ab测试", "机器学习"):
            self.assertIn(expected, py_syn_a_matched_lower)
        self.assertEqual(py_syn_a["missing_keywords"], [])

        # Reverse direction & dedup when both Go and Golang appear in JD
        syn_jd_b = "Skills: Go, Golang, Kubernetes, PostgreSQL, A/B testing, CI/CD, REST API."
        syn_res_b = (
            "Backend Engineer.\n"
            "- Built Golang microservices on K8s and Postgres cutting latency by 50%.\n"
            "- Owned AB测试 experiments, CICD pipelines, and RESTful APIs boosting retention +24% ($180k saved).\n"
            "- Delivered 4 major platform upgrades."
        )
        py_syn_b_terms_lower = [k.lower() for k in extract_keywords(syn_jd_b, max_terms=20)]
        self.assertIn("go", py_syn_b_terms_lower)
        self.assertNotIn("golang", py_syn_b_terms_lower)
        py_syn_b = analyze_job_fit(syn_res_b, syn_jd_b)
        self.assertEqual(py_syn_b["missing_keywords"], [])

        # 3. Lowercase-start camelCase tech terms + C# + .NET + noise suppression
        camel_jd = (
            "Product Engineer role requiring gRPC, iOS, macOS, vLLM, eBPF, C#, and .NET.\n"
            "Bachelor/Master in Computer Science preferred; unlimited PTO; 50k QPS Core Web Systems."
        )
        camel_resume = (
            "Staff Systems Engineer with 8 years of experience.\n"
            "- Built gRPC and eBPF telemetry services in C# and .NET handling 60k+ req/s (+35% efficiency).\n"
            "- Shipped iOS and macOS client SDKs integrated with vLLM inference cutting latency by 42% ($300k saved).\n"
            "- Led cross-team architecture reviews across 15 engineers."
        )
        py_camel_terms_lower = [k.lower() for k in extract_keywords(camel_jd, max_terms=20)]
        for expected in ("grpc", "ios", "macos", "vllm", "ebpf", "c#", ".net"):
            self.assertIn(expected, py_camel_terms_lower)
        self.assertNotIn("net", py_camel_terms_lower)
        for noise in ("bachelor", "master", "pto", "product", "systems", "computer", "science", "core", "web", "qps"):
            self.assertNotIn(noise, py_camel_terms_lower)
        py_camel_fit = analyze_job_fit(camel_resume, camel_jd)
        self.assertEqual(py_camel_fit["missing_keywords"], [])

        # 4. Strict Python <-> JS offline dual-engine parity
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        cases = [
            ("js_fw", js_resume, js_jd),
            ("js_slash", js_slash_resume, js_slash_jd),
            ("syn_a", syn_res_a, syn_jd_a),
            ("syn_b", syn_res_b, syn_jd_b),
            ("camel", camel_resume, camel_jd),
        ]
        js_probe = (
            "globalThis.__OFFERFORGE_TEST__ = true;\n"
            + app_js
            + "\nconst core = globalThis.__OFFERFORGE_TEST__;\n"
            + f"const cases = {json.dumps(cases)};\n"
            + """
const out = {};
for (const [name, res, jd] of cases) {
  const r = core.analyzeOffline(res, jd);
  out[name] = {
    fit_score: r.fit_score,
    ats_pct: r.ats_pct,
    matched_keywords: r.matched_keywords,
    missing_keywords: r.missing_keywords
  };
}
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )
        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        self.assertIsNotNone(proc, "Neither node nor jsc available for dual-engine parity test")
        self.assertEqual(proc.returncode, 0, f"JS dual-engine probe failed:\n{proc.stderr}")
        js_out = json.loads(proc.stdout.strip().splitlines()[-1])

        py_results = {
            "js_fw": py_js_fit,
            "js_slash": py_js_slash_fit,
            "syn_a": py_syn_a,
            "syn_b": py_syn_b,
            "camel": py_camel_fit,
        }
        for name, py_res in py_results.items():
            js_res = js_out[name]
            self.assertEqual(js_res["matched_keywords"], py_res["matched_keywords"], f"{name} matched_keywords mismatch")
            self.assertEqual(js_res["missing_keywords"], py_res["missing_keywords"], f"{name} missing_keywords mismatch")
            self.assertEqual(js_res["fit_score"], py_res["fit_score"], f"{name} fit_score mismatch")
            self.assertEqual(js_res["ats_pct"], py_res["ats_pct"], f"{name} ats_pct mismatch")

    def test_interview_prep_notes_persistence_and_markdown_export(self):
        html = Path("web/index.html").read_text(encoding="utf-8")
        app_js = Path("web/app.js").read_text(encoding="utf-8")

        # 1. HTML structure: header action buttons inside #interviewCard
        self.assertIn('id="btnCopyAllFlashcards"', html)
        self.assertIn('id="btnExportInterviewPrep"', html)
        self.assertIn('data-i18n="btnCopyAllFlashcards"', html)
        self.assertIn('data-i18n="btnExportInterviewPrep"', html)
        ic_start = html.index('id="interviewCard"')
        ic_end = html.index("</article>", ic_start)
        ic_block = html[ic_start:ic_end]
        self.assertIn('id="btnToggleAllFlashcards"', ic_block)
        self.assertIn('id="btnCopyAllFlashcards"', ic_block)
        self.assertIn('id="btnExportInterviewPrep"', ic_block)

        # 2. Pure logic + DOM persistence + cross-refresh + multi-JD isolation + export
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            """
const backingStore = {};
globalThis.localStorage = {
  getItem(k) { return Object.prototype.hasOwnProperty.call(backingStore, k) ? backingStore[k] : null; },
  setItem(k, v) { backingStore[k] = String(v); },
  removeItem(k) { delete backingStore[k]; }
};

function makeEl(tag, id) {
  const attrs = {};
  const listeners = {};
  const el = {
    tagName: String(tag || "div").toUpperCase(),
    id: id || "",
    className: "",
    textContent: "",
    _innerHTML: "",
    get innerHTML() { return this._innerHTML; },
    set innerHTML(v) { this._innerHTML = String(v || ""); if (!this._innerHTML) this.children = []; },
    value: "",
    placeholder: "",
    hidden: false,
    disabled: false,
    rows: 0,
    maxLength: 0,
    style: {},
    children: [],
    dataset: {},
    setAttribute(k, v) { attrs[k] = String(v); if (k === "id") this.id = String(v); },
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null; },
    addEventListener(ev, fn) { (listeners[ev] = listeners[ev] || []).push(fn); },
    dispatch(ev, payload) { (listeners[ev] || []).forEach(fn => fn(payload || {})); },
    click() { this.dispatch("click", { preventDefault() {} }); },
    appendChild(child) { this.children.push(child); return child; },
    removeChild(child) {
      const idx = this.children.indexOf(child);
      if (idx >= 0) this.children.splice(idx, 1);
      return child;
    },
    querySelectorAll(sel) {
      const out = [];
      const walk = node => {
        if (!node || !node.children) return;
        for (const c of node.children) {
          if (sel === "textarea" && c.tagName === "TEXTAREA") out.push(c);
          else if (sel === "button" && c.tagName === "BUTTON") out.push(c);
          else if (sel.startsWith("[data-fc-note-badge]") && c.getAttribute("data-fc-note-badge") !== null) out.push(c);
          walk(c);
        }
      };
      walk(this);
      return out;
    }
  };
  return el;
}

const domIds = [
  "resultSection", "fitScoreNum", "verdictLabel", "atsPctLabel",
  "matchedKw", "missingKw", "suggestionsList",
  "interviewCard", "interviewProgressBadge", "btnToggleAllFlashcards",
  "btnCopyAllFlashcards", "btnExportInterviewPrep", "interviewList",
  "atsPreview", "shareCardStudio", "toast"
];
const domMap = {};
domIds.forEach(id => { domMap[id] = makeEl("div", id); });
const downloadedFiles = [];
let lastCopiedText = "";

globalThis.Blob = class FakeBlob {
  constructor(parts, opts) { this.parts = parts; this.type = (opts && opts.type) || ""; }
};
globalThis.URL = {
  createObjectURL(blob) { return "blob:fake:" + (blob.parts || []).join(""); },
  revokeObjectURL() {}
};
Object.defineProperty(globalThis, "navigator", {
  value: {
    clipboard: {
      writeText(txt) { lastCopiedText = String(txt || ""); return Promise.resolve(); }
    }
  },
  configurable: true,
  writable: true
});
globalThis.document = {
  body: {
    appendChild(el) {
      if (el && el.tagName === "A" && el.download) {
        downloadedFiles.push({ download: el.download, href: el.href });
      }
      return el;
    },
    removeChild() {}
  },
  getElementById(id) { return domMap[id] || null; },
  createElement(tag) { return makeEl(tag, ""); },
  querySelectorAll() { return []; },
  addEventListener() {}
};

globalThis.__OFFERFORGE_TEST__ = true;
"""
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;

// A. Pure function tests: storage cap (30), note truncation (1200), empty pruning
const manyRaw = {};
for (let i = 1; i <= 35; i++) {
  manyRaw["JD " + i] = {
    practicedIds: ["fc_core", "fc_core"],
    notes: { fc_core: "x".repeat(1350), fc_empty: "   " },
    updatedAt: i * 1000
  };
}
const normalized = core.normalizeInterviewPrepStore(manyRaw);
const normalizedKeys = Object.keys(normalized);

// B. Formatters: outline with/without note, markdown export, filename sanitization
const sampleRes = core.analyzeOffline(core.SAMPLE_RESUME, core.SAMPLE_JD);
const zhCards = core.buildInterviewFlashcards(sampleRes, "zh");
const enCards = core.buildInterviewFlashcards(sampleRes, "en");
const outlineNoNote = core.formatFlashcardOutline(zhCards[0], "zh");
const outlineWithNoteZh = core.formatFlashcardOutline(zhCards[0], "zh", "重点讲 Q3 转化率提升 24%");
const outlineWithNoteEn = core.formatFlashcardOutline(enCards[0], "en", "Highlight 24% conversion lift in Q3");

const mdZh = core.formatInterviewPrepMarkdown(
  zhCards,
  { [zhCards[0].id]: "我的 STAR 案例：主导检索重构" },
  { lang: "zh", roleTitle: "高级 AI 产品经理", practicedIds: [zhCards[0].id] }
);
const mdEn = core.formatInterviewPrepMarkdown(
  enCards,
  { [enCards[1].id]: "30-day ramp plan on Kubernetes" },
  { lang: "en", roleTitle: "Senior AI PM", practicedIds: new Set([enCards[0].id, enCards[1].id]) }
);

const fnUnsafe = core.formatInterviewPrepFilename("../../Senior AI/PM:Lead*2026?", "en");
const fnEmptyZh = core.formatInterviewPrepFilename("   ", "zh");
const fnEmptyEn = core.formatInterviewPrepFilename("", "en");

// C. DOM + localStorage persistence, cross-refresh restore, multi-JD isolation
const jdA = "岗位：高级 AI 产品经理\\n要求：Python、SQL、A/B 测试、LLM";
const jdASameSpaces = "  岗位：高级 AI 产品经理   要求：Python、SQL、A/B 测试、LLM  ";
const jdB = "Role: Frontend Staff Engineer\\nRequirements: TypeScript, React, GraphQL";

const resA = core.analyzeOffline(core.SAMPLE_RESUME, jdA);
const resB = core.analyzeOffline(core.SAMPLE_RESUME, jdB);

core.renderResult(resA, core.SAMPLE_RESUME, jdA);
const listA = domMap.interviewList;
const buttonsA = listA.querySelectorAll("button");
// Card 0 buttons: [0]=toggle, [1]=practice, [2]=copy
buttonsA[1].click();
const textareasA = listA.querySelectorAll("textarea");
textareasA[0].value = "第一题个人笔记：主导增长实验 +18%";
textareasA[0].dispatch("input");
const badgesAfterNote = listA.querySelectorAll("[data-fc-note-badge]").map(b => !b.hidden);
const progressAfterPracticeA = domMap.interviewProgressBadge.textContent;

// Switch to JD B -> isolated (0 / 5, empty notes)
core.renderResult(resB, core.SAMPLE_RESUME, jdB);
const progressB = domMap.interviewProgressBadge.textContent;
const noteB0 = domMap.interviewList.querySelectorAll("textarea")[0].value;
const badgesB = domMap.interviewList.querySelectorAll("[data-fc-note-badge]").map(b => !b.hidden);

// Switch back to JD A (with normalized whitespace) -> restored!
core.renderResult(resA, core.SAMPLE_RESUME, jdASameSpaces);
const progressRestoredA = domMap.interviewProgressBadge.textContent;
const noteRestoredA0 = domMap.interviewList.querySelectorAll("textarea")[0].value;
const badgesRestoredA = domMap.interviewList.querySelectorAll("[data-fc-note-badge]").map(b => !b.hidden);

const storedRaw = JSON.parse(backingStore[core.INTERVIEW_PREP_STORAGE_KEY] || "{}");

const out = {
  storageKey: core.INTERVIEW_PREP_STORAGE_KEY,
  maxRecords: core.MAX_INTERVIEW_PREP_RECORDS,
  maxNoteChars: core.MAX_INTERVIEW_NOTE_CHARS,
  normalizedCount: normalizedKeys.length,
  hasNewestJd: Object.prototype.hasOwnProperty.call(normalized, "JD 35"),
  hasOldestJd: Object.prototype.hasOwnProperty.call(normalized, "JD 1"),
  truncatedNoteLen: normalized["JD 35"].notes.fc_core.length,
  prunedEmptyNote: !Object.prototype.hasOwnProperty.call(normalized["JD 35"].notes, "fc_empty"),
  dedupedPracticedLen: normalized["JD 35"].practicedIds.length,
  outlineNoNote,
  outlineWithNoteZh,
  outlineWithNoteEn,
  mdZh,
  mdEn,
  fnUnsafe,
  fnEmptyZh,
  fnEmptyEn,
  badgesAfterNote,
  progressAfterPracticeA,
  progressB,
  noteB0,
  badgesB,
  progressRestoredA,
  noteRestoredA0,
  badgesRestoredA,
  storedKeyCount: Object.keys(storedRaw).length
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        self.assertIsNotNone(proc, "Neither node nor jsc available for interview prep test")
        self.assertEqual(proc.returncode, 0, f"Interview prep JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertEqual(data["storageKey"], "offerforge_interview_prep")
        self.assertEqual(data["maxRecords"], 30)
        self.assertEqual(data["maxNoteChars"], 1200)
        self.assertEqual(data["normalizedCount"], 30)
        self.assertTrue(data["hasNewestJd"])
        self.assertFalse(data["hasOldestJd"])
        self.assertEqual(data["truncatedNoteLen"], 1200)
        self.assertTrue(data["prunedEmptyNote"])
        self.assertEqual(data["dedupedPracticedLen"], 1)

        self.assertNotIn("我的答题笔记", data["outlineNoNote"])
        self.assertIn("我的答题笔记：", data["outlineWithNoteZh"])
        self.assertIn("重点讲 Q3 转化率提升 24%", data["outlineWithNoteZh"])
        self.assertIn("My Answer Notes:", data["outlineWithNoteEn"])
        self.assertIn("Highlight 24% conversion lift in Q3", data["outlineWithNoteEn"])

        self.assertIn("# 面试备忘 · 高级 AI 产品经理", data["mdZh"])
        self.assertIn("已练 1 / 5", data["mdZh"])
        self.assertIn("我的 STAR 案例：主导检索重构", data["mdZh"])
        self.assertIn("## 5.", data["mdZh"])
        self.assertIn("# Interview Prep Notes · Senior AI PM", data["mdEn"])
        self.assertIn("Practiced 2 / 5", data["mdEn"])
        self.assertIn("30-day ramp plan on Kubernetes", data["mdEn"])

        self.assertTrue(data["fnUnsafe"].startswith("interview-prep-en-"))
        self.assertTrue(data["fnUnsafe"].endswith(".md"))
        self.assertNotIn("..", data["fnUnsafe"])
        self.assertNotIn("/", data["fnUnsafe"])
        self.assertEqual(data["fnEmptyZh"], "interview-prep-zh-position.md")
        self.assertEqual(data["fnEmptyEn"], "interview-prep-en-general.md")

        self.assertEqual(data["progressAfterPracticeA"], "已练 1 / 5")
        self.assertTrue(data["badgesAfterNote"][0])
        self.assertFalse(data["badgesAfterNote"][1])
        self.assertEqual(data["progressB"], "已练 0 / 5")
        self.assertEqual(data["noteB0"], "")
        self.assertEqual(data["badgesB"], [False, False, False, False, False])
        self.assertEqual(data["progressRestoredA"], "已练 1 / 5")
        self.assertEqual(data["noteRestoredA0"], "第一题个人笔记：主导增长实验 +18%")
        self.assertTrue(data["badgesRestoredA"][0])
        self.assertEqual(data["storedKeyCount"], 1)

    def test_result_workspace_tabs_print_guard_and_analyze_shortcuts(self) -> None:
        css_text = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

        # CSS checks: .result-tabs flex-wrap, author-display [hidden] overrides & @media print guard
        self.assertRegex(
            css_text,
            r"\.result-tabs\s*\{[^}]*flex-wrap\s*:\s*wrap",
            ".result-tabs must enable flex-wrap: wrap for 390px mobile zero overflow",
        )
        print_block_match = re.search(r"@media\s+print\s*\{([\s\S]*)\}\s*$", css_text)
        self.assertIsNotNone(print_block_match, "Expected @media print block in styles.css")
        screen_css = css_text[: print_block_match.start()]
        self.assertRegex(
            screen_css,
            r"\.grid-2\[hidden\][^{]*\{[^}]*display\s*:\s*none",
            "styles.css must hide .grid-2[hidden] to override author display: grid",
        )
        self.assertRegex(
            screen_css,
            r"\.result-tabs\[hidden\][^{]*\{[^}]*display\s*:\s*none",
            "styles.css must hide .result-tabs[hidden] to override author display: flex",
        )
        self.assertRegex(
            print_block_match.group(1),
            r"\.ats-print-card\[hidden\]\s*\{\s*display\s*:\s*block\s*!important\s*;\s*\}",
            "@media print must force .ats-print-card[hidden] { display: block !important; }",
        )

        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            """
const store = Object.create(null);
globalThis.localStorage = {
  getItem: k => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); },
  removeItem: k => { delete store[k]; }
};

function makeClassList(el) {
  const getSet = () => new Set(String(el.className || "").split(/\\s+/).filter(Boolean));
  const sync = s => { el.className = Array.from(s).join(" "); };
  return {
    add: (...cls) => { const s = getSet(); cls.forEach(c => s.add(c)); sync(s); },
    remove: (...cls) => { const s = getSet(); cls.forEach(c => s.delete(c)); sync(s); },
    contains: c => getSet().has(c),
    toggle: (c, force) => {
      const s = getSet();
      const on = force === undefined ? !s.has(c) : Boolean(force);
      if (on) s.add(c); else s.delete(c);
      sync(s);
      return on;
    }
  };
}

const byId = Object.create(null);
function makeEl(tag, id, cls) {
  const attrs = Object.create(null);
  const listeners = Object.create(null);
  const el = {
    tagName: String(tag || "div").toUpperCase(),
    id: id || "",
    className: cls || "",
    children: [],
    parentNode: null,
    hidden: false,
    value: "",
    textContent: "",
    style: {},
    setAttribute: (k, v) => { attrs[k] = String(v); },
    getAttribute: k => (Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null),
    addEventListener: (ev, fn) => { (listeners[ev] = listeners[ev] || []).push(fn); },
    dispatchEvent: (ev, payload) => {
      (listeners[ev] || []).forEach(fn => fn(payload || {}));
    },
    click: () => {
      el.clickCount = (el.clickCount || 0) + 1;
      (listeners.click || []).forEach(fn => fn({}));
    },
    appendChild: child => {
      child.parentNode = el;
      el.children.push(child);
      if (child.id) byId[child.id] = child;
      return child;
    },
    insertBefore: (child, ref) => {
      child.parentNode = el;
      const idx = el.children.indexOf(ref);
      if (idx >= 0) el.children.splice(idx, 0, child);
      else el.children.push(child);
      if (child.id) byId[child.id] = child;
      return child;
    },
    querySelectorAll: sel => {
      const res = [];
      const visit = node => {
        for (const ch of node.children) {
          if (
            (sel === "[data-result-tab]" && ch.getAttribute("data-result-tab") !== null) ||
            (sel === "[data-ats-preset]" && ch.getAttribute("data-ats-preset") !== null) ||
            (sel === "[data-i18n]" && ch.getAttribute("data-i18n") !== null) ||
            (sel === "[data-i18n-placeholder]" && ch.getAttribute("data-i18n-placeholder") !== null)
          ) {
            res.push(ch);
          }
          visit(ch);
        }
      };
      visit(el);
      return res;
    }
  };
  el.classList = makeClassList(el);
  if (el.id) byId[el.id] = el;
  return el;
}

const root = makeEl("div", "root", "");
const resumeInput = makeEl("textarea", "resumeInput", "");
const jdInput = makeEl("textarea", "jdInput", "");
const resumeCount = makeEl("span", "resumeCount", "");
const jdCount = makeEl("span", "jdCount", "");
const planBadge = makeEl("span", "planBadge", "");
const btnLangToggle = makeEl("button", "btnLangToggle", "btn");
const btnSample = makeEl("button", "btnSample", "btn");
const btnAnalyze = makeEl("button", "btnAnalyze", "btn btn-primary");
const btnPrintPdf = makeEl("button", "btnPrintPdf", "btn");
const btnOpenLicense = makeEl("button", "btnOpenLicense", "btn");
const btnCloseLicense = makeEl("button", "btnCloseLicense", "btn");
const btnVerifyLicense = makeEl("button", "btnVerifyLicense", "btn");
const licenseModal = makeEl("div", "licenseModal", "modal-bg");
const licenseInput = makeEl("input", "licenseInput", "");
const toastEl = makeEl("div", "toast", "toast");
const trackerList = makeEl("div", "trackerList", "");
const trackerCountBadge = makeEl("span", "trackerCountBadge", "pill");

const resultSection = makeEl("section", "resultSection", "");
const scoreCard = makeEl("article", "scoreCard", "card no-print");
const diagnoseGrid = makeEl("div", "diagnoseGrid", "grid-2 no-print");
const starCard = makeEl("article", "starStudioCard", "card no-print");
const shareCard = makeEl("article", "shareCardStudio", "card no-print");
const coverCard = makeEl("article", "coverLetterCard", "card no-print");
const atsCard = makeEl("article", "atsCard", "card");
const atsPreview = makeEl("div", "atsPreview", "ats-sheet");
atsCard.appendChild(atsPreview);

[scoreCard, diagnoseGrid, starCard, shareCard, coverCard, atsCard].forEach(c => resultSection.appendChild(c));
[
  resumeInput, jdInput, resumeCount, jdCount, planBadge, btnLangToggle,
  btnSample, btnAnalyze, btnPrintPdf, btnOpenLicense, btnCloseLicense,
  btnVerifyLicense, licenseModal, licenseInput, toastEl, trackerList,
  trackerCountBadge, resultSection
].forEach(c => root.appendChild(c));

const docListeners = Object.create(null);
globalThis.document = {
  documentElement: { lang: "zh-CN" },
  title: "",
  getElementById: id => byId[id] || null,
  createElement: tag => makeEl(tag, "", ""),
  querySelectorAll: sel => root.querySelectorAll(sel),
  addEventListener: (ev, fn) => { (docListeners[ev] = docListeners[ev] || []).push(fn); }
};

globalThis.__OFFERFORGE_TEST__ = true;
"""
            + app_js
            + """
const core = globalThis.__OFFERFORGE_TEST__;
const zhKeys = Object.keys(core.I18N.zh).sort();
const enKeys = Object.keys(core.I18N.en).sort();

const normalizeCases = {
  empty: core.normalizeResultTab(""),
  nil: core.normalizeResultTab(null),
  undef: core.normalizeResultTab(undefined),
  bad: core.normalizeResultTab("unknown"),
  upper: core.normalizeResultTab(" STAR "),
  cover: core.normalizeResultTab("Cover"),
  ats: core.normalizeResultTab("ats"),
  all: core.normalizeResultTab("all")
};

// Mount tabs directly & verify DOM placement and idempotency
const bar1 = core.mountResultWorkspaceTabs();
const bar2 = core.mountResultWorkspaceTabs();
const mountedIndex = resultSection.children.indexOf(bar1);
const tabButtons = bar1.children.map(b => ({
  role: b.getAttribute("role"),
  tab: b.getAttribute("data-result-tab"),
  selected: b.getAttribute("aria-selected"),
  text: b.textContent
}));
const atsCardHasClass = atsCard.classList.contains("ats-print-card");

// Visibility matrix for every tab
const matrix = {};
core.RESULT_TABS.forEach(tab => {
  core.applyResultTab(tab, true);
  matrix[tab] = {
    scoreHidden: scoreCard.hidden,
    tabsHidden: bar1.hidden,
    diagnoseHidden: diagnoseGrid.hidden,
    starHidden: starCard.hidden,
    coverHidden: coverCard.hidden,
    shareHidden: shareCard.hidden,
    atsHidden: atsCard.hidden,
    selectedTabs: bar1.children
      .filter(b => b.getAttribute("aria-selected") === "true")
      .map(b => b.getAttribute("data-result-tab")),
    stored: globalThis.localStorage.getItem(core.RESULT_TAB_STORAGE_KEY)
  };
});

// Persistence: persist=true saves, persist=false does not overwrite, remount restores saved tab
core.applyResultTab("cover", true);
const storedAfterCover = globalThis.localStorage.getItem(core.RESULT_TAB_STORAGE_KEY);
core.applyResultTab("ats", false);
const storedAfterNoPersist = globalThis.localStorage.getItem(core.RESULT_TAB_STORAGE_KEY);
core.mountResultWorkspaceTabs();
const restoredCoverVisible = !coverCard.hidden && starCard.hidden && atsCard.hidden;

// Un-analyzed PDF export view protection while focused on non-ATS tab
core.applyResultTab("star", true);
const atsHiddenOnStar = atsCard.hidden;
core.setAnalysisCardsVisible(false);
const pdfOnlyView = {
  scoreHidden: scoreCard.hidden,
  tabsHidden: bar1.hidden,
  diagnoseHidden: diagnoseGrid.hidden,
  starHidden: starCard.hidden,
  coverHidden: coverCard.hidden,
  shareHidden: shareCard.hidden,
  atsHidden: atsCard.hidden
};
core.setAnalysisCardsVisible(true);
const restoredStarAfterPdf = {
  scoreHidden: scoreCard.hidden,
  tabsHidden: bar1.hidden,
  starHidden: starCard.hidden,
  diagnoseHidden: diagnoseGrid.hidden,
  atsHidden: atsCard.hidden
};

// Bilingual switch updates aria-label and tab button labels
core.applyLanguage("en", false);
const enAria = bar1.getAttribute("aria-label");
const enLabels = bar1.children.map(b => b.textContent);
core.applyLanguage("zh", false);
const zhAria = bar1.getAttribute("aria-label");
const zhLabels = bar1.children.map(b => b.textContent);

// Trigger DOMContentLoaded to verify Ctrl+Enter / Cmd+Enter shortcuts on #resumeInput & #jdInput
(docListeners.DOMContentLoaded || []).forEach(fn => fn());
let shortcutClicks = 0;
btnAnalyze.click = () => { shortcutClicks += 1; };

let preventedCount = 0;
const makeKeyEv = (key, opts) => Object.assign({
  key,
  ctrlKey: false,
  metaKey: false,
  preventDefault: () => { preventedCount += 1; }
}, opts || {});

resumeInput.dispatchEvent("keydown", makeKeyEv("Enter"));
const afterPlainEnter = shortcutClicks;
resumeInput.dispatchEvent("keydown", makeKeyEv("Enter", { ctrlKey: true }));
const afterResumeCtrlEnter = shortcutClicks;
resumeInput.dispatchEvent("keydown", makeKeyEv("Enter", { metaKey: true }));
const afterResumeCmdEnter = shortcutClicks;
jdInput.dispatchEvent("keydown", makeKeyEv("Enter", { ctrlKey: true }));
const afterJdCtrlEnter = shortcutClicks;
jdInput.dispatchEvent("keydown", makeKeyEv("Enter", { metaKey: true }));
const afterJdCmdEnter = shortcutClicks;

const out = {
  i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
  resultTabs: core.RESULT_TABS,
  storageKey: core.RESULT_TAB_STORAGE_KEY,
  normalizeCases,
  idempotent: bar1 === bar2,
  mountedIndex,
  barRole: bar1.getAttribute("role"),
  barHasNoPrint: bar1.classList.contains("no-print"),
  barHasResultTabs: bar1.classList.contains("result-tabs"),
  tabButtons,
  atsCardHasClass,
  matrix,
  storedAfterCover,
  storedAfterNoPersist,
  restoredCoverVisible,
  atsHiddenOnStar,
  pdfOnlyView,
  restoredStarAfterPdf,
  enAria,
  enLabels,
  zhAria,
  zhLabels,
  afterPlainEnter,
  afterResumeCtrlEnter,
  afterResumeCmdEnter,
  afterJdCtrlEnter,
  afterJdCmdEnter,
  preventedCount
};
if (typeof console !== "undefined" && console.log) {
  console.log(JSON.stringify(out));
} else if (typeof print === "function") {
  print(JSON.stringify(out));
}
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)

        self.assertIsNotNone(proc, "Neither node nor jsc available for workspace tabs test")
        self.assertEqual(proc.returncode, 0, f"Workspace tabs JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(data["i18nEqual"])
        self.assertEqual(data["resultTabs"], ["all", "diagnose", "star", "cover", "share", "ats"])
        self.assertEqual(data["storageKey"], "offerforge_result_tab")
        self.assertEqual(
            data["normalizeCases"],
            {
                "empty": "all",
                "nil": "all",
                "undef": "all",
                "bad": "all",
                "upper": "star",
                "cover": "cover",
                "ats": "ats",
                "all": "all",
            },
        )
        self.assertTrue(data["idempotent"])
        self.assertEqual(data["mountedIndex"], 1)
        self.assertEqual(data["barRole"], "tablist")
        self.assertTrue(data["barHasNoPrint"])
        self.assertTrue(data["barHasResultTabs"])
        self.assertTrue(data["atsCardHasClass"])
        self.assertEqual(len(data["tabButtons"]), 6)
        self.assertEqual([b["tab"] for b in data["tabButtons"]], ["all", "diagnose", "star", "cover", "share", "ats"])
        self.assertTrue(all(b["role"] == "tab" for b in data["tabButtons"]))
        self.assertEqual(data["tabButtons"][0]["selected"], "true")

        # Verify visibility matrix across all 6 tabs
        expected_visible_panel = {
            "all": {"diagnose", "star", "cover", "share", "ats"},
            "diagnose": {"diagnose"},
            "star": {"star"},
            "cover": {"cover"},
            "share": {"share"},
            "ats": {"ats"},
        }
        for tab, visible_set in expected_visible_panel.items():
            row = data["matrix"][tab]
            self.assertFalse(row["scoreHidden"], f"Score card must stay visible on tab={tab}")
            self.assertFalse(row["tabsHidden"], f"Tabs bar must stay visible on tab={tab}")
            self.assertEqual(row["selectedTabs"], [tab])
            self.assertEqual(row["stored"], tab)
            for panel in ("diagnose", "star", "cover", "share", "ats"):
                self.assertEqual(
                    row[f"{panel}Hidden"],
                    panel not in visible_set,
                    f"Unexpected visibility for panel={panel} on tab={tab}",
                )

        # Persistence & remount restoration
        self.assertEqual(data["storedAfterCover"], "cover")
        self.assertEqual(data["storedAfterNoPersist"], "cover")
        self.assertTrue(data["restoredCoverVisible"])

        # Un-analyzed PDF export view protection
        self.assertTrue(data["atsHiddenOnStar"])
        self.assertEqual(
            data["pdfOnlyView"],
            {
                "scoreHidden": True,
                "tabsHidden": True,
                "diagnoseHidden": True,
                "starHidden": True,
                "coverHidden": True,
                "shareHidden": True,
                "atsHidden": False,
            },
        )
        self.assertEqual(
            data["restoredStarAfterPdf"],
            {
                "scoreHidden": False,
                "tabsHidden": False,
                "starHidden": False,
                "diagnoseHidden": True,
                "atsHidden": True,
            },
        )

        # Bilingual labels & aria-label
        self.assertEqual(data["enAria"], "Analysis workspace sections")
        self.assertEqual(
            data["enLabels"],
            ["All Sections", "Diagnostics & Prep", "STAR Rewrite", "Cover Letter", "Share Card", "ATS Preview"],
        )
        self.assertEqual(data["zhAria"], "分析结果工作台分栏导航")
        self.assertEqual(
            data["zhLabels"],
            ["全部展开", "诊断与面试", "STAR 改写", "求职信", "战报分享", "ATS 预览"],
        )

        # Ctrl+Enter & Cmd+Enter shortcuts
        self.assertEqual(data["afterPlainEnter"], 0)
        self.assertEqual(data["afterResumeCtrlEnter"], 1)
        self.assertEqual(data["afterResumeCmdEnter"], 2)
        self.assertEqual(data["afterJdCtrlEnter"], 3)
        self.assertEqual(data["afterJdCmdEnter"], 4)
        self.assertEqual(data["preventedCount"], 4)

    def test_pwa_manifest_icons_sw_nojekyll_and_server_mime(self) -> None:
        def inspect_png(path: Path) -> tuple[int, int, int, tuple[int, int, int] | None]:
            raw = path.read_bytes()
            self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"), f"{path.name} missing PNG signature")
            self.assertEqual(raw[12:16], b"IHDR", f"{path.name} missing IHDR chunk")
            width, height, bit_depth, color_type = struct.unpack(">IIBB", raw[16:26])
            self.assertEqual(bit_depth, 8, f"{path.name} expected 8-bit PNG")
            corner_rgb = None
            if color_type == 2:
                idat = bytearray()
                pos = 8
                while pos + 8 <= len(raw):
                    clen, ctype = struct.unpack(">I4s", raw[pos:pos + 8])
                    cdata = raw[pos + 8:pos + 8 + clen]
                    if ctype == b"IDAT":
                        idat.extend(cdata)
                    elif ctype == b"IEND":
                        break
                    pos += 12 + clen
                decompressed = zlib.decompress(bytes(idat))
                # For pixel (0, 0) on scanline 0, left/up/up-left neighbors are 0 across all 5 PNG filters.
                corner_rgb = (decompressed[1], decompressed[2], decompressed[3])
            return width, height, color_type, corner_rgb

        expected_icons = {
            "favicon.png": (32, 32, False),
            "apple-touch-icon.png": (180, 180, True),
            "icon-192.png": (192, 192, False),
            "icon-512.png": (512, 512, False),
            "icon-maskable-512.png": (512, 512, True),
        }
        for fname, (exp_w, exp_h, require_opaque_paper) in expected_icons.items():
            icon_path = WEB_DIR / fname
            self.assertTrue(icon_path.is_file(), f"Missing PWA icon: {fname}")
            w, h, color_type, corner_rgb = inspect_png(icon_path)
            self.assertEqual((w, h), (exp_w, exp_h), f"{fname} size mismatch")
            if require_opaque_paper:
                self.assertEqual(color_type, 2, f"{fname} must be opaque RGB (color_type=2) with no alpha channel")
                self.assertEqual(corner_rgb, (250, 248, 244), f"{fname} must use opaque #FAF8F4 background")

        # .nojekyll
        nojekyll = WEB_DIR / ".nojekyll"
        self.assertTrue(nojekyll.is_file(), "Missing web/.nojekyll")

        # manifest.webmanifest
        manifest_path = WEB_DIR / "manifest.webmanifest"
        self.assertTrue(manifest_path.is_file(), "Missing web/manifest.webmanifest")
        manifest_raw = manifest_path.read_text(encoding="utf-8")
        self.assertNotIn("http://", manifest_raw.lower())
        self.assertNotIn("https://", manifest_raw.lower())
        manifest = json.loads(manifest_raw)
        self.assertEqual(manifest["start_url"], "./")
        self.assertEqual(manifest["scope"], "./")
        self.assertEqual(manifest["display"], "standalone")
        self.assertEqual(manifest["theme_color"], "#16795A")
        self.assertEqual(manifest["background_color"], "#FAF8F4")
        self.assertEqual(manifest["lang"], "zh-CN")
        icon_map = {it["src"]: it for it in manifest["icons"]}
        self.assertIn("./icon-192.png", icon_map)
        self.assertIn("./icon-512.png", icon_map)
        self.assertIn("./icon-maskable-512.png", icon_map)
        self.assertEqual(icon_map["./icon-maskable-512.png"].get("purpose"), "maskable")

        # sw.js syntax & static contracts
        sw_path = WEB_DIR / "sw.js"
        self.assertTrue(sw_path.is_file(), "Missing web/sw.js")
        sw_text = sw_path.read_text(encoding="utf-8")
        self.assertNotIn("http://", sw_text.lower())
        self.assertNotIn("https://", sw_text.lower())
        self.assertIn("./manifest.webmanifest", sw_text)
        self.assertIn("api", sw_text)
        node_bin = shutil.which("node")
        if node_bin:
            proc = subprocess.run([node_bin, "--check", str(sw_path)], capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, f"node --check web/sw.js failed:\n{proc.stderr}")

        # index.html PWA meta tags & links
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        for token in (
            "viewport-fit=cover",
            'name="theme-color" content="#16795A"',
            'name="apple-mobile-web-app-capable" content="yes"',
            'name="mobile-web-app-capable" content="yes"',
            'name="apple-mobile-web-app-title" content="OfferForge"',
            'name="apple-mobile-web-app-status-bar-style" content="default"',
            'rel="manifest" href="./manifest.webmanifest"',
            'rel="apple-touch-icon" sizes="180x180" href="./apple-touch-icon.png"',
            'rel="icon" type="image/png" sizes="32x32" href="./favicon.png"',
        ):
            self.assertIn(token, html, f"Missing PWA tag in web/index.html: {token}")

        # HTTP server GET & HEAD MIME check for .webmanifest, sw.js, and all 5 PNG icons
        srv = create_server("127.0.0.1", 0)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            def req(method: str, path: str) -> tuple[int, str, bytes]:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                try:
                    conn.request(method, path)
                    resp = conn.getresponse()
                    return resp.status, resp.getheader("Content-Type", ""), resp.read()
                finally:
                    conn.close()

            for method in ("GET", "HEAD"):
                st, ctype, body = req(method, "/manifest.webmanifest")
                self.assertEqual(st, 200, f"{method} /manifest.webmanifest status")
                self.assertTrue(
                    ctype.lower().startswith("application/manifest+json"),
                    f"Unexpected Content-Type for {method} /manifest.webmanifest: {ctype}",
                )
                if method == "GET":
                    self.assertEqual(json.loads(body.decode("utf-8"))["short_name"], "OfferForge")
                else:
                    self.assertEqual(body, b"")

                st_sw, ctype_sw, body_sw = req(method, "/sw.js")
                self.assertEqual(st_sw, 200)
                self.assertIn("javascript", ctype_sw.lower())
                if method == "HEAD":
                    self.assertEqual(body_sw, b"")

                for fname in expected_icons:
                    st_i, ctype_i, body_i = req(method, f"/{fname}")
                    self.assertEqual(st_i, 200, f"{method} /{fname} status")
                    self.assertTrue(ctype_i.lower().startswith("image/png"), f"Unexpected MIME for {fname}: {ctype_i}")
                    if method == "GET":
                        self.assertTrue(body_i.startswith(b"\x89PNG\r\n\x1a\n"))
                    else:
                        self.assertEqual(body_i, b"")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_native_save_as_picker_and_sync_fallback_contract(self) -> None:
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"

        js_probe = (
            r"""
const emit = typeof console !== "undefined" && console.log ? s => console.log(s) : s => print(s);
const store = Object.create(null);
globalThis.localStorage = {
  getItem: k => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); },
  removeItem: k => { delete store[k]; }
};
const toastEl = { textContent: "", className: "", classList: { add() {}, remove() {} } };
const anchorClicks = [];
globalThis.document = {
  documentElement: { lang: "zh-CN" },
  title: "",
  body: {
    appendChild() {},
    removeChild() {}
  },
  getElementById(id) { return id === "toast" ? toastEl : null; },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  createElement(tag) {
    if (String(tag).toLowerCase() === "a") {
      const a = { tagName: "A", href: "", download: "", click() { anchorClicks.push({ href: a.href, download: a.download }); } };
      return a;
    }
    if (String(tag).toLowerCase() === "canvas") {
      const ctx = {
        fillStyle: "", strokeStyle: "", lineWidth: 1, font: "", textAlign: "left", textBaseline: "top",
        beginPath() {}, moveTo() {}, lineTo() {}, quadraticCurveTo() {}, closePath() {},
        fill() {}, stroke() {}, fillRect() {}, fillText() {},
        measureText(s) { return { width: String(s || "").length * 8 }; }
      };
      return {
        width: 0, height: 0,
        getContext() { return ctx; },
        toBlob(cb, mime) { cb(new Blob(["PNGDATA"], { type: mime || "image/png" })); },
        toDataURL() { return "data:image/png;base64,QQ=="; }
      };
    }
    return { tagName: String(tag || "DIV").toUpperCase(), style: {}, setAttribute() {}, addEventListener() {}, appendChild() {} };
  },
  addEventListener() {}
};
globalThis.window = {
  addEventListener() {},
  localStorage: globalThis.localStorage
};
Object.defineProperty(globalThis, "navigator", { value: { language: "zh-CN" }, configurable: true, writable: true });
globalThis.Blob = class MockBlob {
  constructor(parts, opts) { this.parts = parts; this.type = (opts && opts.type) || ""; }
};
let urlSeq = 0;
globalThis.URL = {
  createObjectURL(blob) { urlSeq += 1; return "blob:mock-" + urlSeq + ":" + (blob && blob.parts ? blob.parts.join("") : ""); },
  revokeObjectURL() {}
};
globalThis.setTimeout = () => 1;
globalThis.clearTimeout = () => {};
globalThis.__OFFERFORGE_TEST__ = true;
"""
            + app_js
            + r"""
(async () => {
  const core = globalThis.__OFFERFORGE_TEST__;
  const zhKeys = Object.keys(core.I18N.zh).sort();
  const enKeys = Object.keys(core.I18N.en).sort();

  // 1. No showSaveFilePicker -> strictly synchronous fallback & synchronous onSaved
  let syncSavedCount = 0;
  core.downloadTextFile("hello-txt", "resume.txt", () => { syncSavedCount += 1; });
  core.downloadMarkdownFile("# prep", "prep.md", () => { syncSavedCount += 1; });
  core.downloadJsonFile('{"ok":true}', "backup.json", () => { syncSavedCount += 1; });
  core.downloadCsvFile("a,b\n1,2", "tracker.csv", () => { syncSavedCount += 1; });
  const shareModel = core.buildShareCardModel(
    core.analyzeOffline(core.SAMPLE_RESUME, core.SAMPLE_JD),
    null,
    { lang: "zh", jdText: core.SAMPLE_JD }
  );
  const pngSyncOk = core.exportShareCardPng(shareModel);
  const syncAnchorCount = anchorClicks.length;
  const syncDownloads = anchorClicks.map(x => x.download);

  // 2. With showSaveFilePicker resolving -> writes blob, closes writable, zero fallback anchor clicks
  const pickerCalls = [];
  const writtenChunks = [];
  let closeCalls = 0;
  globalThis.window.showSaveFilePicker = async opts => {
    pickerCalls.push(opts);
    return {
      async createWritable() {
        return {
          async write(blob) { writtenChunks.push(blob && blob.parts ? blob.parts.join("") : ""); },
          async close() { closeCalls += 1; }
        };
      }
    };
  };
  let pickerSavedCount = 0;
  const rTxt = await core.downloadTextFile("ats-content", "ats.txt", () => { pickerSavedCount += 1; });
  const rJson = await core.downloadJsonFile('{"v":1}', "of.json", () => { pickerSavedCount += 1; });
  const anchorCountAfterPickerSuccess = anchorClicks.length;

  // 3. With showSaveFilePicker throwing AbortError -> silent cancel, ZERO fallback download, NO onSaved
  globalThis.window.showSaveFilePicker = async () => {
    const err = new Error("User aborted");
    err.name = "AbortError";
    throw err;
  };
  let abortSavedCalled = false;
  const rAbort = await core.downloadTextFile("should-not-download", "abort.txt", () => { abortSavedCalled = true; });
  const anchorCountAfterAbort = anchorClicks.length;
  const toastAfterAbort = toastEl.textContent;

  // 4. With showSaveFilePicker throwing non-AbortError -> seamless fallback to anchor download + onSaved
  globalThis.window.showSaveFilePicker = async () => {
    const err = new Error("Blocked in iframe");
    err.name = "SecurityError";
    throw err;
  };
  let errFallbackSaved = false;
  const rFallback = await core.downloadCsvFile("k,v\n1,2", "fallback.csv", () => { errFallbackSaved = true; });
  const anchorCountAfterSecErr = anchorClicks.length;
  const lastFallbackDownload = anchorClicks[anchorClicks.length - 1] ? anchorClicks[anchorClicks.length - 1].download : "";

  emit(JSON.stringify({
    i18nEqual: JSON.stringify(zhKeys) === JSON.stringify(enKeys),
    hasNewI18nZh: Boolean(core.I18N.zh.btnInstallApp && core.I18N.zh.toastInstallAccepted && core.I18N.zh.toastSaveCancelled),
    hasNewI18nEn: Boolean(core.I18N.en.btnInstallApp && core.I18N.en.toastInstallAccepted && core.I18N.en.toastSaveCancelled),
    syncSavedCount,
    pngSyncOk,
    syncAnchorCount,
    syncDownloads,
    rTxt,
    rJson,
    pickerSavedCount,
    closeCalls,
    writtenChunks,
    pickerMimes: pickerCalls.map(c => Object.keys(c.types[0].accept)[0]),
    pickerNames: pickerCalls.map(c => c.suggestedName),
    anchorCountAfterPickerSuccess,
    rAbort,
    abortSavedCalled,
    anchorCountAfterAbort,
    toastAfterAbort,
    rFallback,
    errFallbackSaved,
    anchorCountAfterSecErr,
    lastFallbackDownload
  }));
})().catch(e => {
  if (typeof console !== "undefined" && console.error) console.error(e);
  if (typeof process !== "undefined") process.exit(1);
});
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"Save picker JS probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])

        self.assertTrue(data["i18nEqual"])
        self.assertTrue(data["hasNewI18nZh"])
        self.assertTrue(data["hasNewI18nEn"])
        self.assertEqual(data["syncSavedCount"], 4)
        self.assertTrue(data["pngSyncOk"])
        self.assertEqual(data["syncAnchorCount"], 5)
        self.assertEqual(data["syncDownloads"][:4], ["resume.txt", "prep.md", "backup.json", "tracker.csv"])
        self.assertTrue(data["syncDownloads"][4].endswith(".png"))

        self.assertEqual(data["rTxt"], "saved")
        self.assertEqual(data["rJson"], "saved")
        self.assertEqual(data["pickerSavedCount"], 2)
        self.assertEqual(data["closeCalls"], 2)
        self.assertEqual(data["writtenChunks"], ["ats-content", '{"v":1}'])
        # Chrome showSaveFilePicker requires bare MIME without ;charset=...
        self.assertEqual(data["pickerMimes"], ["text/plain", "application/json"])
        self.assertEqual(data["pickerNames"], ["ats.txt", "of.json"])
        self.assertEqual(data["anchorCountAfterPickerSuccess"], 5)

        self.assertEqual(data["rAbort"], "cancelled")
        self.assertFalse(data["abortSavedCalled"])
        self.assertEqual(data["anchorCountAfterAbort"], 5)
        self.assertTrue(len(data["toastAfterAbort"]) > 0)

        self.assertEqual(data["rFallback"], "fallback")
        self.assertTrue(data["errFallbackSaved"])
        self.assertEqual(data["anchorCountAfterSecErr"], 6)
        self.assertEqual(data["lastFallbackDownload"], "fallback.csv")

    def test_static_pages_offline_mode_and_hygiene(self) -> None:
        repo_root = WEB_DIR.parent

        # 1. Verify GitHub Pages workflow structure
        wf_path = repo_root / ".github" / "workflows" / "pages.yml"
        self.assertTrue(wf_path.is_file(), "Missing .github/workflows/pages.yml")
        wf_text = wf_path.read_text(encoding="utf-8")
        for token in (
            "push:",
            "main",
            "workflow_dispatch",
            "node --check web/app.js",
            "node --check web/sw.js",
            "unittest discover",
            "actions/configure-pages@v5",
            "actions/upload-pages-artifact@v3",
            "path: web",
            "actions/deploy-pages@v4",
        ):
            self.assertIn(token, wf_text, f"Missing expected token in pages.yml: {token}")

        # 2. Full repo text hygiene: strictly LF-only (no CR) and zero literal tabs
        text_exts = {".py", ".js", ".html", ".css", ".webmanifest", ".yml", ".yaml", ".md", ".txt", ".json"}
        text_names = {".gitignore", "LICENSE", ".nojekyll"}
        for p in sorted(repo_root.rglob("*")):
            if ".git" in p.parts or "__pycache__" in p.parts or not p.is_file():
                continue
            if p.suffix.lower() in text_exts or p.name in text_names:
                raw = p.read_bytes()
                rel = str(p.relative_to(repo_root))
                self.assertEqual(raw.count(b"\r"), 0, f"CR found in {rel}; must be LF-only")
                self.assertEqual(raw.count(b"\t"), 0, f"Literal Tab found in {rel}")

        # 3. Zero http(s):// in static web shell/styles/SW/manifest, zero xmlns/type=module in HTML, @media print at end
        html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
        css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
        sw_js = (WEB_DIR / "sw.js").read_text(encoding="utf-8")
        manifest_text = (WEB_DIR / "manifest.webmanifest").read_text(encoding="utf-8")
        for label, content in (
            ("web/index.html", html),
            ("web/styles.css", css),
            ("web/sw.js", sw_js),
            ("web/manifest.webmanifest", manifest_text),
        ):
            self.assertNotIn("http://", content.lower(), f"Found http:// in {label}")
            self.assertNotIn("https://", content.lower(), f"Found https:// in {label}")
        self.assertNotIn("xmlns=", html.lower(), "Inline SVG in web/index.html must not contain xmlns=")
        self.assertNotIn('type="module"', html.lower(), "web/index.html must not use type=\"module\"")
        self.assertIsNotNone(
            re.search(r"@media\s+print\s*\{[\s\S]*\}\s*$", css),
            "@media print must remain the final block in web/styles.css",
        )

        # 4. Behavioral probe: .github.io and file: skip /api/analyze; 405 latches staticApiUnavailable
        app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
        node_bin = shutil.which("node")
        jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
        js_probe = (
            r"""
const emit = typeof console !== "undefined" && console.log ? s => console.log(s) : s => print(s);
const store = Object.create(null);
globalThis.localStorage = {
  getItem: k => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); },
  removeItem: k => { delete store[k]; }
};
function makeEl() {
  const el = {
    value: "", textContent: "", innerHTML: "", className: "", hidden: false, style: {}, children: [],
    classList: { add() {}, remove() {}, contains() { return false; }, toggle() {} },
    setAttribute() {}, getAttribute() { return ""; },
    appendChild(c) { el.children.push(c); return c; },
    insertBefore(c) { el.children.unshift(c); return c; },
    querySelector() { return null; }, querySelectorAll() { return []; },
    addEventListener() {}, closest() { return null; }
  };
  el.parentNode = { insertBefore() {}, removeChild() {} };
  return el;
}
const els = Object.create(null);
globalThis.document = {
  documentElement: { lang: "zh-CN" },
  title: "",
  getElementById(id) { if (!els[id]) els[id] = makeEl(); return els[id]; },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  createElement() { return makeEl(); },
  addEventListener() {}
};
globalThis.window = { addEventListener() {}, localStorage: globalThis.localStorage };
Object.defineProperty(globalThis, "navigator", { value: { language: "zh-CN" }, configurable: true, writable: true });
globalThis.location = { protocol: "https:", hostname: "offerforge.github.io" };
let fetchCount = 0;
globalThis.fetch = async () => {
  fetchCount += 1;
  return { ok: false, status: 405, async json() { return {}; } };
};
globalThis.setTimeout = () => 1;
globalThis.clearTimeout = () => {};
globalThis.__OFFERFORGE_TEST__ = true;
"""
            + app_js
            + r"""
(async () => {
  const core = globalThis.__OFFERFORGE_TEST__;

  // Case A: *.github.io -> zero fetch calls
  core.resetStaticApiUnavailable();
  globalThis.location = { protocol: "https:", hostname: "demo-user.github.io" };
  const ghStatic = core.isStaticHostingMode();
  const resGh = await core.runAnalyzeAndRender(core.SAMPLE_RESUME, core.SAMPLE_JD, true);
  const fetchAfterGh = fetchCount;

  // Case B: file: -> zero fetch calls
  core.resetStaticApiUnavailable();
  globalThis.location = { protocol: "file:", hostname: "" };
  const fileStatic = core.isStaticHostingMode();
  const resFile = await core.runAnalyzeAndRender(core.SAMPLE_RESUME, core.SAMPLE_JD, true);
  const fetchAfterFile = fetchCount;

  // Case C: localhost static host returning 405 -> fetches once, latches staticApiUnavailable, 2nd call skips fetch
  core.resetStaticApiUnavailable();
  globalThis.location = { protocol: "http:", hostname: "127.0.0.1" };
  const localBefore = core.isStaticHostingMode();
  const resLocal1 = await core.runAnalyzeAndRender(core.SAMPLE_RESUME, core.SAMPLE_JD, true);
  const fetchAfterLocal1 = fetchCount;
  const localAfter405 = core.isStaticHostingMode();
  const resLocal2 = await core.runAnalyzeAndRender(core.SAMPLE_RESUME, core.SAMPLE_JD, true);
  const fetchAfterLocal2 = fetchCount;

  emit(JSON.stringify({
    ghStatic,
    ghScore: resGh && resGh.fit_score,
    fetchAfterGh,
    fileStatic,
    fileScore: resFile && resFile.fit_score,
    fetchAfterFile,
    localBefore,
    localScore1: resLocal1 && resLocal1.fit_score,
    fetchAfterLocal1,
    localAfter405,
    localScore2: resLocal2 && resLocal2.fit_score,
    fetchAfterLocal2
  }));
})().catch(e => {
  if (typeof console !== "undefined" && console.error) console.error(e);
  if (typeof process !== "undefined") process.exit(1);
});
"""
        )

        proc = None
        if node_bin:
            proc = _run_node_script(node_bin, js_probe, check=False)
        elif Path(jsc_bin).exists():
            proc = subprocess.run([jsc_bin, "-e", js_probe], capture_output=True, text=True, check=False)
        else:
            self.skipTest("Neither node nor jsc available")

        self.assertEqual(proc.returncode, 0, f"Static pages offline probe failed:\n{proc.stderr}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(data["ghStatic"])
        self.assertGreater(data["ghScore"], 0)
        self.assertEqual(data["fetchAfterGh"], 0)
        self.assertTrue(data["fileStatic"])
        self.assertGreater(data["fileScore"], 0)
        self.assertEqual(data["fetchAfterFile"], 0)
        self.assertFalse(data["localBefore"])
        self.assertGreater(data["localScore1"], 0)
        self.assertEqual(data["fetchAfterLocal1"], 1)
        self.assertTrue(data["localAfter405"])
        self.assertGreater(data["localScore2"], 0)
        self.assertEqual(data["fetchAfterLocal2"], 1)


if __name__ == "__main__":
    unittest.main()

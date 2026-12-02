/* OfferForge Pure Client-Side Core — Works 100% Static (Cloudflare Pages / Vercel) OR Local Python Server */
(function () {
  "use strict";

  const SALT = "OFFERFORGE-2026-V1";
  const FREE_EXPORT_LIMIT = 2;
  const MAX_IMPORT_FILE_BYTES = 200 * 1024;
  const LOCAL_BACKUP_SCHEMA_VERSION = 1;
  const MAX_BACKUP_FILE_BYTES = 2 * 1024 * 1024;
  const LANG_STORAGE_KEY = "offerforge_lang";
  const ATS_PRESET_STORAGE_KEY = "offerforge_ats_preset";
  const ATS_PRESETS = ["classic", "modern", "compact"];
  const RESULT_TABS = ["all", "diagnose", "star", "cover", "share", "ats"];
  const RESULT_TAB_STORAGE_KEY = "offerforge_result_tab";
  const TRACKER_STORAGE_KEY = "offerforge_tracker_items";
  const TRACKER_STATUSES = ["saved", "applied", "interview", "offer", "skipped"];
  const RESUME_VERSIONS_STORAGE_KEY = "offerforge_resume_versions";
  const MAX_RESUME_VERSIONS = 10;
  const COVER_LETTER_TONES = ["professional", "concise", "cold_email"];
  const KNOWN_SKILLS = [
    "python", "java", "typescript", "javascript", "go", "rust", "c++", "c#", ".net", "sql",
    "react", "vue", "next.js", "node.js", "flutter", "swift", "kotlin", "docker", "kubernetes",
    "aws", "gcp", "azure", "linux", "git", "ci/cd", "graphql", "rest api", "microservices",
    "redis", "postgresql", "mysql", "mongodb", "llm", "rag", "agent", "prompt engineering",
    "pytorch", "tensorflow", "machine learning", "nlp", "data pipeline", "spark", "airflow",
    "tableau", "power bi", "frontend", "backend", "fullstack", "cloud native", "automation",
    "product management", "roadmap", "prd", "a/b testing", "funnel", "retention", "growth",
    "seo", "sem", "crm", "saas", "b2b", "b2c", "figma", "design system", "ux research",
    "prototyping", "agile", "scrum", "jira", "kpi", "okr", "sql analytics", "data analysis",
    "stakeholder", "go-to-market", "gtm", "pricing", "monetization", "financial modeling",
    "excel", "valuation", "supply chain", "risk control", "performance optimization",
    "project management",
    "产品经理", "需求分析", "数据分析", "用户增长", "商业化", "留存", "转化率", "跨部门协作",
    "项目管理", "人工智能", "大模型", "提示词", "自动化", "前端", "后端", "全栈", "架构设计",
    "性能优化", "高并发", "微服务", "云原生", "测试", "跨境电商", "海外运营", "社媒增长",
    "内容营销", "小红书", "短视频", "财务分析", "风险控制", "供应链", "英语流利", "双语",
    "机器学习", "AB测试"
  ];

  const BILINGUAL_ALIASES = {
    "go": ["golang"],
    "golang": ["go"],
    "kubernetes": ["k8s"],
    "k8s": ["kubernetes"],
    "postgresql": ["postgres"],
    "postgres": ["postgresql"],
    "react": ["react.js", "reactjs"],
    "react.js": ["react", "reactjs"],
    "reactjs": ["react", "react.js"],
    "vue": ["vue.js", "vuejs"],
    "vue.js": ["vue", "vuejs"],
    "vuejs": ["vue", "vue.js"],
    "next.js": ["nextjs"],
    "nextjs": ["next.js"],
    "node.js": ["nodejs"],
    "nodejs": ["node.js"],
    "ci/cd": ["cicd"],
    "cicd": ["ci/cd"],
    "rest api": ["restful", "restful api"],
    "restful": ["rest api", "restful api"],
    "restful api": ["rest api", "restful"],
    "a/b testing": ["ab testing", "a/b test", "ab测试", "a/b测试"],
    "ab testing": ["a/b testing", "a/b test", "ab测试", "a/b测试"],
    "a/b test": ["a/b testing", "ab testing", "ab测试", "a/b测试"],
    "ab测试": ["a/b testing", "ab testing", "a/b test", "a/b测试"],
    "a/b测试": ["a/b testing", "ab testing", "a/b test", "ab测试"],
    "machine learning": ["机器学习", "ml"],
    "机器学习": ["machine learning", "ml"],
    "ml": ["machine learning", "机器学习"],
    "supply chain": ["供应链"],
    "供应链": ["supply chain"],
    "frontend": ["前端"],
    "前端": ["frontend"],
    "backend": ["后端"],
    "后端": ["backend"],
    "fullstack": ["full-stack", "全栈"],
    "full-stack": ["fullstack", "全栈"],
    "全栈": ["fullstack", "full-stack"],
    "cloud native": ["云原生"],
    "云原生": ["cloud native"],
    "automation": ["自动化"],
    "自动化": ["automation"],
    "financial modeling": ["财务分析"],
    "财务分析": ["financial modeling"],
    "risk control": ["风险控制"],
    "风险控制": ["risk control"],
    "retention": ["留存"],
    "留存": ["retention"],
    "growth": ["增长", "用户增长"],
    "增长": ["growth", "用户增长"],
    "用户增长": ["growth", "增长"],
    "funnel": ["漏斗", "转化率"],
    "漏斗": ["funnel", "转化率"],
    "转化率": ["funnel", "漏斗"],
    "product management": ["产品经理", "产品管理"],
    "产品经理": ["product management", "product manager"],
    "sql analytics": ["数据分析", "data analysis", "data analytics"],
    "data analysis": ["数据分析", "sql analytics", "data analytics"],
    "数据分析": ["sql analytics", "data analysis", "data analytics"],
    "stakeholder": ["stakeholders", "跨部门协作", "跨部门沟通", "跨团队协作"],
    "stakeholders": ["stakeholder", "跨部门协作", "跨部门沟通", "跨团队协作"],
    "跨部门协作": ["stakeholder", "stakeholders", "cross-functional"],
    "llm": ["大模型", "大语言模型"],
    "大模型": ["llm", "large language model"],
    "prompt engineering": ["提示词", "提示词工程"],
    "提示词": ["prompt engineering"],
    "pricing": ["商业化", "定价", "monetization"],
    "monetization": ["商业化", "pricing"],
    "商业化": ["pricing", "monetization"],
    "microservices": ["微服务", "microservice"],
    "微服务": ["microservices", "microservice"],
    "performance optimization": ["性能优化"],
    "性能优化": ["performance optimization"],
    "project management": ["项目管理"],
    "项目管理": ["project management"]
  };

  const EN_STOPWORDS = new Set([
    "the", "and", "for", "with", "that", "this", "from", "your", "will", "have", "are", "you",
    "our", "work", "team", "role", "experience", "years", "strong", "ability", "skills", "using",
    "including", "across", "within", "about", "into", "more", "must", "preferred", "required",
    "looking", "join", "help", "build", "make", "best", "high", "good", "well", "such", "other",
    "responsibilities", "responsibility", "requirements", "requirement", "qualifications",
    "qualification", "overview", "benefits", "description", "location", "company", "summary",
    "position", "salary", "compensation", "culture", "mission", "education", "background",
    "hiring", "seeking", "apply", "what", "who", "why", "how", "where", "when",
    "drive", "own", "partner", "lead", "manage", "collaborate", "deliver", "design", "develop",
    "create", "define", "execute", "improve", "optimize", "support", "maintain", "ensure",
    "provide", "analyze", "identify", "implement", "launch", "scale", "grow", "ship", "write",
    "review", "mentor", "guide", "coordinate", "communicate", "present", "report", "track",
    "measure", "understand", "demonstrate", "proven", "excellent", "passion", "passionate",
    "familiar", "proficient", "knowledge", "working", "hands-on", "cross-functional",
    "senior", "junior", "bilingual", "manager", "engineer", "staff", "principal", "director",
    "head", "intern", "associate", "specialist", "analyst", "developer", "designer", "architect",
    "consultant", "coordinator", "full-time", "part-time", "remote", "hybrid", "onsite",
    "global", "international", "english", "chinese", "mandarin", "fluent", "native",
    "bachelor", "master", "pto", "product", "systems", "computer", "science", "core", "web", "qps"
  ]);

  const METRIC_RE = /(\d+(?:\.\d+)?\s*(?:%|(?:ms|qps|tps|min|hrs|hours|gb|tb|x|k|m)(?![a-zA-Z])|倍|万|亿|\+|小时|分钟|天|个月)|[$¥￥€£]\s*\d+)/i;
  const URL_RE = /(?:https?:\/\/|www\.)[a-zA-Z0-9._~:/?#[\]@!$&'*+,;=%-]+/gi;
  const EMAIL_RE = /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g;
  const DOMAIN_NOISE_RE = /\.(?:com|org|net|io|cn|co|edu|gov)(?:\.[a-z]{2})?$/i;
  const ABBREV_NOISE = new Set(["e.g", "i.e", "etc", "n/a", "w/o", "vs", "inc", "llc", "ltd"]);
  const SHORT_SLASH_PAIRS = new Set(["ui/ux", "ux/ui", "ai/ml", "ml/ai", "tcp/ip", "ci/cd", "i/o", "r/w"]);
  const WEAK_VERBS_ZH = ["负责", "参与", "协助", "帮忙", "配合"];
  const WEAK_VERBS_EN_RE = /\b(responsible\s+for|helped\s+with|worked\s+on|assisted\s+in|participated\s+in)\b/i;

  const BYOK_STORAGE_KEYS = {
    provider: "offerforge_byok_provider",
    baseUrl: "offerforge_byok_base_url",
    model: "offerforge_byok_model",
    apiKey: "offerforge_byok_api_key"
  };

  const BYOK_PROVIDERS = {
    deepseek: {
      label: "DeepSeek",
      baseUrl: "https://api.deepseek.com/v1",
      model: "deepseek-chat",
      requiresKey: true
    },
    openai: {
      label: "OpenAI",
      baseUrl: "https://api.openai.com/v1",
      model: "gpt-4o-mini",
      requiresKey: true
    },
    gemini: {
      label: "Gemini",
      baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai",
      model: "gemini-2.0-flash",
      requiresKey: true
    },
    ollama: {
      label: "Ollama",
      baseUrl: "http://localhost:11434/v1",
      model: "qwen2.5:7b",
      requiresKey: false
    }
  };

  const WEAK_VERB_MAP_ZH = [
    ["负责", "主导"],
    ["参与", "深度推动"],
    ["协助", "联合推进"],
    ["帮忙", "推动落地"],
    ["配合", "协同交付"]
  ];

  const WEAK_VERB_MAP_EN = [
    [/\bresponsible\s+for\b/i, "Owned"],
    [/\bhelped\s+with\b/i, "Drove"],
    [/\bworked\s+on\b/i, "Architected"],
    [/\bassisted\s+in\b/i, "Delivered"],
    [/\bparticipated\s+in\b/i, "Spearheaded"]
  ];

  const I18N = {
    zh: {
      pageTitle: "OfferForge ⚡ — 双语本地 AI 求职止损评分与 ATS 简历工坊",
      langToggleLabel: "EN",
      langToggleAria: "Switch to English",
      brandSub: "纯本地双语求职匹配评分 · ATS 单栏简历工坊",
      btnSample: "载入实测范例",
      btnOpenLicense: "输入 Pro 激活码",
      heroTitle: "投简历前先测 10 秒：避开必挂岗位，精准补齐 ATS 关键词",
      heroDesc: "100% 本地运行、简历绝不上传第三方服务器。粘贴你的简历与目标岗位 JD，立刻输出 1–5 分止损评分、关键词缺口热力图、ATS 单栏可机筛 PDF 预览与高频面试押题。",
      badgeBilingual: "中英双语 ATS 引擎",
      badgePrivacy: "零服务器隐私安全",
      badgeOfflinePro: "支持离线 Pro 买断激活",
      resumeHeading: "1. 粘贴你的当前简历（中/英文皆可）",
      resumePlaceholder: "粘贴你的简历文本（建议包含项目经历与量化数字，系统仅保存在本地浏览器）...",
      jdHeading: "2. 粘贴目标岗位 JD（职位描述）",
      jdPlaceholder: "粘贴招聘启事的岗位职责与任职要求（支持 BOSS直聘 / LinkedIn / Indeed 复制粘贴）...",
      btnAnalyze: "⚡ 10 秒测匹配度与 ATS 缺口",
      btnPrintPdf: "导出 ATS 单栏 PDF",
      runTip: "提示：点击「载入实测范例」可 1 秒体验真实打分效果",
      matchedHeading: "已命中核心词（Matched）",
      missingHeading: "缺失高优词（建议融入简历）",
      suggestionsHeading: "针对性改写与止损建议",
      interviewHeading: "基于本 JD 生成的高频面试押题",
      atsPreviewHeading: "ATS 单栏可检索文本预览（打印/另存 PDF 零乱码）",
      atsSafeBadge: "ATS-Safe Single Column",
      atsPresetLabel: "排版预设：",
      atsPresetGroupAria: "ATS 简历排版预设",
      atsPresetClassic: "经典衬线",
      atsPresetModern: "现代无衬线",
      atsPresetCompact: "紧凑单页",
      licenseModalTitle: "激活 OfferForge Pro（一次买断 · 永久本地生效）",
      licenseModalDesc: "输入离线激活码解锁无限次 ATS PDF 导出与全套面试押题。",
      btnCloseLicense: "取消",
      btnVerifyLicense: "立即验证激活",
      atsPctPrefix: "ATS 过关率预估：",
      matchedEmpty: "暂无明显命中",
      missingEmpty: "核心词已全部覆盖！",
      planPro: "已激活 OfferForge {tier} · 无限导出",
      planFree: "免费试用：剩余 {left} 次 PDF 导出",
      countUnit: "{n} 字",
      toastSampleLoaded: "已载入实测范例并完成 10 秒分析！",
      toastNeedBoth: "请先填入简历与目标岗位 JD",
      toastAnalyzeDone: "分析完成！",
      toastOfflineDone: "离线分析完成！",
      toastNeedResume: "请先填入简历内容",
      toastFreeLimit: "免费导出次数已用完，输入 Pro 激活码解锁无限导出",
      toastLicenseActivated: "激活成功！OfferForge {tier} 已永久解锁",
      errLicenseFormat: "激活码格式应为 OFFER-PRO-XXXX-XXXX-CCCC",
      errLicenseChecksum: "激活码校验未通过，请核对字符",
      verdictStrong: "强推冲刺",
      verdictModerate: "补齐缺口再投",
      verdictSkip: "建议止损跳过",
      suggestMissing: "优先在经历要点中自然融入缺失核心词：{terms}。",
      suggestMetrics: "量化成果偏少：建议至少 3 条经历补充真实数字（如转化 +25%、提效 3x）。",
      suggestWeakVerbs: "检测到 {count} 条经历要点存在弱动词（如负责/参与/responsible for），建议替换为强动作词（主导/重构/Led/Drove）并补充量化结果。",
      suggestShortResume: "简历内容偏短，建议按「场景 + 动作 + 量化结果（STAR）」展开最近 2 段核心经历。",
      suggestAllGood: "核心关键词与量化密度均已达标！可直接导出 ATS 单栏 PDF 投递。",
      weakBulletsHeading: "弱动词与缺量化诊断（建议改写）",
      issueWeakVerb: "弱动词",
      issueMissingMetric: "缺量化",
      interviewQ1: "请结合过往项目，讲一次你运用「{term}」拿到高价值结果的 STAR 案例。",
      interviewQ2: "本岗位强调「{term}」，你有哪些可迁移经验？",
      interviewQ3: "你简历中最骄傲的量化指标是哪一条？如果重做一次会怎么优化？",
      interviewQ4: "在资源与排期受限的真实场景下，围绕「{term}」做方案选型时，你会如何权衡短期交付与长期扩展性？",
      interviewQ5: "当「{term}」相关项目出现跨部门目标冲突或延期风险时，你如何对齐预期并推动风险止损？",
      interviewFallbackCore: "核心专业能力",
      interviewFallbackExec: "业务落地",
      interviewFallbackTradeoff: "核心业务架构",
      interviewFallbackCollab: "跨团队重点项目",
      interviewFallbackMetric: "核心业务指标",
      interviewProgressInit: "已练 0 / 5",
      interviewProgressBadge: "已练 {done} / {total}",
      btnExpandAllFlashcards: "展开全部框架",
      btnCollapseAllFlashcards: "收起全部框架",
      btnCopyAllFlashcards: "复制全部备忘",
      btnExportInterviewPrep: "导出备忘 .md",
      btnShowStarScaffold: "展开 STAR 答题框架",
      btnHideStarScaffold: "收起框架",
      btnFlashcardMarkPracticed: "标记已练",
      btnFlashcardPracticed: "✓ 已练",
      btnCopyFlashcardOutline: "复制题纲",
      badgeFlashcardHasNotes: "已写笔记",
      fcNotesHeading: "我的答题笔记",
      fcNotesPlaceholder: "写下你的 STAR 答题要点、关键数字或追问预案（自动按当前 JD 保存到本地，上限 1200 字）...",
      fcNotesAria: "第 {num} 题个人答题笔记",
      interviewPrepFallbackRole: "目标岗位",
      interviewPrepMdTitle: "面试备忘 · {role}",
      toastFlashcardCopied: "已复制面试题纲与 STAR 框架到剪贴板！",
      toastAllFlashcardsCopied: "已复制全部 5 道面试题与笔记备忘到剪贴板！",
      toastInterviewPrepExported: "已导出面试备忘 Markdown 文件！",
      toastFlashcardCopyFail: "复制失败，请手动选中题纲复制",
      fcCatBehavioral: "行为案例 · 核心命中",
      fcCatGapBridge: "缺口迁移 · 破局策略",
      fcCatMetrics: "量化深挖 · 复盘优化",
      fcCatTradeoff: "场景权衡 · 方案取舍",
      fcCatCollab: "跨部门协作 · 风险止损",
      starLabelS: "S · 情境",
      starLabelT: "T · 任务",
      starLabelA: "A · 行动",
      starLabelR: "R · 结果",
      fcCoreS: "交代当时业务背景、痛点指标与「{term}」所处的真实约束（团队规模/周期/基线）。",
      fcCoreT: "明确你个人承担的核心目标与成功标准，区分团队职责与你的直接 ownership。",
      fcCoreA: "拆解你运用「{term}」落地的 2–3 个关键动作，讲清方案设计依据与推进难点。",
      fcCoreR: "给出可验证的前后量化对比（如转化/效率/营收变化）以及沉淀出的可复用资产。",
      fcGapS: "坦诚说明目前在「{term}」上的直接经历边界，同时锚定你最相近的相似业务场景。",
      fcGapT: "说明该岗位对「{term}」的核心诉求本质，以及你在类似场景中攻克陌生领域的目标。",
      fcGapA: "展示可迁移方法论 + 针对「{term}」的 30 天快速上手计划（学习路径/原型验证/标杆对标）。",
      fcGapR: "用过往快速跨领域上手并交付结果的案例背书，证明你的低迁移成本与执行确定性。",
      fcMetricS: "选定简历中含金量最高的量化成果（关联「{term}」），说明优化前的低基线与业务瓶颈。",
      fcMetricT: "讲清当时设定的阶段性 KPI、北极星指标以及必须守住的护栏指标（防刷数/防负向影响）。",
      fcMetricA: "复盘指标拆解公式、实验/归因方式（如对照组/漏斗归因）与推动指标跃升的核心杠杆。",
      fcMetricR: "说明最终净增量与长期留存效果，并主动给出「重做一次」在效率或上限上的 1–2 点迭代思路。",
      fcTradeoffS: "描述围绕「{term}」面临资源、排期或技术债约束的具体决策节点与两个备选方案。",
      fcTradeoffT: "明确本次选型必须优先满足的业务目标（如按期上线、稳定性底线或 ROI 阈值）。",
      fcTradeoffA: "列出对比维度（开发成本、风险面、演进弹性），说明为何先落 MVP 并为二期留好解耦接口。",
      fcTradeoffR: "说明上线后的实际表现与后续演进路径，体现你的商业敏感度与架构/产品前瞻性。",
      fcCollabS: "还原「{term}」项目中跨部门（研发/产品/设计/运营等）出现目标分歧或延期预警的现场。",
      fcCollabT: "明确你在冲突中的角色：拉齐共同北极星目标、守住核心里程碑并控制风险外溢。",
      fcCollabA: "说明你如何用数据/影响面分级沟通、拆解最小交付范围（Scope Cut）并建立同步止损机制。",
      fcCollabR: "交代最终交付结果、风险化解效果及事后沉淀的协作机制，避免同类问题复发。",
      termSep: "、",
      starHeading: "STAR 经历要点一键改写",
      starBadgeOffline: "免 Key 离线可用 · 支持 BYOK AI",
      starBadgeByok: "BYOK AI 深度改写结果",
      btnStarOffline: "一键离线 STAR 改写",
      btnStarByok: "BYOK AI 深度改写",
      btnStarByokLoading: "BYOK AI 生成中...",
      btnByokConfig: "配置 BYOK 接口",
      btnByokConfigClose: "收起 BYOK 配置",
      byokPrivacyNote: "API Key 仅存于当前浏览器 localStorage，直连你填写的 OpenAI 兼容接口，绝不经过第三方服务器。",
      byokProviderLabel: "模型厂商预设",
      byokBaseUrlLabel: "Base URL（OpenAI 兼容）",
      byokBaseUrlPlaceholder: "接口地址，如 api.deepseek.com/v1",
      byokModelLabel: "模型名称（Model）",
      byokModelPlaceholder: "例如 deepseek-chat / gpt-4o-mini",
      byokApiKeyLabel: "API Key（仅本地保存）",
      byokApiKeyPlaceholder: "输入你的 API Key（Ollama 本地模型可留空）",
      starEmptyHint: "点击「一键离线 STAR 改写」即可免 Key 生成最多 3 条原句对照改写建议，支持一键回填简历并重测 ATS 分数。",
      starOriginalLabel: "原句",
      starRewrittenLabel: "STAR 改写建议",
      starAddedKwPrefix: "融入缺失词：",
      btnStarCopy: "复制",
      btnStarApply: "应用到简历并重测",
      btnStarApplied: "已应用",
      btnStarUndo: "撤销",
      starPlaceholderWarn: "待填真实数字：{placeholders}",
      toastStarReverted: "已撤销该条 STAR 改写并重新计算匹配分",
      starScoreDeltaRevertText: "已撤销改写并重测：匹配分 {beforeScore} → {afterScore}（{scoreDiff}） · ATS 过关率 {beforeAts}% → {afterAts}%（{atsDiff}%）",
      toastStarNeedResume: "请先粘贴简历内容后再生成 STAR 改写",
      toastStarOfflineDone: "已生成 {count} 条免 Key 离线 STAR 改写建议！",
      toastStarByokDone: "BYOK AI 已生成 {count} 条深度 STAR 改写建议！",
      toastStarEmpty: "未检测到可改写的经历行，请补充项目经历后再试",
      toastStarCopied: "已复制 STAR 改写建议到剪贴板！",
      toastStarCopyFail: "复制失败，请手动选中文本复制",
      toastByokFallbackNoKey: "未配置 BYOK API Key，已自动降级为免 Key 离线 STAR 改写",
      toastByokFallbackError: "BYOK 接口调用异常或返回格式无效，已自动降级为离线 STAR 改写",
      starScoreDeltaText: "已应用到简历并重测：匹配分 {beforeScore} → {afterScore}（{scoreDiff}） · ATS 过关率 {beforeAts}% → {afterAts}%（{atsDiff}%）",
      btnSaveToTracker: "收藏到投递看板",
      trackerHeading: "本地求职投递追踪看板",
      trackerCountBadge: "{n} 条记录",
      btnExportLocalBackup: "导出备份 .json",
      btnImportLocalBackup: "导入恢复备份",
      toastLocalBackupExported: "已导出本地备份（含 {versions} 份简历版本、{tracker} 条投递记录，不含 API 密钥）",
      toastLocalBackupTooLarge: "备份文件超过 2MB 上限，无法导入",
      toastLocalBackupInvalid: "备份文件格式无效，请选择 OfferForge 导出的 .json 文件",
      toastLocalBackupImported: "备份合并恢复完成：新增 {versions} 份简历版本、{tracker} 条投递记录、回填 {drafts} 项空草稿",
      btnExportTrackerCsv: "一键导出 CSV",
      trackerFilterAll: "全部",
      trackerStatusSaved: "待投递",
      trackerStatusApplied: "已投递",
      trackerStatusInterview: "面试中",
      trackerStatusOffer: "已拿 Offer",
      trackerStatusSkipped: "已止损",
      trackerUntitledRole: "未命名岗位",
      trackerEmptyAll: "暂无收藏岗位。完成匹配分析后点击「收藏到投递看板」，即可在本地追踪投递进度并导出 CSV。",
      trackerEmptyFilter: "当前状态下暂无投递记录。",
      trackerMissingBadge: "缺失 {n} 词",
      trackerStatusLabel: "投递状态",
      trackerNotePlaceholder: "添加简短备注（如内推人、薪资区间、面试进度）...",
      btnTrackerReload: "载入重测",
      btnTrackerDelete: "删除",
      toastTrackerNeedAnalysis: "请先完成一次匹配分析后再收藏到投递看板",
      toastTrackerSaved: "已收藏「{role}」到投递看板！",
      toastTrackerReloaded: "已载入「{role}」JD 并完成重测！",
      toastTrackerReloadNeedResume: "已回填「{role}」JD，请先粘贴简历后再点击分析",
      toastTrackerStatusUpdated: "已更新投递状态为「{status}」",
      toastTrackerDeleted: "已从投递看板删除该记录",
      toastTrackerExportEmpty: "当前暂无可导出的投递记录",
      toastTrackerExported: "已导出 {n} 条投递记录为 CSV！",
      csvColRole: "职位名称",
      csvColStatus: "投递状态",
      csvColFitScore: "匹配分",
      csvColAtsPct: "ATS过关率(%)",
      csvColVerdict: "止损结论",
      csvColMissingCount: "缺失词数",
      csvColNote: "备注",
      csvColCreatedAt: "收藏时间",
      btnImportFile: "导入 .txt/.md",
      btnClearDraft: "清空",
      toastImportUnsupported: "仅支持导入 .txt 或 .md 纯文本文件",
      toastImportTooLarge: "文件超过 200KB 上限，请精简后再导入",
      toastImportEmpty: "文件内容为空，未导入",
      toastImportReadError: "本地读取文件失败，请重试",
      toastImportSuccess: "已本地导入「{name}」",
      toastClearedResume: "已清空简历草稿",
      toastClearedJd: "已清空 JD 草稿",
      coverLetterHeading: "JD 靶向求职信一键生成工坊",
      coverLetterBadgeOffline: "免 Key 离线可用 · 支持 BYOK AI",
      coverLetterBadgeByok: "BYOK AI 润色结果",
      coverLetterToneGroupAria: "求职信语气风格",
      coverLetterToneLabel: "语气风格：",
      coverLetterToneProfessional: "专业正式",
      coverLetterToneConcise: "精炼直达",
      coverLetterToneColdEmail: "直邮自荐",
      btnCoverLetterOffline: "一键离线生成",
      btnCoverLetterByok: "BYOK AI 润色",
      btnCoverLetterByokLoading: "BYOK AI 润色中...",
      btnCopyCoverLetter: "复制求职信",
      btnDownloadCoverLetter: "下载 .txt",
      coverLetterPlaceholder: "点击「一键离线生成」或「BYOK AI 润色」生成针对本 JD 的中英双语求职信，支持在此直接微调后复制或下载 .txt...",
      coverLetterFallbackRole: "贵司目标岗位",
      coverLetterFallbackSender: "应聘者",
      coverLetterFallbackSkills: "核心业务与专业交付能力",
      toastCoverLetterNeedBoth: "请先填入简历与目标岗位 JD 后再生成求职信",
      toastCoverLetterOfflineDone: "已生成免 Key 离线靶向求职信！",
      toastCoverLetterByokDone: "BYOK AI 已完成靶向求职信润色！",
      toastCoverLetterByokFallbackNoKey: "未配置 BYOK API Key，已自动降级为免 Key 离线求职信",
      toastCoverLetterByokFallbackError: "BYOK 接口调用异常或返回为空，已自动降级为离线求职信",
      toastCoverLetterEmpty: "求职信内容为空，请先点击生成",
      toastCoverLetterCopied: "已复制求职信到剪贴板！",
      toastCoverLetterCopyFail: "复制失败，请手动选中求职信文本复制",
      toastCoverLetterDownloaded: "已下载求职信：{name}",
      shareCardHeading: "改前改后对比战报与分享图",
      shareCardModeSingle: "单次体检战报",
      shareCardModeCompare: "改前→改后对比战报",
      btnDownloadShareCard: "一键导出 PNG 战报图",
      btnCopyShareSummary: "复制战报摘要",
      btnResetShareBaseline: "设为改前基准",
      shareCardBeforeLabel: "改前基准",
      shareCardAfterLabel: "改后当前",
      shareCardFitLabel: "匹配分",
      shareCardAtsLabel: "ATS 过关率",
      shareCardAddedKwLabel: "新增命中关键词",
      shareCardMatchedKwLabel: "已命中核心词",
      shareCardCompareHint: "提示：应用 STAR 改写或修改简历后针对同一 JD 重测，即可自动解锁改前→改后对比战报。",
      shareCardUntitledRole: "目标岗位",
      shareCardFooterTag: "100% 本地运行 · 简历零上传评估 · OfferForge",
      shareCardSummaryTitleSingle: "⚡ OfferForge 岗位匹配体检战报｜{role}",
      shareCardSummaryTitleCompare: "⚡ OfferForge 简历优化对比战报｜{role}",
      shareCardSummaryVerdictLabel: "结论",
      toastShareNeedAnalysis: "请先完成一次匹配分析后再生成战报",
      toastShareBaselineReset: "已将当前分析结果设为本 JD 的改前基准",
      toastShareSummaryCopied: "已复制战报摘要到剪贴板！",
      toastShareSummaryCopyFail: "复制失败，请手动选中摘要复制",
      toastSharePngDone: "已导出 PNG 战报图：{name}",
      toastSharePngFail: "当前浏览器环境不支持本地导出 PNG，可先复制战报摘要",
      pricingFaqHeading: "免费版 vs Pro 一次买断 · 常见问题",
      pricingFaqSub: "核心匹配评分与本地工具永久免费；Pro 一次买断解锁无限次 ATS 三套排版 PDF 导出。",
      pricingNoSubBadge: "零订阅 · 离线买断",
      pricingFreeTitle: "免费版（Free）",
      pricingFreeBadge: "永久免费",
      pricingFreeDesc: "开箱即用的纯本地求职止损与 ATS 体检套件。",
      pricingFreeFeat1: "无限次 1–5 分岗位止损评分与匹配诊断",
      pricingFreeFeat2: "中英双语 ATS 关键词缺口热力图",
      pricingFreeFeat3: "基于 JD 生成的 5 题高频面试闪卡与 STAR 框架",
      pricingFreeFeat4: "免 Key 离线 / BYOK AI STAR 改写与靶向求职信",
      pricingFreeFeat5: "改前改后对比战报图（PNG 导出与摘要复制）",
      pricingFreeFeat6: "本地求职投递追踪看板与 CSV 一键导出",
      pricingFreeFeat7: "含 2 次 ATS 单栏 PDF 导出完整体验",
      pricingProTitle: "Pro 一次买断版",
      pricingProStatusFree: "一次买断 · 永久生效",
      pricingProStatusActive: "✓ 已激活 {tier} · 永久生效",
      pricingProDesc: "面向高频投递与海投冲刺期，一次激活长期离线使用。",
      pricingProFeat1: "包含免费版全部本地评分、改写与面试功能",
      pricingProFeat2: "无限次 ATS 三套专业排版（经典衬线 / 现代无衬线 / 紧凑单页）PDF 导出",
      pricingProFeat3: "离线签名激活码，本地校验一次生效、永久可用",
      pricingProFeat4: "零月费订阅、零账号绑定、零联网验证",
      pricingProFeat5: "支持小红书 / 闲鱼 / Gumroad 渠道获取离线激活码",
      btnPricingOpenLicense: "输入 Pro 离线激活码",
      btnPricingActivated: "✓ 已激活 OfferForge {tier}（更换激活码）",
      faqHeading: "常见问题（FAQ）",
      faqQ1: "我的简历数据会上传到服务器吗？",
      faqA1: "不会。OfferForge 核心评分、关键词分析、投递看板与 ATS PDF 预览全部在你的本地浏览器完成，简历草稿仅保存在本地 localStorage，绝不上传第三方服务器。",
      faqQ2: "免费版和 Pro 买断版有什么区别？",
      faqA2: "免费版已完整开放无限次止损评分、双语关键词热力图、5 题面试闪卡、离线/BYOK STAR 改写与求职信、战报图、投递看板及 2 次 ATS PDF 导出体验；Pro 一次买断版在此基础上解锁无限次 ATS 三套排版 PDF 导出。",
      faqQ3: "离线激活码如何获取？如何保证永久生效？",
      faqA3: "你可通过小红书、闲鱼或 Gumroad 渠道获取 OFFER-PRO-XXXX-XXXX-CCCC 格式的离线激活码。激活码采用本地签名校验，无需联网验证或登录账号，验证通过后保存在本地浏览器即可永久生效。",
      faqQ4: "必须配置 BYOK AI 接口才能使用 STAR 改写和求职信吗？",
      faqA4: "不需要。STAR 经历改写与 JD 靶向求职信均内置免 Key 离线规则引擎，开箱即可直接生成；如果你有 DeepSeek、OpenAI、Gemini 或本地 Ollama 接口，也可以按需选配 BYOK 以获得更深度润色。",
      faqQ5: "为什么坚持使用 ATS 单栏排版导出 PDF？",
      faqA5: "双栏、表格或复杂图形简历在国内外 ATS 机筛解析时极易出现文字错位或漏读。OfferForge 坚持单栏可检索纯文本排版，通过浏览器原生打印导出矢量 PDF，确保 HR 与机筛系统都能 100% 准确读取。",
      resumeVersionSelectAria: "本地简历版本选择器",
      resumeVersionSelectEmpty: "暂无已存版本（最多 10 份）",
      resumeVersionSelectPlaceholder: "切换已存简历版本（{n}/{max}）",
      resumeVersionNamePlaceholder: "版本名（如：母版 / 大厂后端）",
      btnSaveResumeVersion: "保存版本",
      btnCompareResumeVersions: "横评已存版本",
      btnDeleteResumeVersion: "删除版本",
      resumeVersionCompareTitle: "多版本简历 × 当前 JD 横评排名（共 {n} 份）",
      btnCloseResumeCompare: "收起",
      resumeVersionBestBadge: "最佳匹配",
      resumeVersionCompareScore: "匹配分 {score}/5",
      resumeVersionCompareAts: "ATS {pct}%",
      resumeVersionCompareMissing: "缺失 {count} 词：{keywords}",
      resumeVersionCompareNoMissing: "缺失 0 词 · 关键词全覆盖",
      btnLoadAndAnalyzeVersion: "载入并分析",
      toastResumeVersionCompareNeedJd: "请先粘贴目标岗位 JD，再横评已存简历版本",
      toastResumeVersionCompareNeedVersions: "请先保存至少 1 份简历版本，再进行横评",
      toastResumeVersionCompareLoaded: "已载入「{name}」并完成匹配重测",
      toastResumeVersionNeedContent: "请先粘贴简历内容后再保存版本",
      toastResumeVersionSaved: "已保存简历版本「{name}」",
      toastResumeVersionUpdated: "已更新简历版本「{name}」",
      toastResumeVersionLoaded: "已切换至简历版本「{name}」",
      toastResumeVersionDeleted: "已删除简历版本「{name}」",
      toastResumeVersionSelectFirst: "请先选择要删除的简历版本",
      atsPreflightAria: "ATS 导出前体检与快捷操作",
      atsPageEmpty: "约 0.0 页 · 待填入简历",
      atsPageOnePage: "约 {pages} 页 · 单页适配",
      atsPageBorderlineCompactTip: "约 {pages} 页 · 接近超页（可切紧凑单页）",
      atsPageBorderlineTrimTip: "约 {pages} 页 · 接近超页（建议精简要点）",
      atsPageMultiCompactTip: "约 {pages} 页 · 超出单页（可切紧凑单页）",
      atsPageMultiTrimTip: "约 {pages} 页 · 超出单页（建议精简至 1 页）",
      atsPlaceholderAlert: "未替换占位符 {count} 处：{placeholders}",
      atsMissingContactWarn: "缺少联系方式（建议补充邮箱/电话）",
      btnCopyAtsPlain: "复制 ATS 纯文本",
      btnDownloadAtsTxt: "下载简历 .txt",
      btnAtsQuickPrintPdf: "导出 ATS PDF",
      toastAtsPlainCopied: "已复制单栏 ATS 纯文本到剪贴板！",
      toastAtsPlainCopyFail: "复制失败，请手动选中预览文本复制",
      toastAtsTxtDownloaded: "已下载 ATS 纯文本简历：{name}",
      toastAtsPdfPlaceholderWarn: "提醒：简历中仍有 {count} 处未替换占位符（{placeholders}），建议替换为真实数据后再投递",
      resultTabsAria: "分析结果工作台分栏导航",
      resultTabAll: "全部展开",
      resultTabDiagnose: "诊断与面试",
      resultTabStar: "STAR 改写",
      resultTabCover: "求职信",
      resultTabShare: "战报分享",
      resultTabAts: "ATS 预览",
      btnInstallApp: "安装应用",
      toastInstallAccepted: "正在安装 OfferForge 到桌面，安装后可离线秒开！",
      toastSaveCancelled: "已取消保存"
    },
    en: {
      pageTitle: "OfferForge ⚡ — Local Bilingual Job-Fit Scorer & ATS Resume Studio",
      langToggleLabel: "中文",
      langToggleAria: "切换到中文",
      brandSub: "100% Local Bilingual Job-Fit Scorer · ATS Single-Column Studio",
      btnSample: "Load Sample",
      btnOpenLicense: "Enter Pro Key",
      heroTitle: "Score Every Role in 10 Seconds: Skip Low-Fit Jobs & Close ATS Gaps",
      heroDesc: "Runs 100% locally—your resume never leaves your device. Paste your resume and target JD to get a 1–5 stop-loss fit score, ATS keyword gap heatmap, clean single-column PDF preview, and tailored interview questions.",
      badgeBilingual: "Bilingual EN/ZH ATS Engine",
      badgePrivacy: "Zero-Server Privacy",
      badgeOfflinePro: "Offline Lifetime Pro Key",
      resumeHeading: "1. Paste Your Current Resume (EN / ZH)",
      resumePlaceholder: "Paste your resume text (include quantified achievements; stored only in your local browser)...",
      jdHeading: "2. Paste Target Job Description (JD)",
      jdPlaceholder: "Paste role responsibilities and requirements (works with LinkedIn / Indeed / BOSS Zhipin)...",
      btnAnalyze: "⚡ Score Fit & ATS Gaps (10s)",
      btnPrintPdf: "Export ATS Single-Column PDF",
      runTip: "Tip: Click \"Load Sample\" to see a live score and ATS gap analysis in 1 second",
      matchedHeading: "Matched Core Keywords",
      missingHeading: "Missing High-Priority Keywords (Add to Resume)",
      suggestionsHeading: "Tailored Rewrite & Stop-Loss Advice",
      interviewHeading: "High-Probability Interview Questions for This JD",
      atsPreviewHeading: "ATS Single-Column Selectable Preview (Zero Print Garbling)",
      atsSafeBadge: "ATS-Safe Single Column",
      atsPresetLabel: "Layout Preset:",
      atsPresetGroupAria: "ATS resume layout presets",
      atsPresetClassic: "Classic Serif",
      atsPresetModern: "Modern Sans",
      atsPresetCompact: "Compact 1-Page",
      licenseModalTitle: "Activate OfferForge Pro (One-Time · Offline Forever)",
      licenseModalDesc: "Enter your offline license key to unlock unlimited ATS PDF exports and full interview prep.",
      btnCloseLicense: "Cancel",
      btnVerifyLicense: "Verify & Activate",
      atsPctPrefix: "Est. ATS Pass Rate: ",
      matchedEmpty: "No clear keyword matches yet",
      missingEmpty: "All core keywords covered!",
      planPro: "OfferForge {tier} Active · Unlimited Exports",
      planFree: "Free Trial: {left} PDF export(s) left",
      countUnit: "{n} chars",
      toastSampleLoaded: "Sample loaded and 10-second analysis complete!",
      toastNeedBoth: "Please paste both your resume and target JD first.",
      toastAnalyzeDone: "Analysis complete!",
      toastOfflineDone: "Offline analysis complete!",
      toastNeedResume: "Please paste your resume first.",
      toastFreeLimit: "Free export limit reached. Enter a Pro key to unlock unlimited exports.",
      toastLicenseActivated: "Activated! OfferForge {tier} is unlocked permanently.",
      errLicenseFormat: "Key format must be OFFER-PRO-XXXX-XXXX-CCCC",
      errLicenseChecksum: "Invalid license checksum. Please double-check the key.",
      verdictStrong: "Strong Fit — Apply Now",
      verdictModerate: "Tailor Gaps Before Applying",
      verdictSkip: "Low Fit — Skip to Save Time",
      suggestMissing: "Naturally weave missing high-priority keywords into your bullets: {terms}.",
      suggestMetrics: "Low metric density: add concrete numbers to at least 3 bullets (e.g., +25% conversion, 3x faster delivery).",
      suggestWeakVerbs: "Detected {count} bullet(s) using weak passive verbs (e.g., responsible for / 负责 / 参与); replace them with strong action verbs (Led/Architected/Drove) and quantified results.",
      suggestShortResume: "Resume content is brief: expand your 2 most recent roles using the STAR format (Situation, Action, Quantified Result).",
      suggestAllGood: "Strong keyword coverage and metric density! Ready to export your ATS-safe single-column PDF.",
      weakBulletsHeading: "Weak Verb & Metric Diagnostics (Suggested Rewrites)",
      issueWeakVerb: "Weak Verb",
      issueMissingMetric: "No Metric",
      interviewQ1: "Walk through a STAR example where you applied \"{term}\" to deliver measurable business impact.",
      interviewQ2: "This role emphasizes \"{term}\". What transferable experience prepares you to own it?",
      interviewQ3: "Which quantified achievement on your resume are you most proud of, and how would you improve it today?",
      interviewQ4: "Under tight resources and deadlines, how would you weigh short-term delivery against long-term scalability when designing around \"{term}\"?",
      interviewQ5: "When a \"{term}\" initiative hits cross-functional misalignment or schedule risk, how do you realign stakeholders and mitigate downside?",
      interviewFallbackCore: "core domain expertise",
      interviewFallbackExec: "execution",
      interviewFallbackTradeoff: "core system & product design",
      interviewFallbackCollab: "cross-functional delivery",
      interviewFallbackMetric: "core business KPIs",
      interviewProgressInit: "Practiced 0 / 5",
      interviewProgressBadge: "Practiced {done} / {total}",
      btnExpandAllFlashcards: "Expand All Frameworks",
      btnCollapseAllFlashcards: "Collapse All Frameworks",
      btnCopyAllFlashcards: "Copy All Notes",
      btnExportInterviewPrep: "Export Notes .md",
      btnShowStarScaffold: "Show STAR Framework",
      btnHideStarScaffold: "Hide Framework",
      btnFlashcardMarkPracticed: "Mark Practiced",
      btnFlashcardPracticed: "✓ Practiced",
      btnCopyFlashcardOutline: "Copy Outline",
      badgeFlashcardHasNotes: "Notes",
      fcNotesHeading: "My Answer Notes",
      fcNotesPlaceholder: "Draft your STAR talking points, key metrics, or follow-up answers (auto-saved locally per JD, max 1200 chars)...",
      fcNotesAria: "Personal answer notes for question {num}",
      interviewPrepFallbackRole: "Target Role",
      interviewPrepMdTitle: "Interview Prep Notes · {role}",
      toastFlashcardCopied: "Copied interview outline & STAR framework!",
      toastAllFlashcardsCopied: "Copied all 5 interview questions & prep notes!",
      toastInterviewPrepExported: "Exported interview prep Markdown file!",
      toastFlashcardCopyFail: "Copy failed—please select and copy the outline manually.",
      fcCatBehavioral: "Behavioral · Core Match",
      fcCatGapBridge: "Gap Bridge · Transfer",
      fcCatMetrics: "Metrics · Deep Dive",
      fcCatTradeoff: "Scenario · Trade-off",
      fcCatCollab: "Collaboration · Risk",
      starLabelS: "S · Situation",
      starLabelT: "T · Task",
      starLabelA: "A · Action",
      starLabelR: "R · Result",
      fcCoreS: "Set the business context, baseline bottleneck, and real constraints around \"{term}\" (team size, timeline, metrics).",
      fcCoreT: "Clarify your direct personal ownership and success criteria, separating your contribution from the wider team.",
      fcCoreA: "Break down 2–3 decisive steps you executed using \"{term}\", explaining why you chose that approach.",
      fcCoreR: "Share verified before-vs-after metrics (conversion, speed, revenue) plus reusable playbooks left behind.",
      fcGapS: "Be transparent about your direct exposure boundary on \"{term}\" while anchoring on your closest adjacent project.",
      fcGapT: "Frame the underlying business problem behind \"{term}\" and your goal when stepping into an unfamiliar domain.",
      fcGapA: "Connect transferable fundamentals with a concrete 30-day ramp plan for \"{term}\" (docs, prototype, peer review).",
      fcGapR: "Back it up with a past rapid-ramp win that proves low switching cost and reliable delivery speed.",
      fcMetricS: "Pick your highest-signal resume metric (linked to \"{term}\") and state the pre-optimization baseline and pain point.",
      fcMetricT: "Define the target KPI, north-star goal, and guardrail metrics you protected against unintended regressions.",
      fcMetricA: "Walk through your metric tree, attribution method (control group / funnel cohort), and the key lever that moved the needle.",
      fcMetricR: "State the net lift and sustained retention, then proactively share 1–2 improvements you would make if redoing it today.",
      fcTradeoffS: "Describe a concrete decision point around \"{term}\" under tight schedule, budget, or tech-debt constraints with two options.",
      fcTradeoffT: "State the primary business constraint to optimize first (launch date, reliability floor, or ROI threshold).",
      fcTradeoffA: "Compare options on cost, risk, and extensibility—explain why you shipped a scoped MVP with clean interfaces for phase 2.",
      fcTradeoffR: "Share post-launch outcomes and how the design evolved, demonstrating commercial pragmatism and long-term thinking.",
      fcCollabS: "Recount a moment on a \"{term}\" project where partner teams (eng/product/design/ops) had conflicting goals or slip risk.",
      fcCollabT: "Define your role in realigning stakeholders around a shared north-star metric while protecting the critical path.",
      fcCollabA: "Detail how you used data to prioritize, negotiated scope cuts, and set clear risk-mitigation checkpoints.",
      fcCollabR: "Highlight the final delivery outcome, avoided downside, and the working agreement that prevented repeat friction.",
      termSep: ", ",
      starHeading: "One-Click STAR Bullet Rewrite Studio",
      starBadgeOffline: "Key-Free Offline Ready · Optional BYOK AI",
      starBadgeByok: "BYOK AI Deep Rewrite Results",
      btnStarOffline: "Offline STAR Rewrite",
      btnStarByok: "BYOK AI Deep Rewrite",
      btnStarByokLoading: "Generating with BYOK AI...",
      btnByokConfig: "Configure BYOK API",
      btnByokConfigClose: "Hide BYOK Config",
      byokPrivacyNote: "Your API key stays strictly in localStorage and calls your configured OpenAI-compatible endpoint directly—never via a proxy.",
      byokProviderLabel: "Provider Preset",
      byokBaseUrlLabel: "Base URL (OpenAI-Compatible)",
      byokBaseUrlPlaceholder: "Endpoint host, e.g. api.deepseek.com/v1",
      byokModelLabel: "Model Name",
      byokModelPlaceholder: "e.g. deepseek-chat / gpt-4o-mini",
      byokApiKeyLabel: "API Key (Local Browser Only)",
      byokApiKeyPlaceholder: "Enter your API key (optional for local Ollama)",
      starEmptyHint: "Click \"Offline STAR Rewrite\" for up to 3 key-free before→after bullet upgrades, with one-click apply & ATS re-scoring.",
      starOriginalLabel: "Original",
      starRewrittenLabel: "STAR Rewrite Suggestion",
      starAddedKwPrefix: "Added keywords: ",
      btnStarCopy: "Copy",
      btnStarApply: "Apply & Re-Score",
      btnStarApplied: "Applied",
      btnStarUndo: "Undo",
      starPlaceholderWarn: "Fill metrics: {placeholders}",
      toastStarReverted: "Reverted STAR rewrite and re-scored your resume.",
      starScoreDeltaRevertText: "Reverted & Re-scored: Fit {beforeScore} → {afterScore} ({scoreDiff}) · Est. ATS {beforeAts}% → {afterAts}% ({atsDiff}%)",
      toastStarNeedResume: "Please paste your resume first before generating STAR rewrites.",
      toastStarOfflineDone: "Generated {count} key-free offline STAR rewrite(s)!",
      toastStarByokDone: "BYOK AI generated {count} deep STAR rewrite(s)!",
      toastStarEmpty: "No rewritable bullet lines detected—add experience bullets and try again.",
      toastStarCopied: "Copied STAR rewrite to clipboard!",
      toastStarCopyFail: "Copy failed—please select and copy the text manually.",
      toastByokFallbackNoKey: "No BYOK API key configured—fell back to key-free offline STAR rewrite.",
      toastByokFallbackError: "BYOK request failed or returned invalid JSON—fell back to offline STAR rewrite.",
      starScoreDeltaText: "Applied & Re-scored: Fit {beforeScore} → {afterScore} ({scoreDiff}) · Est. ATS {beforeAts}% → {afterAts}% ({atsDiff}%)",
      btnSaveToTracker: "Save to Job Tracker",
      trackerHeading: "Local Job Application Tracker",
      trackerCountBadge: "{n} saved",
      btnExportLocalBackup: "Export Backup .json",
      btnImportLocalBackup: "Import Backup",
      toastLocalBackupExported: "Exported local backup ({versions} resume versions, {tracker} tracker items; API keys excluded).",
      toastLocalBackupTooLarge: "Backup file exceeds the 2MB limit.",
      toastLocalBackupInvalid: "Invalid backup JSON. Please choose an OfferForge .json backup file.",
      toastLocalBackupImported: "Backup merged: +{versions} resume version(s), +{tracker} tracker item(s), {drafts} empty draft(s) restored.",
      btnExportTrackerCsv: "Export CSV",
      trackerFilterAll: "All",
      trackerStatusSaved: "To Apply",
      trackerStatusApplied: "Applied",
      trackerStatusInterview: "Interviewing",
      trackerStatusOffer: "Offer",
      trackerStatusSkipped: "Skipped",
      trackerUntitledRole: "Untitled Role",
      trackerEmptyAll: "No saved roles yet. Click \"Save to Job Tracker\" after scoring a role to track applications locally and export CSV.",
      trackerEmptyFilter: "No applications in this status yet.",
      trackerMissingBadge: "{n} missing",
      trackerStatusLabel: "Status",
      trackerNotePlaceholder: "Add a short note (referral, comp range, interview stage)...",
      btnTrackerReload: "Reload & Score",
      btnTrackerDelete: "Delete",
      toastTrackerNeedAnalysis: "Please run a fit analysis before saving to the tracker.",
      toastTrackerSaved: "Saved \"{role}\" to your job tracker!",
      toastTrackerReloaded: "Reloaded \"{role}\" JD and re-scored!",
      toastTrackerReloadNeedResume: "Loaded \"{role}\" JD. Paste your resume to run scoring.",
      toastTrackerStatusUpdated: "Updated status to \"{status}\"",
      toastTrackerDeleted: "Removed role from job tracker.",
      toastTrackerExportEmpty: "No tracker records to export yet.",
      toastTrackerExported: "Exported {n} application(s) to CSV!",
      csvColRole: "Role Title",
      csvColStatus: "Status",
      csvColFitScore: "Fit Score",
      csvColAtsPct: "ATS Pass Rate (%)",
      csvColVerdict: "Verdict",
      csvColMissingCount: "Missing Keywords",
      csvColNote: "Note",
      csvColCreatedAt: "Saved At",
      btnImportFile: "Import .txt/.md",
      btnClearDraft: "Clear",
      toastImportUnsupported: "Only .txt or .md plain-text files are supported.",
      toastImportTooLarge: "File exceeds the 200KB limit. Please trim it and try again.",
      toastImportEmpty: "File is empty—nothing imported.",
      toastImportReadError: "Failed to read local file. Please try again.",
      toastImportSuccess: "Imported \"{name}\" locally!",
      toastClearedResume: "Cleared resume draft.",
      toastClearedJd: "Cleared JD draft.",
      coverLetterHeading: "JD-Targeted Cover Letter Studio",
      coverLetterBadgeOffline: "Key-Free Offline Ready · Optional BYOK AI",
      coverLetterBadgeByok: "BYOK AI Polished Draft",
      coverLetterToneGroupAria: "Cover letter tone",
      coverLetterToneLabel: "Tone:",
      coverLetterToneProfessional: "Professional",
      coverLetterToneConcise: "Concise",
      coverLetterToneColdEmail: "Cold Email",
      btnCoverLetterOffline: "Offline Generate",
      btnCoverLetterByok: "BYOK AI Polish",
      btnCoverLetterByokLoading: "Polishing with BYOK AI...",
      btnCopyCoverLetter: "Copy Letter",
      btnDownloadCoverLetter: "Download .txt",
      coverLetterPlaceholder: "Click \"Offline Generate\" or \"BYOK AI Polish\" to draft a JD-targeted bilingual cover letter, then edit, copy, or download as .txt...",
      coverLetterFallbackRole: "the open role",
      coverLetterFallbackSender: "Prospective Candidate",
      coverLetterFallbackSkills: "core domain and execution skills",
      toastCoverLetterNeedBoth: "Please paste both your resume and target JD before generating a cover letter.",
      toastCoverLetterOfflineDone: "Generated key-free offline cover letter!",
      toastCoverLetterByokDone: "BYOK AI polished your cover letter!",
      toastCoverLetterByokFallbackNoKey: "No BYOK API key configured—fell back to key-free offline cover letter.",
      toastCoverLetterByokFallbackError: "BYOK request failed or returned empty text—fell back to offline cover letter.",
      toastCoverLetterEmpty: "Cover letter is empty—please generate one first.",
      toastCoverLetterCopied: "Copied cover letter to clipboard!",
      toastCoverLetterCopyFail: "Copy failed—please select and copy the text manually.",
      toastCoverLetterDownloaded: "Downloaded cover letter: {name}",
      shareCardHeading: "Before → After Report & Share Card",
      shareCardModeSingle: "Single Fit Report",
      shareCardModeCompare: "Before → After Comparison",
      btnDownloadShareCard: "Download PNG Card",
      btnCopyShareSummary: "Copy Report Summary",
      btnResetShareBaseline: "Set as Baseline",
      shareCardBeforeLabel: "Before (Baseline)",
      shareCardAfterLabel: "After (Current)",
      shareCardFitLabel: "Fit Score",
      shareCardAtsLabel: "Est. ATS Pass Rate",
      shareCardAddedKwLabel: "Newly Matched Keywords",
      shareCardMatchedKwLabel: "Matched Core Keywords",
      shareCardCompareHint: "Tip: Apply STAR rewrites or edit your resume and re-score the same JD to unlock Before → After comparison.",
      shareCardUntitledRole: "Target Role",
      shareCardFooterTag: "100% Local · Zero-Upload ATS Analysis · OfferForge",
      shareCardSummaryTitleSingle: "⚡ OfferForge Job-Fit Report | {role}",
      shareCardSummaryTitleCompare: "⚡ OfferForge Resume Upgrade Report | {role}",
      shareCardSummaryVerdictLabel: "Verdict",
      toastShareNeedAnalysis: "Please run a fit analysis before exporting a report.",
      toastShareBaselineReset: "Saved current result as the before-rewrite baseline for this JD.",
      toastShareSummaryCopied: "Copied report summary to clipboard!",
      toastShareSummaryCopyFail: "Copy failed—please select and copy the summary manually.",
      toastSharePngDone: "Exported PNG share card: {name}",
      toastSharePngFail: "Local PNG export is unavailable in this browser—try copying the report summary instead.",
      pricingFaqHeading: "Free vs Pro One-Time · FAQ",
      pricingFaqSub: "Core job-fit scoring and local tools are free forever; Pro one-time unlocks unlimited ATS PDF exports across all 3 layout presets.",
      pricingNoSubBadge: "Zero Subscription · Offline Lifetime",
      pricingFreeTitle: "Free Plan",
      pricingFreeBadge: "Free Forever",
      pricingFreeDesc: "Ready-to-use local job-fit stop-loss scorer and ATS checkup suite.",
      pricingFreeFeat1: "Unlimited 1–5 stop-loss job-fit scoring and diagnostics",
      pricingFreeFeat2: "Bilingual EN/ZH ATS keyword gap heatmap",
      pricingFreeFeat3: "5 JD-tailored interview flashcards with STAR scaffolds",
      pricingFreeFeat4: "Key-free offline & optional BYOK AI STAR rewrites and cover letters",
      pricingFreeFeat5: "Before → After comparison report & PNG share card",
      pricingFreeFeat6: "Local job application tracker with one-click CSV export",
      pricingFreeFeat7: "Includes 2 free ATS single-column PDF exports",
      pricingProTitle: "Pro One-Time",
      pricingProStatusFree: "One-Time · Lifetime Offline",
      pricingProStatusActive: "✓ {tier} Active · Lifetime",
      pricingProDesc: "Built for active job sprints—activate once and use offline forever.",
      pricingProFeat1: "Everything in Free for local scoring, rewriting, and interview prep",
      pricingProFeat2: "Unlimited ATS PDF exports across all 3 presets (Classic Serif / Modern Sans / Compact 1-Page)",
      pricingProFeat3: "Offline signed license key verified locally and persisted permanently",
      pricingProFeat4: "Zero monthly subscription, zero account login, zero server check-ins",
      pricingProFeat5: "Get your offline license key via Xiaohongshu / Xianyu / Gumroad",
      btnPricingOpenLicense: "Enter Pro Offline Key",
      btnPricingActivated: "✓ OfferForge {tier} Active (Manage Key)",
      faqHeading: "Frequently Asked Questions (FAQ)",
      faqQ1: "Does my resume data ever get uploaded to a server?",
      faqA1: "No. Core scoring, keyword analysis, the job tracker, and ATS PDF preview all run 100% inside your local browser. Drafts stay in localStorage and are never sent to any third-party server.",
      faqQ2: "What is the difference between Free and Pro One-Time?",
      faqA2: "Free already includes unlimited fit scoring, bilingual keyword heatmaps, 5 interview flashcards, offline/BYOK STAR rewrites & cover letters, share cards, the job tracker, and 2 ATS PDF exports. Pro One-Time unlocks unlimited ATS PDF exports across all 3 layout presets.",
      faqQ3: "How do I get an offline Pro key, and does it really last forever?",
      faqA3: "You can obtain an OFFER-PRO-XXXX-XXXX-CCCC key via Xiaohongshu, Xianyu, or Gumroad. Keys are verified locally with an offline checksum—no account or online check-in required—and stay active permanently in your browser.",
      faqQ4: "Do I have to configure a BYOK AI API key to use STAR rewrites or cover letters?",
      faqA4: "No. Both STAR bullet rewrites and JD-targeted cover letters ship with a built-in key-free offline engine. You can optionally add your own DeepSeek, OpenAI, Gemini, or local Ollama endpoint anytime for deeper AI polishing.",
      faqQ5: "Why does OfferForge insist on single-column ATS PDF exports?",
      faqA5: "Multi-column layouts, tables, and heavy graphics often scramble text order in ATS parsers. OfferForge exports clean single-column selectable vector PDFs via native browser print so both recruiters and ATS parsers read 100% of your content accurately.",
      resumeVersionSelectAria: "Local resume version selector",
      resumeVersionSelectEmpty: "No saved versions yet (up to 10)",
      resumeVersionSelectPlaceholder: "Switch saved resume ({n}/{max})",
      resumeVersionNamePlaceholder: "Version name (e.g. Master / Backend)",
      btnSaveResumeVersion: "Save Version",
      btnCompareResumeVersions: "Compare Saved",
      btnDeleteResumeVersion: "Delete",
      resumeVersionCompareTitle: "Saved Resume Ranking vs. Current JD ({n})",
      btnCloseResumeCompare: "Collapse",
      resumeVersionBestBadge: "Best Match",
      resumeVersionCompareScore: "Fit {score}/5",
      resumeVersionCompareAts: "ATS {pct}%",
      resumeVersionCompareMissing: "{count} missing: {keywords}",
      resumeVersionCompareNoMissing: "0 missing · Full keyword coverage",
      btnLoadAndAnalyzeVersion: "Load & Analyze",
      toastResumeVersionCompareNeedJd: "Please paste a target JD before comparing saved resume versions.",
      toastResumeVersionCompareNeedVersions: "Please save at least 1 resume version before comparing.",
      toastResumeVersionCompareLoaded: "Loaded \"{name}\" and refreshed job-fit analysis.",
      toastResumeVersionNeedContent: "Please paste your resume before saving a version.",
      toastResumeVersionSaved: "Saved resume version \"{name}\"!",
      toastResumeVersionUpdated: "Updated resume version \"{name}\"!",
      toastResumeVersionLoaded: "Switched to resume version \"{name}\".",
      toastResumeVersionDeleted: "Deleted resume version \"{name}\".",
      toastResumeVersionSelectFirst: "Please select a saved version to delete first.",
      atsPreflightAria: "ATS preflight checks and quick export actions",
      atsPageEmpty: "~0.0 pages · Paste resume",
      atsPageOnePage: "~{pages} page · 1-Page Fit",
      atsPageBorderlineCompactTip: "~{pages} pages · Borderline (try Compact 1-Page)",
      atsPageBorderlineTrimTip: "~{pages} pages · Borderline (trim bullets)",
      atsPageMultiCompactTip: "~{pages} pages · Multi-Page (try Compact 1-Page)",
      atsPageMultiTrimTip: "~{pages} pages · Multi-Page (trim to 1 page)",
      atsPlaceholderAlert: "{count} unreplaced placeholder(s): {placeholders}",
      atsMissingContactWarn: "Missing contact info (add email/phone)",
      btnCopyAtsPlain: "Copy ATS Plain Text",
      btnDownloadAtsTxt: "Download .txt",
      btnAtsQuickPrintPdf: "Export ATS PDF",
      toastAtsPlainCopied: "Copied single-column ATS plain text to clipboard!",
      toastAtsPlainCopyFail: "Copy failed—please select and copy the preview text manually.",
      toastAtsTxtDownloaded: "Downloaded ATS plain-text resume: {name}",
      toastAtsPdfPlaceholderWarn: "Reminder: {count} unreplaced placeholder(s) found ({placeholders})—replace with real numbers before submitting.",
      resultTabsAria: "Analysis workspace sections",
      resultTabAll: "All Sections",
      resultTabDiagnose: "Diagnostics & Prep",
      resultTabStar: "STAR Rewrite",
      resultTabCover: "Cover Letter",
      resultTabShare: "Share Card",
      resultTabAts: "ATS Preview",
      btnInstallApp: "Install App",
      toastInstallAccepted: "Installing OfferForge as a standalone app for instant offline launch!",
      toastSaveCancelled: "Save cancelled"
    }
  };

  const SAMPLE_RESUME = `林晓明 | Senior Product Manager (Bilingual ZH/EN)
Email: demo@example.com | Portfolio: github.com/demo

核心经历：
- 负责 SaaS 增长与用户留存，主导核心引导流程重构与 A/B testing，30日留存率提升 24%。
- 使用 SQL 与 Tableau 搭建漏斗数据分析体系，定位转化流失节点并推动商业化改版，季度收入增长 $180k。
- 协调研发、设计与运营跨部门协作，基于 Figma 原型按 Agile 节奏交付 6 个重点版本。`;

  const SAMPLE_JD = `Senior Product Manager — AI SaaS & Growth (Bilingual)
Responsibilities:
- Own product roadmap, PRD writing, and go-to-market (GTM) strategy for our B2B SaaS platform.
- Drive user growth, funnel optimization, A/B testing, and retention metrics using SQL analytics.
- Partner with engineering on LLM / Agent workflow features and Prompt Engineering quality benchmarks.
- Strong stakeholder communication, pricing experiments, and OKR execution.`;

  const SAMPLE_RESUME_EN = `Alex Chen | Senior Product Manager — B2B SaaS & Growth
Email: alex.chen@example.com | Location: San Francisco, CA (Remote-Ready)

EXPERIENCE
Senior Product Manager, CloudPulse SaaS (2022–Present)
- Owned self-serve onboarding roadmap and ran 18 A/B testing experiments, lifting 30-day retention by 26% and funnel conversion by 19%.
- Built executive SQL analytics and Tableau dashboards to pinpoint churn drivers, unlocking $320k in incremental ARR within 2 quarters.
- Partnered with engineering and design using Figma prototypes and Agile sprints to ship 6 flagship B2B workflow releases on schedule.

Product Manager, MetricFlow Analytics (2019–2022)
- Authored PRD specs and coordinated cross-functional growth launches, scaling weekly active teams by 2.4x across 140 enterprise accounts.`;

  const SAMPLE_JD_EN = `Senior Product Manager — AI SaaS & Growth
About the Role:
- Own the product roadmap, PRD definition, and go-to-market (GTM) strategy for our B2B SaaS platform.
- Drive user growth, funnel optimization, A/B testing, and retention using SQL analytics and experimentation.
- Collaborate with engineering on LLM and Agent workflows, establishing Prompt Engineering evaluation benchmarks.
- Lead pricing experiments, stakeholder alignment, and quarterly OKR execution across product, sales, and marketing.`;

  let currentLang = "zh";
  let currentAtsPreset = "classic";
  let currentResultTab = "all";
  let analysisCardsVisible = true;
  let lastAnalysis = null;
  let lastStarRewrites = [];
  let lastStarMode = "offline";
  let lastScoreDelta = null;
  let currentTrackerFilter = "all";
  const INTERVIEW_PREP_STORAGE_KEY = "offerforge_interview_prep";
  const MAX_INTERVIEW_PREP_RECORDS = 30;
  const MAX_INTERVIEW_NOTE_CHARS = 1200;

  let interviewPracticedIds = new Set();
  let interviewExpandedIds = new Set();
  let interviewNotesMap = {};
  let lastInterviewFlashcards = [];
  let currentCoverLetterTone = "professional";
  let lastCoverLetterMode = "offline";
  let lastCoverLetterGenerated = false;
  let coverLetterUserEdited = false;
  let shareBaseline = null;
  let selectedResumeVersionId = "";
  let staticApiUnavailable = false;
  let deferredInstallPrompt = null;

  function storageGet(key, fallback) {
    try {
      const val = localStorage.getItem(key);
      return val === null ? fallback : val;
    } catch (_) {
      return fallback;
    }
  }

  function storageSet(key, value) {
    try {
      localStorage.setItem(key, value);
    } catch (_) {}
  }

  function dict(lang) {
    return I18N[lang === "en" ? "en" : "zh"];
  }

  function t(key, vars, lang) {
    const table = dict(lang || currentLang);
    let str = table[key] != null ? table[key] : (I18N.zh[key] || "");
    if (vars) {
      Object.keys(vars).forEach(k => {
        str = str.split("{" + k + "}").join(String(vars[k]));
      });
    }
    return str;
  }

  function verdictForLevel(level, lang) {
    if (level === "strong") return t("verdictStrong", null, lang);
    if (level === "moderate") return t("verdictModerate", null, lang);
    return t("verdictSkip", null, lang);
  }

  function toast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("show"), 2800);
  }

  function computeChecksum(tier, seg1, seg2) {
    const payload = SALT + ":" + tier + ":" + seg1 + ":" + seg2;
    let h = 0x811c9dc5;
    for (let i = 0; i < payload.length; i++) {
      h ^= payload.charCodeAt(i);
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    const val = ((h >>> 16) ^ (h & 0xffff)) & 0xffff;
    return val.toString(16).toUpperCase().padStart(4, "0");
  }

  function verifyLicenseOffline(raw) {
    const clean = String(raw || "").trim().toUpperCase();
    const m = /^OFFER-(PRO|MAX)-([A-Z0-9]{4})-([A-Z0-9]{4})-([A-F0-9]{4})$/.exec(clean);
    if (!m) return { ok: false, errorKey: "errLicenseFormat", error: t("errLicenseFormat") };
    if (computeChecksum(m[1], m[2], m[3]) !== m[4]) {
      return { ok: false, errorKey: "errLicenseChecksum", error: t("errLicenseChecksum") };
    }
    return { ok: true, tier: m[1], key: clean };
  }

  function getProTier() {
    const saved = storageGet("offerforge_pro_key", "");
    const v = verifyLicenseOffline(saved);
    return v.ok ? v.tier : "";
  }

  function getExportsUsed() {
    return parseInt(storageGet("offerforge_exports_used", "0"), 10) || 0;
  }

  function refreshPlanBadge() {
    const tier = getProTier();
    const badge = document.getElementById("planBadge");
    if (badge) {
      if (tier) {
        badge.textContent = t("planPro", { tier });
        badge.className = "pill ok";
      } else {
        const left = Math.max(0, FREE_EXPORT_LIMIT - getExportsUsed());
        badge.textContent = t("planFree", { left });
        badge.className = left > 0 ? "pill warn" : "pill miss";
      }
    }
    const pricingStatus = document.getElementById("pricingProStatusBadge");
    if (pricingStatus) {
      if (tier) {
        pricingStatus.textContent = t("pricingProStatusActive", { tier });
        pricingStatus.className = "pill ok";
      } else {
        pricingStatus.textContent = t("pricingProStatusFree");
        pricingStatus.className = "pill warn";
      }
    }
    const pricingBtn = document.getElementById("btnPricingOpenLicense");
    if (pricingBtn) {
      if (tier) {
        pricingBtn.textContent = t("btnPricingActivated", { tier });
        pricingBtn.className = "btn";
      } else {
        pricingBtn.textContent = t("btnPricingOpenLicense");
        pricingBtn.className = "btn btn-primary";
      }
    }
  }

  function escapeRegex(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  const INHERENT_S_SUFFIXES = ["ss", "us", "is", "js", "ts", "ops", "aws", "aas", "dis", "k8s", "tics"];

  function singularStem(term) {
    if (/[^\u0000-\u007f]/.test(term)) return "";
    const key = term.toLowerCase();
    if (key.length < 4 || !key.endsWith("s")) return "";
    if (INHERENT_S_SUFFIXES.some(suf => key.endsWith(suf))) return "";
    return key.slice(0, -1);
  }

  function termMatches(term, raw, low) {
    if (/[^\u0000-\u007f]/.test(term)) {
      if (term === "测试") {
        return low.replace(/a\/?b\s*测试/g, "").includes("测试");
      }
      return low.includes(term.toLowerCase());
    }
    const key = term.toLowerCase();
    if (key.length <= 2 && /^[a-z]+$/.test(key)) {
      return new RegExp("(?<![a-z0-9-])" + escapeRegex(key) + "(?![a-z0-9-])", "i").test(low);
    }
    const suffix = (key.length >= 3 && /[a-rt-wy]$/.test(key)) ? "s?" : "";
    return new RegExp("(?<![a-z0-9])" + escapeRegex(key) + suffix + "(?![a-z0-9])", "i").test(low);
  }

  function isSynonymOfSeen(key, seen) {
    if (seen.has(key)) return true;
    const norm = (key.endsWith(".js") && key.length > 3) ? key.slice(0, -3) : "";
    if (norm && seen.has(norm)) return true;
    for (const candidate of [key, norm]) {
      if (!candidate) continue;
      const aliases = BILINGUAL_ALIASES[candidate] || [];
      for (const alias of aliases) {
        if (seen.has(alias.toLowerCase())) return true;
      }
    }
    for (const existing of seen) {
      const aliases = BILINGUAL_ALIASES[existing] || [];
      if (aliases.includes(key) || (norm && aliases.includes(norm))) return true;
    }
    return false;
  }

  function matchesWithAliases(term, raw, low) {
    if (termMatches(term, raw, low)) return true;
    const key = term.toLowerCase();
    const aliases = BILINGUAL_ALIASES[key] || [];
    for (const alias of aliases) {
      if (termMatches(alias, raw, low)) return true;
    }
    const stem = singularStem(term);
    if (stem) {
      if (termMatches(stem, raw, low)) return true;
      const stemAliases = BILINGUAL_ALIASES[stem] || [];
      for (const alias of stemAliases) {
        if (termMatches(alias, raw, low)) return true;
      }
    }
    return false;
  }

  const METADATA_CONTACT_RE = /(?:@|https?:\/\/|www\.|github\.com|linkedin\.com|^(?:email|e-mail|phone|tel|mobile|location|address|portfolio|website|github|linkedin|邮箱|电话|手机|微信|地址|作品集|个人主页)\s*[:：])/i;
  const RESUME_SECTION_HEADINGS = new Set([
    "experience", "work experience", "professional experience", "employment", "employment history",
    "education", "academic background", "skills", "technical skills", "core skills",
    "competencies", "core competencies", "summary", "professional summary", "profile",
    "about", "about me", "objective", "projects", "key projects", "selected projects",
    "certifications", "certificates", "awards", "honors", "publications", "languages",
    "interests", "additional information",
    "核心经历", "工作经历", "工作经验", "职业经历", "实习经历", "教育背景", "教育经历",
    "学历背景", "项目经历", "项目经验", "核心项目", "专业技能", "技能专长", "核心技能",
    "个人技能", "个人简介", "个人总结", "职业概述", "自我评价", "荣誉奖项", "证书奖项", "语言能力"
  ]);
  const DATE_RANGE_RE = /(?:19|20)\d{2}(?:[./-]\d{1,2})?\s*(?:[-–—~至到]|to)\s*(?:(?:19|20)\d{2}(?:[./-]\d{1,2})?|present|current|now|至今|现在)/i;
  const EN_ACTION_START_RE = /^(?:architected|built|led|drove|owned|managed|designed|developed|implemented|launched|delivered|created|improved|optimized|reduced|increased|scaled|spearheaded|established|coordinated|partnered|collaborated|authored|shipped|migrated|automated|refactored|analyzed|defined|executed|streamlined|mentored|conducted|maintained|supported|operated|resolved|integrated|deployed|tested|reviewed)\b/i;
  const ZH_ACTION_START_RE = /^(?:主导|搭建|推动|重构|设计|开发|实现|优化|提升|降低|完成|使用|通过|基于|协调|统筹|推进|落地|制定|编写|维护|管理|策划|运营|分析|构建|打造|建立|引入|带领|指导|解决|支持|组织|开展)/;
  const TITLE_ROLE_RE = /(?:\b(?:manager|engineer|director|lead|designer|analyst|developer|architect|consultant|specialist|intern|vp|cto|ceo|coo|cpo|founder|head|scientist|researcher|coordinator)\b|产品经理|工程师|总监|经理|负责人|设计师|分析师|顾问|架构师|科学家|实习生)/i;

  const MARKDOWN_HR_RE = /^(?:[-]{3,}|[*]{3,}|[_]{3,}|[=]{3,}|(?:-\s+){2,}-|(?:\*\s+){2,}\*|(?:_\s+){2,}_)$/;

  function stripInlineMarkdown(text) {
    let s = String(text || "");
    s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, "$1");
    s = s.replace(/\*\*([^*]+)\*\*/g, "$1");
    s = s.replace(/__([^_]+)__/g, "$1");
    s = s.replace(/`([^`]+)`/g, "$1");
    return s;
  }

  function isBulletLine(ln) {
    return /^[-•·]/.test(ln) || (ln.startsWith("*") && !ln.startsWith("**")) || /^\d{1,2}(?:\.\s+|[)）、]\s*)/.test(ln);
  }

  function isResumeMetadataLine(line) {
    const ln = String(line || "").trim();
    if (!ln) return true;
    if (MARKDOWN_HR_RE.test(ln)) return true;
    if (isBulletLine(ln)) return false;
    if (/^#{1,6}\s+\S/.test(ln)) return true;

    let norm = ln.replace(/^#+\s*/, "").trim();
    let isStandaloneBold = false;
    while (true) {
      const trimmed = norm.replace(/[:：\s]+$/, "");
      if (
        trimmed.length >= 4 &&
        ((trimmed.startsWith("**") && trimmed.endsWith("**") && !trimmed.slice(2, -2).includes("**")) ||
          (trimmed.startsWith("__") && trimmed.endsWith("__") && !trimmed.slice(2, -2).includes("__")))
      ) {
        isStandaloneBold = true;
        norm = trimmed.slice(2, -2).trim();
      } else {
        break;
      }
    }
    if (!norm) return true;

    if (METADATA_CONTACT_RE.test(norm)) return true;

    const hasMetric = METRIC_RE.test(norm);
    if ((norm.includes("|") || norm.includes("｜")) && !hasMetric) return true;

    const headingNorm = norm.replace(/[:：\s]+$/, "").trim().toLowerCase();
    if (RESUME_SECTION_HEADINGS.has(headingNorm)) return true;

    const hasWeakVerb = WEAK_VERBS_ZH.some(verb => norm.includes(verb)) || WEAK_VERBS_EN_RE.test(norm);

    if (isStandaloneBold && !hasWeakVerb && !hasMetric && !/[.。;；!！?？]/.test(norm)) return true;

    if (DATE_RANGE_RE.test(norm) && !hasWeakVerb && !hasMetric) return true;

    if (
      norm.length < 65 &&
      !hasWeakVerb &&
      !hasMetric &&
      !/[.。;；!！?？]/.test(norm) &&
      !EN_ACTION_START_RE.test(norm) &&
      !ZH_ACTION_START_RE.test(norm) &&
      TITLE_ROLE_RE.test(norm)
    ) {
      return true;
    }

    return false;
  }

  const BULLET_LINE_RE = /^(?:[-*•·]\s*|\d{1,2}(?:\.\s+|[)）、]\s*))/;

  function parseAtsResumeBlocks(resumeText) {
    const raw = String(resumeText || "").trim();
    if (!raw) return [];
    const lines = raw.split(/\r?\n+/).map(x => x.trim()).filter(Boolean);
    const blocks = [];
    let hasName = false;
    let inHeader = false;

    for (let idx = 0; idx < lines.length; idx++) {
      const ln = lines[idx];
      if (MARKDOWN_HR_RE.test(ln)) continue;

      const isBullet = BULLET_LINE_RE.test(ln) && !ln.startsWith("**") && !/^[-*]{2,}$/.test(ln);
      const isContactMeta = !isBullet && METADATA_CONTACT_RE.test(ln);
      const cleanedLine = isBullet ? "" : stripInlineMarkdown(ln.replace(/^#+\s*/, "").trim()).trim();
      const headingNorm = cleanedLine.replace(/[:：\s]+$/, "").trim().toLowerCase();
      const isExplicitMdSection = !isBullet && !isContactMeta && blocks.length > 0 && /^#{2,3}\s+\S/.test(ln) && !DATE_RANGE_RE.test(cleanedLine) && !TITLE_ROLE_RE.test(cleanedLine);
      const isSection = !isBullet && !isContactMeta && (RESUME_SECTION_HEADINGS.has(headingNorm) || isExplicitMdSection);

      if (blocks.length === 0 && !isBullet && !isContactMeta && !isSection) {
        if (!cleanedLine) continue;
        blocks.push({ type: "name", text: cleanedLine });
        hasName = true;
        inHeader = true;
        continue;
      }

      if (isContactMeta) {
        blocks.push({ type: "contact", text: cleanedLine || stripInlineMarkdown(ln).trim() });
        continue;
      }

      if (
        inHeader &&
        hasName &&
        !isBullet &&
        !isSection &&
        (cleanedLine.includes("|") || cleanedLine.includes("｜")) &&
        !DATE_RANGE_RE.test(cleanedLine)
      ) {
        blocks.push({ type: "contact", text: cleanedLine });
        continue;
      }

      inHeader = false;

      if (isSection) {
        blocks.push({ type: "section", text: cleanedLine });
        continue;
      }

      if (isBullet) {
        const itemText = stripInlineMarkdown(ln.replace(BULLET_LINE_RE, "").trim()).trim();
        if (!itemText) continue;
        const prev = blocks[blocks.length - 1];
        if (prev && prev.type === "bullets") {
          prev.items.push(itemText);
        } else {
          blocks.push({ type: "bullets", items: [itemText] });
        }
        continue;
      }

      if (!cleanedLine) continue;

      const hasMetric = METRIC_RE.test(cleanedLine);
      const hasWeakVerb = WEAK_VERBS_ZH.some(verb => cleanedLine.includes(verb)) || WEAK_VERBS_EN_RE.test(cleanedLine);
      const isDateRole = DATE_RANGE_RE.test(cleanedLine) && !hasWeakVerb && !hasMetric;
      const isTitleRole = (
        cleanedLine.length < 65 &&
        !hasWeakVerb &&
        !hasMetric &&
        !/[.。;；!！?？]/.test(cleanedLine) &&
        !EN_ACTION_START_RE.test(cleanedLine) &&
        !ZH_ACTION_START_RE.test(cleanedLine) &&
        TITLE_ROLE_RE.test(cleanedLine)
      );

      if (isDateRole || isTitleRole) {
        blocks.push({ type: "role", text: cleanedLine });
        continue;
      }

      blocks.push({ type: "paragraph", text: cleanedLine });
    }

    return blocks;
  }

  function renderAtsPreview(container, resumeText) {
    if (!container || typeof document === "undefined") return;
    container.textContent = "";
    const blocks = parseAtsResumeBlocks(resumeText);
    for (let i = 0; i < blocks.length; i++) {
      const block = blocks[i];
      if (block.type === "name") {
        const el = document.createElement("div");
        el.className = "ats-name";
        el.textContent = block.text;
        container.appendChild(el);
      } else if (block.type === "contact") {
        const el = document.createElement("div");
        el.className = "ats-contact";
        el.textContent = block.text;
        container.appendChild(el);
      } else if (block.type === "section") {
        const el = document.createElement("h4");
        el.className = "ats-section";
        el.textContent = block.text;
        container.appendChild(el);
      } else if (block.type === "role") {
        const el = document.createElement("div");
        el.className = "ats-role";
        el.textContent = block.text;
        container.appendChild(el);
      } else if (block.type === "bullets") {
        const ul = document.createElement("ul");
        ul.className = "ats-bullets";
        for (let j = 0; j < block.items.length; j++) {
          const li = document.createElement("li");
          li.textContent = block.items[j];
          ul.appendChild(li);
        }
        container.appendChild(ul);
      } else {
        const el = document.createElement("p");
        el.className = "ats-para";
        el.textContent = block.text;
        container.appendChild(el);
      }
    }
  }

  function lintResumeBullets(resumeText) {
    const raw = String(resumeText || "").trim();
    if (!raw) return [];
    const lines = raw.split(/\r?\n+/).map(x => x.trim()).filter(Boolean);
    const findings = [];
    for (let idx = 0; idx < lines.length; idx++) {
      const ln = lines[idx];
      if (isResumeMetadataLine(ln)) continue;
      if (!(isBulletLine(ln) || ln.length > 20)) continue;

      const weakZh = WEAK_VERBS_ZH.find(verb => ln.includes(verb)) || "";
      const weakEnMatch = weakZh ? null : WEAK_VERBS_EN_RE.exec(ln);
      const weakHit = weakZh || (weakEnMatch ? weakEnMatch[0] : "");
      const missingMetric = !METRIC_RE.test(ln);

      const issues = [];
      if (weakHit) issues.push("weak_verb");
      if (missingMetric) issues.push("missing_metric");
      if (!issues.length) continue;

      let hint = "";
      let hintEn = "";
      let priority = 2;
      if (issues.includes("weak_verb") && issues.includes("missing_metric")) {
        if (weakZh) {
          hint = "建议将弱动词「" + weakHit + "」替换为强动作词（如主导/搭建/推动/重构），并补充量化结果（如转化率 +25%、效率提升 2x 或节省 ¥30 万）。";
          hintEn = 'Replace weak verb "' + weakHit + '" with a strong action verb (e.g., Led/Architected/Drove/Delivered) and add a quantified outcome (e.g., +25% conversion, 2x efficiency, or $100k saved).';
        } else {
          hint = "建议将弱表达「" + weakHit + "」替换为强动作词（如 Led/Architected/Drove/Delivered），并补充具体量化指标（如 +25%、3x、$100k）。";
          hintEn = 'Replace weak phrase "' + weakHit + '" with a strong action verb (e.g., Led/Architected/Drove/Delivered) and add a concrete metric (e.g., +25%, 3x, $100k).';
        }
        priority = 0;
      } else if (issues.includes("weak_verb")) {
        if (weakZh) {
          hint = "建议将弱动词「" + weakHit + "」替换为更具主导性的强动作词（如主导/搭建/推动/重构），突出个人贡献。";
          hintEn = 'Replace weak verb "' + weakHit + '" with a stronger ownership verb (e.g., Led/Architected/Drove/Built) to highlight personal impact.';
        } else {
          hint = "建议将弱表达「" + weakHit + "」替换为强动作词（如 Led/Architected/Drove/Launched），突出个人主导权。";
          hintEn = 'Replace weak phrase "' + weakHit + '" with a strong action verb (e.g., Led/Architected/Drove/Launched) to emphasize ownership.';
        }
        priority = 1;
      } else {
        hint = "缺少量化成果：建议补充具体数字指标（如转化率 +20%、效率提升 2x、节省 ¥30 万或覆盖 10 万+ 用户）。";
        hintEn = "Missing quantified impact: add concrete metrics (e.g., +20% conversion, 2x efficiency, $100k saved, or 100k+ users).";
        priority = 2;
      }

      findings.push({ priority, idx, entry: { line: ln, issues, hint, hint_en: hintEn } });
    }
    findings.sort((a, b) => (a.priority - b.priority) || (a.idx - b.idx));
    return findings.slice(0, 5).map(item => item.entry);
  }

  function buildOfflineAdvice(matched, missing, metricHits, weakVerbCount, wordLen, lang) {
    const suggestions = [];
    if (missing.length) {
      suggestions.push(t("suggestMissing", { terms: missing.slice(0, 6).join(t("termSep", null, lang)) }, lang));
    }
    if (metricHits < 3) {
      suggestions.push(t("suggestMetrics", null, lang));
    }
    if (weakVerbCount > 0) {
      suggestions.push(t("suggestWeakVerbs", { count: weakVerbCount }, lang));
    }
    if (wordLen < 350) {
      suggestions.push(t("suggestShortResume", null, lang));
    }
    if (!suggestions.length) {
      suggestions.push(t("suggestAllGood", null, lang));
    }
    const interview = [
      t("interviewQ1", { term: matched[0] || t("interviewFallbackCore", null, lang) }, lang),
      t("interviewQ2", { term: missing[0] || matched[matched.length - 1] || t("interviewFallbackExec", null, lang) }, lang),
      t("interviewQ3", null, lang)
    ];
    return { suggestions, interview };
  }

  function extractKeywordsOffline(text, maxTerms = 20) {
    const raw = String(text || "").trim();
    if (!raw) return [];
    const limit = typeof maxTerms === "number" && maxTerms >= 0 ? maxTerms : 20;
    const cleaned = raw.replace(URL_RE, " ").replace(EMAIL_RE, " ");
    const low = cleaned.toLowerCase();
    const found = [];
    const seen = new Set();

    for (const skill of KNOWN_SKILLS) {
      const key = skill.toLowerCase();
      if (isSynonymOfSeen(key, seen)) continue;
      if (termMatches(skill, cleaned, low)) {
        seen.add(key);
        found.push(skill);
      }
    }

    const phraseTokens = new Set();
    for (const term of seen) {
      if (term.includes(" ") || term.includes("-")) {
        for (const part of term.split(/[\s-]+/)) {
          if (part) phraseTokens.add(part);
        }
      }
      if (term.startsWith(".") && term.length > 1) {
        phraseTokens.add(term.slice(1));
      }
    }

    if (found.length < limit) {
      const counts = new Map();
      const display = new Map();
      const enWordRe = /[a-zA-Z][a-zA-Z0-9+#./-]+/g;
      let m;
      while ((m = enWordRe.exec(cleaned)) !== null) {
        const rawTok = m[0].replace(/^[./-]+|[./-]+$/g, "");
        if (!rawTok) continue;
        const rawLt = rawTok.toLowerCase();
        if (isSynonymOfSeen(rawLt, seen) || phraseTokens.has(rawLt) || ABBREV_NOISE.has(rawLt)) {
          continue;
        }
        const candidates = (rawTok.includes("/") && !SHORT_SLASH_PAIRS.has(rawLt))
          ? rawTok.split("/").map(part => part.replace(/^[./-]+|[./-]+$/g, "")).filter(Boolean)
          : [rawTok];
        for (const tok of candidates) {
          const lt = tok.toLowerCase();
          if (
            lt.length < 3 ||
            lt.length > 25 ||
            EN_STOPWORDS.has(lt) ||
            ABBREV_NOISE.has(lt) ||
            isSynonymOfSeen(lt, seen) ||
            phraseTokens.has(lt) ||
            (lt.length >= 4 && lt.endsWith("s") && (seen.has(lt.slice(0, -1)) || phraseTokens.has(lt.slice(0, -1)))) ||
            DOMAIN_NOISE_RE.test(lt)
          ) {
            continue;
          }
          if (/[A-Z]/.test(tok) || /[+#./]/.test(tok)) {
            counts.set(lt, (counts.get(lt) || 0) + 1);
            if (!display.has(lt)) display.set(lt, tok);
          }
        }
      }
      const ranked = Array.from(counts.entries()).sort((a, b) => {
        if (b[1] !== a[1]) return b[1] - a[1];
        return a[0] < b[0] ? -1 : (a[0] > b[0] ? 1 : 0);
      });
      for (const [lt] of ranked) {
        if (found.length >= limit) break;
        if (isSynonymOfSeen(lt, seen)) continue;
        seen.add(lt);
        found.push(display.get(lt));
      }
    }

    return found.slice(0, limit);
  }

  function analyzeOffline(resume, jd) {
    const resClean = String(resume || "").trim();
    const jdClean = String(jd || "").trim();
    const resLow = resClean.toLowerCase();
    const jdTerms = extractKeywordsOffline(jdClean, 20);
    const matched = [];
    const missing = [];
    for (const tTerm of jdTerms) {
      (matchesWithAliases(tTerm, resClean, resLow) ? matched : missing).push(tTerm);
    }
    const cov = jdTerms.length ? matched.length / jdTerms.length : 0.5;
    const lines = resClean.split(/\r?\n+/).map(x => x.trim()).filter(Boolean);
    const contentLines = lines.filter(l => !isResumeMetadataLine(l));
    const bulletLines = contentLines.filter(l => isBulletLine(l) || l.length > 28);
    const metricHits = contentLines.filter(l => METRIC_RE.test(l)).length;
    const quantRatio = Math.min(1, metricHits / Math.max(3, Math.min(bulletLines.length, 10)));
    const lenBonus = (resClean.length >= 350 && resClean.length <= 6500) ? 1 : 0.55;
    const raw01 = 0.68 * cov + 0.22 * quantRatio + 0.10 * lenBonus;
    const fitScore = Math.round((1 + 4 * Math.max(0, Math.min(1, raw01))) * 10) / 10;
    const atsPct = Math.round(Math.max(12, Math.min(99, raw01 * 100)));
    const level = fitScore >= 4.0 ? "strong" : (fitScore >= 2.8 ? "moderate" : "skip");
    const verdict = verdictForLevel(level, "zh");
    const verdictEn = verdictForLevel(level, "en");
    const weakBullets = lintResumeBullets(resClean);
    const weakVerbCount = weakBullets.filter(item => item.issues.includes("weak_verb")).length;
    const zhAdvice = buildOfflineAdvice(matched, missing, metricHits, weakVerbCount, resClean.length, "zh");
    const enAdvice = buildOfflineAdvice(matched, missing, metricHits, weakVerbCount, resClean.length, "en");
    return {
      fit_score: fitScore,
      ats_pct: atsPct,
      verdict,
      verdict_en: verdictEn,
      verdict_level: level,
      jd_keyword_count: jdTerms.length,
      matched_keywords: matched,
      missing_keywords: missing,
      metric_bullet_count: metricHits,
      weak_bullets: weakBullets,
      suggestions: zhAdvice.suggestions,
      suggestions_en: enAdvice.suggestions,
      interview_questions: zhAdvice.interview,
      interview_questions_en: enAdvice.interview
    };
  }

  const RESULT_TAB_I18N_MAP = {
    all: "resultTabAll",
    diagnose: "resultTabDiagnose",
    star: "resultTabStar",
    cover: "resultTabCover",
    share: "resultTabShare",
    ats: "resultTabAts"
  };

  function normalizeResultTab(tab) {
    const clean = String(tab || "").trim().toLowerCase();
    return RESULT_TABS.includes(clean) ? clean : "all";
  }

  function getAtsPrintCard() {
    if (typeof document === "undefined") return null;
    const previewEl = document.getElementById("atsPreview");
    if (previewEl && previewEl.parentNode) {
      const parent = previewEl.parentNode;
      if (parent.classList && !parent.classList.contains("ats-print-card")) {
        parent.classList.add("ats-print-card");
      }
      return parent;
    }
    const section = document.getElementById("resultSection");
    if (!section || !section.children) return null;
    const children = Array.from(section.children);
    for (let i = children.length - 1; i >= 0; i--) {
      const ch = children[i];
      if (ch.classList && ch.classList.contains("ats-print-card")) return ch;
      if (ch.classList && ch.classList.contains("card") && !ch.classList.contains("no-print")) {
        ch.classList.add("ats-print-card");
        return ch;
      }
    }
    return null;
  }

  function getResultPanelTabKey(child, index, atsCard) {
    if (!child) return null;
    if (index === 0) return "__always__";
    if (child.id === "resultWorkspaceTabs") return "__always__";
    if (child.id === "starStudioCard") return "star";
    if (child.id === "coverLetterCard") return "cover";
    if (child.id === "shareCardStudio") return "share";
    if (child === atsCard || (child.classList && child.classList.contains("ats-print-card"))) return "ats";
    if (child.classList && child.classList.contains("grid-2")) return "diagnose";
    return null;
  }

  function setAnalysisCardsVisible(visible) {
    analysisCardsVisible = Boolean(visible);
    if (typeof document === "undefined") return;
    const section = document.getElementById("resultSection");
    if (!section || !section.children) return;
    const atsCard = getAtsPrintCard();
    const children = Array.from(section.children);
    if (!analysisCardsVisible) {
      children.forEach(child => {
        if (child.classList && child.classList.contains("no-print")) {
          child.hidden = true;
        } else {
          child.hidden = false;
        }
      });
      return;
    }
    const activeTab = normalizeResultTab(currentResultTab);
    children.forEach((child, idx) => {
      const key = getResultPanelTabKey(child, idx, atsCard);
      if (key === "__always__" || activeTab === "all" || key === null) {
        child.hidden = false;
      } else {
        child.hidden = key !== activeTab;
      }
    });
  }

  function applyResultTab(tab, persist) {
    const normalized = normalizeResultTab(tab);
    currentResultTab = normalized;
    if (persist !== false) {
      storageSet(RESULT_TAB_STORAGE_KEY, normalized);
    }
    if (typeof document !== "undefined") {
      getAtsPrintCard();
      document.querySelectorAll("[data-result-tab]").forEach(btn => {
        const isActive = btn.getAttribute("data-result-tab") === normalized;
        btn.setAttribute("aria-selected", String(isActive));
        btn.classList.toggle("btn-primary", isActive);
        btn.classList.toggle("is-active", isActive);
      });
      if (analysisCardsVisible) {
        setAnalysisCardsVisible(true);
      }
    }
    return normalized;
  }

  function mountResultWorkspaceTabs() {
    if (typeof document === "undefined") return null;
    const section = document.getElementById("resultSection");
    if (!section) return null;
    getAtsPrintCard();
    let bar = document.getElementById("resultWorkspaceTabs");
    if (!bar) {
      bar = document.createElement("div");
      bar.id = "resultWorkspaceTabs";
      bar.className = "result-tabs no-print";
      bar.setAttribute("role", "tablist");
      bar.setAttribute("aria-label", t("resultTabsAria"));

      RESULT_TABS.forEach(tabKey => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn result-tab";
        btn.setAttribute("role", "tab");
        btn.setAttribute("data-result-tab", tabKey);
        btn.setAttribute("aria-selected", "false");
        const i18nKey = RESULT_TAB_I18N_MAP[tabKey];
        btn.setAttribute("data-i18n", i18nKey);
        btn.textContent = t(i18nKey);
        btn.addEventListener("click", () => applyResultTab(tabKey, true));
        bar.appendChild(btn);
      });

      const firstChild = section.children && section.children.length > 0 ? section.children[0] : null;
      const afterFirst = firstChild
        ? (firstChild.nextSibling || (section.children.length > 1 ? section.children[1] : null))
        : null;
      if (afterFirst && typeof section.insertBefore === "function") {
        section.insertBefore(bar, afterFirst);
      } else {
        section.appendChild(bar);
      }
    }
    const savedTab = storageGet(RESULT_TAB_STORAGE_KEY, "all");
    applyResultTab(savedTab, false);
    return bar;
  }

  function renderWeakBullets(sUl, weakBullets) {
    const parent = sUl && sUl.parentElement;
    if (!parent) return;
    const existing = document.getElementById("weakBulletsBox");
    if (!Array.isArray(weakBullets) || !weakBullets.length) {
      if (existing) existing.remove();
      return;
    }
    const box = existing || document.createElement("div");
    box.id = "weakBulletsBox";
    box.style.marginTop = "14px";
    box.style.paddingTop = "12px";
    box.style.borderTop = "1px solid var(--border)";
    box.innerHTML = "";

    const heading = document.createElement("div");
    heading.style.fontWeight = "700";
    heading.style.fontSize = "13.5px";
    heading.style.marginBottom = "8px";
    heading.textContent = t("weakBulletsHeading");
    box.appendChild(heading);

    const ul = document.createElement("ul");
    ul.className = "list-clean";
    weakBullets.forEach(item => {
      const li = document.createElement("li");
      li.style.marginBottom = "10px";

      const lineRow = document.createElement("div");
      lineRow.style.display = "flex";
      lineRow.style.flexWrap = "wrap";
      lineRow.style.alignItems = "center";
      lineRow.style.gap = "6px";

      const issues = Array.isArray(item.issues) ? item.issues : [];
      issues.forEach(code => {
        const badge = document.createElement("span");
        badge.className = code === "weak_verb" ? "pill miss" : "pill warn";
        badge.textContent = code === "weak_verb" ? t("issueWeakVerb") : t("issueMissingMetric");
        lineRow.appendChild(badge);
      });

      const lineText = document.createElement("span");
      lineText.style.color = "var(--ink)";
      lineText.style.fontWeight = "600";
      lineText.style.wordBreak = "break-word";
      lineText.textContent = item.line || "";
      lineRow.appendChild(lineText);

      const hintEl = document.createElement("div");
      hintEl.style.fontSize = "12.5px";
      hintEl.style.color = "var(--ink-soft)";
      hintEl.style.marginTop = "3px";
      hintEl.textContent = currentLang === "en"
        ? (item.hint_en || item.hint || "")
        : (item.hint || item.hint_en || "");

      li.appendChild(lineRow);
      li.appendChild(hintEl);
      ul.appendChild(li);
    });
    box.appendChild(ul);
    if (!existing) parent.appendChild(box);
  }

  function buildInterviewFlashcards(analysisResult, lang) {
    const res = analysisResult && typeof analysisResult === "object" ? analysisResult : {};
    const targetLang = lang === "en" ? "en" : (lang === "zh" ? "zh" : (currentLang === "en" ? "en" : "zh"));
    const matched = Array.isArray(res.matched_keywords)
      ? res.matched_keywords.map(k => String(k || "").trim()).filter(Boolean)
      : [];
    const missing = Array.isArray(res.missing_keywords)
      ? res.missing_keywords.map(k => String(k || "").trim()).filter(Boolean)
      : [];
    const existingRaw = targetLang === "en"
      ? (Array.isArray(res.interview_questions_en) ? res.interview_questions_en : [])
      : (Array.isArray(res.interview_questions) ? res.interview_questions : []);
    const existing = existingRaw.map(q => String(q || "").trim()).filter(Boolean);

    const coreTerm = matched[0] || t("interviewFallbackCore", null, targetLang);
    const gapTerm = missing[0] || matched[1] || matched[0] || t("interviewFallbackExec", null, targetLang);
    const metricTerm = matched[0] || missing[0] || t("interviewFallbackMetric", null, targetLang);
    const tradeoffTerm = missing[1] || matched[1] || matched[0] || missing[0] || t("interviewFallbackTradeoff", null, targetLang);
    const collabTerm = matched[2] || missing[2] || matched[0] || missing[0] || t("interviewFallbackCollab", null, targetLang);

    return [
      {
        id: "fc_core_star",
        categoryKey: "behavioral",
        categoryLabel: t("fcCatBehavioral", null, targetLang),
        question: existing[0] || t("interviewQ1", { term: coreTerm }, targetLang),
        starScaffold: {
          s: t("fcCoreS", { term: coreTerm }, targetLang),
          t: t("fcCoreT", { term: coreTerm }, targetLang),
          a: t("fcCoreA", { term: coreTerm }, targetLang),
          r: t("fcCoreR", { term: coreTerm }, targetLang)
        }
      },
      {
        id: "fc_gap_bridge",
        categoryKey: "gap_bridge",
        categoryLabel: t("fcCatGapBridge", null, targetLang),
        question: existing[1] || t("interviewQ2", { term: gapTerm }, targetLang),
        starScaffold: {
          s: t("fcGapS", { term: gapTerm }, targetLang),
          t: t("fcGapT", { term: gapTerm }, targetLang),
          a: t("fcGapA", { term: gapTerm }, targetLang),
          r: t("fcGapR", { term: gapTerm }, targetLang)
        }
      },
      {
        id: "fc_metrics_deepdive",
        categoryKey: "metrics_deepdive",
        categoryLabel: t("fcCatMetrics", null, targetLang),
        question: existing[2] || t("interviewQ3", null, targetLang),
        starScaffold: {
          s: t("fcMetricS", { term: metricTerm }, targetLang),
          t: t("fcMetricT", { term: metricTerm }, targetLang),
          a: t("fcMetricA", { term: metricTerm }, targetLang),
          r: t("fcMetricR", { term: metricTerm }, targetLang)
        }
      },
      {
        id: "fc_scenario_tradeoff",
        categoryKey: "scenario_tradeoff",
        categoryLabel: t("fcCatTradeoff", null, targetLang),
        question: existing[3] || t("interviewQ4", { term: tradeoffTerm }, targetLang),
        starScaffold: {
          s: t("fcTradeoffS", { term: tradeoffTerm }, targetLang),
          t: t("fcTradeoffT", { term: tradeoffTerm }, targetLang),
          a: t("fcTradeoffA", { term: tradeoffTerm }, targetLang),
          r: t("fcTradeoffR", { term: tradeoffTerm }, targetLang)
        }
      },
      {
        id: "fc_cross_collab",
        categoryKey: "cross_collab",
        categoryLabel: t("fcCatCollab", null, targetLang),
        question: existing[4] || t("interviewQ5", { term: collabTerm }, targetLang),
        starScaffold: {
          s: t("fcCollabS", { term: collabTerm }, targetLang),
          t: t("fcCollabT", { term: collabTerm }, targetLang),
          a: t("fcCollabA", { term: collabTerm }, targetLang),
          r: t("fcCollabR", { term: collabTerm }, targetLang)
        }
      }
    ];
  }

  function normalizeInterviewPrepStore(raw) {
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return {};
    const entries = [];
    Object.keys(raw).forEach(rawKey => {
      const jdKey = normalizeJdKey(rawKey);
      if (!jdKey) return;
      const rec = raw[rawKey];
      if (!rec || typeof rec !== "object") return;
      const practicedArr = Array.isArray(rec.practicedIds)
        ? Array.from(new Set(rec.practicedIds.map(id => String(id || "").trim()).filter(Boolean)))
        : [];
      const cleanNotes = {};
      if (rec.notes && typeof rec.notes === "object" && !Array.isArray(rec.notes)) {
        Object.keys(rec.notes).forEach(cardId => {
          const cid = String(cardId || "").trim();
          if (!cid) return;
          const val = String(rec.notes[cardId] || "").slice(0, MAX_INTERVIEW_NOTE_CHARS);
          if (val.trim()) {
            cleanNotes[cid] = val;
          }
        });
      }
      if (!practicedArr.length && !Object.keys(cleanNotes).length) return;
      const updatedAt = Number(rec.updatedAt) || 0;
      entries.push([jdKey, { practicedIds: practicedArr, notes: cleanNotes, updatedAt }]);
    });
    entries.sort((a, b) => (b[1].updatedAt || 0) - (a[1].updatedAt || 0));
    const trimmed = entries.slice(0, MAX_INTERVIEW_PREP_RECORDS);
    const out = {};
    trimmed.forEach(([k, v]) => {
      out[k] = v;
    });
    return out;
  }

  function loadInterviewPrepStore() {
    const rawStr = storageGet(INTERVIEW_PREP_STORAGE_KEY, "");
    if (!rawStr) return {};
    try {
      return normalizeInterviewPrepStore(JSON.parse(rawStr));
    } catch (_) {
      return {};
    }
  }

  function saveInterviewPrepStore(store) {
    const clean = normalizeInterviewPrepStore(store);
    try {
      storageSet(INTERVIEW_PREP_STORAGE_KEY, JSON.stringify(clean));
    } catch (_) {
      // Ignore storage quota or privacy-mode errors
    }
    return clean;
  }

  function getInterviewPrepForJd(jdText) {
    const jdKey = normalizeJdKey(jdText);
    if (!jdKey) return { practicedIds: [], notes: {} };
    const store = loadInterviewPrepStore();
    const rec = store[jdKey];
    if (!rec) return { practicedIds: [], notes: {} };
    return {
      practicedIds: Array.isArray(rec.practicedIds) ? rec.practicedIds.slice() : [],
      notes: rec.notes && typeof rec.notes === "object" ? Object.assign({}, rec.notes) : {}
    };
  }

  function saveInterviewPrepForJd(jdText, practicedIds, notesMap) {
    const jdKey = normalizeJdKey(jdText);
    if (!jdKey) return {};
    const store = loadInterviewPrepStore();
    const practicedArr = practicedIds instanceof Set
      ? Array.from(practicedIds)
      : (Array.isArray(practicedIds) ? practicedIds.slice() : []);
    const cleanNotes = {};
    if (notesMap && typeof notesMap === "object") {
      Object.keys(notesMap).forEach(cardId => {
        const cid = String(cardId || "").trim();
        if (!cid) return;
        const val = String(notesMap[cardId] || "").slice(0, MAX_INTERVIEW_NOTE_CHARS);
        if (val.trim()) {
          cleanNotes[cid] = val;
        }
      });
    }
    if (!practicedArr.length && !Object.keys(cleanNotes).length) {
      delete store[jdKey];
    } else {
      store[jdKey] = {
        practicedIds: Array.from(new Set(practicedArr.map(id => String(id || "").trim()).filter(Boolean))),
        notes: cleanNotes,
        updatedAt: Date.now()
      };
    }
    return saveInterviewPrepStore(store);
  }

  function saveCurrentInterviewPrep() {
    if (!lastAnalysis || !lastAnalysis.jdText) return;
    saveInterviewPrepForJd(lastAnalysis.jdText, interviewPracticedIds, interviewNotesMap);
  }

  function formatFlashcardOutline(card, lang, noteText) {
    const useLang = lang === "en" ? "en" : (lang === "zh" ? "zh" : currentLang);
    const item = card && typeof card === "object" ? card : {};
    const sc = item.starScaffold && typeof item.starScaffold === "object" ? item.starScaffold : {};
    const lines = [
      "[" + (item.categoryLabel || "") + "] " + (item.question || ""),
      t("starLabelS", null, useLang) + ": " + (sc.s || ""),
      t("starLabelT", null, useLang) + ": " + (sc.t || ""),
      t("starLabelA", null, useLang) + ": " + (sc.a || ""),
      t("starLabelR", null, useLang) + ": " + (sc.r || "")
    ];
    const trimmedNote = String(noteText || "").trim();
    if (trimmedNote) {
      lines.push("");
      lines.push(t("fcNotesHeading", null, useLang) + (useLang === "en" ? ":" : "："));
      lines.push(trimmedNote);
    }
    return lines.join("\n");
  }

  function formatInterviewPrepFilename(roleTitle, lang) {
    const useLang = lang === "en" ? "en" : "zh";
    let slug = String(roleTitle || "")
      .trim()
      .replace(/\.\.+/g, "-")
      .replace(/[\\/:*?"<>|\x00-\x1f\x7f]/g, "-")
      .replace(/\s+/g, "-")
      .replace(/-+/g, "-")
      .replace(/^[._-]+|[._-]+$/g, "");
    if (slug.length > 48) {
      slug = slug.slice(0, 48).replace(/[._-]+$/, "");
    }
    if (!slug) {
      slug = useLang === "en" ? "general" : "position";
    }
    return "interview-prep-" + useLang + "-" + slug + ".md";
  }

  function formatInterviewPrepMarkdown(cards, notesMap, opts) {
    const options = opts && typeof opts === "object" ? opts : {};
    const useLang = options.lang === "en" ? "en" : (options.lang === "zh" ? "zh" : currentLang);
    const list = Array.isArray(cards) ? cards : [];
    const notes = notesMap && typeof notesMap === "object" ? notesMap : {};
    const practicedSet = options.practicedIds instanceof Set
      ? options.practicedIds
      : new Set(Array.isArray(options.practicedIds) ? options.practicedIds : []);
    const role = String(options.roleTitle || "").trim() || t("interviewPrepFallbackRole", null, useLang);
    const done = list.filter(c => c && practicedSet.has(c.id)).length;
    const total = list.length;

    const lines = [
      "# " + t("interviewPrepMdTitle", { role }, useLang),
      "",
      "> " + t("interviewProgressBadge", { done, total }, useLang),
      ""
    ];

    list.forEach((card, idx) => {
      if (!card || typeof card !== "object") return;
      const sc = card.starScaffold && typeof card.starScaffold === "object" ? card.starScaffold : {};
      const practicedTag = practicedSet.has(card.id)
        ? " (" + t("btnFlashcardPracticed", null, useLang) + ")"
        : "";
      lines.push("## " + (idx + 1) + ". [" + (card.categoryLabel || "") + "] " + (card.question || "") + practicedTag);
      lines.push("");
      lines.push("- **" + t("starLabelS", null, useLang) + "**: " + (sc.s || ""));
      lines.push("- **" + t("starLabelT", null, useLang) + "**: " + (sc.t || ""));
      lines.push("- **" + t("starLabelA", null, useLang) + "**: " + (sc.a || ""));
      lines.push("- **" + t("starLabelR", null, useLang) + "**: " + (sc.r || ""));
      const trimmedNote = String(notes[card.id] || "").trim();
      if (trimmedNote) {
        lines.push("");
        lines.push("### " + t("fcNotesHeading", null, useLang));
        lines.push("");
        lines.push(trimmedNote);
      }
      lines.push("");
    });

    return lines.join("\n").trim() + "\n";
  }

  function downloadMarkdownFile(mdContent, filename, onSaved) {
    if (typeof Blob === "undefined") return false;
    const blob = new Blob([String(mdContent || "")], { type: "text/markdown;charset=utf-8;" });
    return saveBlobWithNativePicker(
      blob,
      filename,
      "text/markdown",
      "Markdown Document",
      [".md"],
      () => triggerBlobAnchorDownload(blob, filename),
      onSaved
    );
  }

  function flashcardPillClass(categoryKey) {
    if (categoryKey === "behavioral") return "pill ok";
    if (categoryKey === "gap_bridge") return "pill miss";
    if (categoryKey === "metrics_deepdive") return "pill warn";
    return "pill";
  }

  function updateInterviewHeaderControls() {
    const cards = Array.isArray(lastInterviewFlashcards) ? lastInterviewFlashcards : [];
    const total = cards.length || 5;
    const done = cards.length
      ? cards.filter(c => interviewPracticedIds.has(c.id)).length
      : 0;

    const badge = document.getElementById("interviewProgressBadge");
    if (badge) {
      badge.textContent = t("interviewProgressBadge", { done, total });
      badge.className = done >= total && total > 0 ? "pill ok" : (done > 0 ? "pill warn" : "pill");
    }

    const toggleAllBtn = document.getElementById("btnToggleAllFlashcards");
    if (toggleAllBtn) {
      const allExpanded = cards.length > 0 && cards.every(c => interviewExpandedIds.has(c.id));
      toggleAllBtn.textContent = allExpanded ? t("btnCollapseAllFlashcards") : t("btnExpandAllFlashcards");
      toggleAllBtn.setAttribute("aria-expanded", String(allExpanded));
    }
  }

  function renderInterviewFlashcards(res) {
    const cards = buildInterviewFlashcards(res, currentLang);
    lastInterviewFlashcards = cards;
    updateInterviewHeaderControls();

    const iUl = document.getElementById("interviewList");
    if (!iUl) return;
    iUl.innerHTML = "";

    cards.forEach((card, idx) => {
      const isPracticed = interviewPracticedIds.has(card.id);
      const isExpanded = interviewExpandedIds.has(card.id);
      const noteValue = String(interviewNotesMap[card.id] || "");
      const hasNote = Boolean(noteValue.trim());

      const li = document.createElement("li");
      li.style.background = "var(--bg)";
      li.style.border = isPracticed ? "1px solid var(--emerald)" : "1px solid var(--border)";
      li.style.borderRadius = "var(--r-md)";
      li.style.padding = "12px 14px";
      li.style.marginBottom = "0";
      li.style.display = "flex";
      li.style.flexDirection = "column";
      li.style.gap = "8px";
      li.style.minWidth = "0";

      const headRow = document.createElement("div");
      headRow.style.display = "flex";
      headRow.style.alignItems = "center";
      headRow.style.justifyContent = "space-between";
      headRow.style.gap = "6px";
      headRow.style.flexWrap = "wrap";

      const catPill = document.createElement("span");
      catPill.className = flashcardPillClass(card.categoryKey);
      catPill.textContent = card.categoryLabel;
      headRow.appendChild(catPill);

      const statusGroup = document.createElement("div");
      statusGroup.style.display = "flex";
      statusGroup.style.alignItems = "center";
      statusGroup.style.gap = "6px";
      statusGroup.style.flexWrap = "wrap";

      const notePill = document.createElement("span");
      notePill.className = "pill";
      notePill.setAttribute("data-fc-note-badge", card.id);
      notePill.textContent = t("badgeFlashcardHasNotes");
      notePill.hidden = !hasNote;
      statusGroup.appendChild(notePill);

      if (isPracticed) {
        const donePill = document.createElement("span");
        donePill.className = "pill ok";
        donePill.textContent = t("btnFlashcardPracticed");
        statusGroup.appendChild(donePill);
      }
      headRow.appendChild(statusGroup);
      li.appendChild(headRow);

      const qEl = document.createElement("div");
      qEl.style.fontSize = "13.5px";
      qEl.style.fontWeight = "600";
      qEl.style.color = "var(--ink)";
      qEl.style.lineHeight = "1.55";
      qEl.style.wordBreak = "break-word";
      qEl.textContent = (idx + 1) + ". " + card.question;
      li.appendChild(qEl);

      const actionRow = document.createElement("div");
      actionRow.style.display = "flex";
      actionRow.style.gap = "6px";
      actionRow.style.flexWrap = "wrap";
      actionRow.style.alignItems = "center";

      const panelId = "fcPanel_" + card.id;

      const toggleBtn = document.createElement("button");
      toggleBtn.type = "button";
      toggleBtn.className = "btn";
      toggleBtn.style.padding = "5px 10px";
      toggleBtn.style.fontSize = "12.5px";
      toggleBtn.setAttribute("aria-expanded", String(isExpanded));
      toggleBtn.setAttribute("aria-controls", panelId);
      toggleBtn.textContent = isExpanded ? t("btnHideStarScaffold") : t("btnShowStarScaffold");
      toggleBtn.addEventListener("click", () => {
        if (interviewExpandedIds.has(card.id)) {
          interviewExpandedIds.delete(card.id);
        } else {
          interviewExpandedIds.add(card.id);
        }
        renderInterviewFlashcards(res);
      });

      const practiceBtn = document.createElement("button");
      practiceBtn.type = "button";
      practiceBtn.className = isPracticed ? "btn btn-primary" : "btn";
      practiceBtn.style.padding = "5px 10px";
      practiceBtn.style.fontSize = "12.5px";
      practiceBtn.setAttribute("aria-pressed", String(isPracticed));
      practiceBtn.textContent = isPracticed ? t("btnFlashcardPracticed") : t("btnFlashcardMarkPracticed");
      practiceBtn.addEventListener("click", () => {
        if (interviewPracticedIds.has(card.id)) {
          interviewPracticedIds.delete(card.id);
        } else {
          interviewPracticedIds.add(card.id);
        }
        saveCurrentInterviewPrep();
        renderInterviewFlashcards(res);
      });

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "btn";
      copyBtn.style.padding = "5px 10px";
      copyBtn.style.fontSize = "12.5px";
      copyBtn.textContent = t("btnCopyFlashcardOutline");
      copyBtn.addEventListener("click", () => {
        const outline = formatFlashcardOutline(card, currentLang, interviewNotesMap[card.id] || "");
        copyTextToClipboard(outline).then(ok => {
          toast(ok ? t("toastFlashcardCopied") : t("toastFlashcardCopyFail"));
        });
      });

      actionRow.appendChild(toggleBtn);
      actionRow.appendChild(practiceBtn);
      actionRow.appendChild(copyBtn);
      li.appendChild(actionRow);

      const panel = document.createElement("div");
      panel.id = panelId;
      panel.hidden = !isExpanded;
      panel.style.background = "var(--surface)";
      panel.style.border = "1px solid var(--border)";
      panel.style.borderRadius = "10px";
      panel.style.padding = "10px 12px";

      const starRows = [
        [t("starLabelS"), card.starScaffold.s],
        [t("starLabelT"), card.starScaffold.t],
        [t("starLabelA"), card.starScaffold.a],
        [t("starLabelR"), card.starScaffold.r]
      ];
      starRows.forEach((pair, rIdx) => {
        const rowEl = document.createElement("div");
        rowEl.style.fontSize = "12.5px";
        rowEl.style.lineHeight = "1.55";
        rowEl.style.color = "var(--ink-soft)";
        rowEl.style.wordBreak = "break-word";
        if (rIdx > 0) rowEl.style.marginTop = "6px";

        const tag = document.createElement("strong");
        tag.style.color = "var(--emerald)";
        tag.style.marginRight = "6px";
        tag.textContent = pair[0] + "：";
        if (currentLang === "en") tag.textContent = pair[0] + ": ";

        const textNode = document.createElement("span");
        textNode.textContent = pair[1];

        rowEl.appendChild(tag);
        rowEl.appendChild(textNode);
        panel.appendChild(rowEl);
      });

      const noteWrap = document.createElement("div");
      noteWrap.style.marginTop = "10px";
      noteWrap.style.paddingTop = "10px";
      noteWrap.style.borderTop = "1px dashed var(--border)";

      const noteLabel = document.createElement("label");
      noteLabel.style.display = "block";
      noteLabel.style.fontSize = "12px";
      noteLabel.style.fontWeight = "600";
      noteLabel.style.color = "var(--ink-soft)";
      noteLabel.style.marginBottom = "6px";
      const noteInputId = "fcNote_" + card.id;
      noteLabel.setAttribute("for", noteInputId);
      noteLabel.textContent = t("fcNotesHeading");

      const noteArea = document.createElement("textarea");
      noteArea.id = noteInputId;
      noteArea.setAttribute("data-fc-note-id", card.id);
      noteArea.setAttribute("aria-label", t("fcNotesAria", { num: idx + 1 }));
      noteArea.rows = 3;
      noteArea.maxLength = MAX_INTERVIEW_NOTE_CHARS;
      noteArea.placeholder = t("fcNotesPlaceholder");
      noteArea.value = noteValue;
      noteArea.style.width = "100%";
      noteArea.style.maxWidth = "100%";
      noteArea.style.boxSizing = "border-box";
      noteArea.style.minHeight = "72px";
      noteArea.style.padding = "8px 10px";
      noteArea.style.border = "1px solid var(--border)";
      noteArea.style.borderRadius = "8px";
      noteArea.style.background = "var(--bg)";
      noteArea.style.color = "var(--ink)";
      noteArea.style.fontSize = "12.5px";
      noteArea.style.lineHeight = "1.5";
      noteArea.style.fontFamily = "inherit";
      noteArea.style.resize = "vertical";
      noteArea.addEventListener("input", () => {
        const nextVal = String(noteArea.value || "").slice(0, MAX_INTERVIEW_NOTE_CHARS);
        if (noteArea.value !== nextVal) noteArea.value = nextVal;
        if (nextVal.trim()) {
          interviewNotesMap[card.id] = nextVal;
          notePill.hidden = false;
        } else {
          delete interviewNotesMap[card.id];
          notePill.hidden = true;
        }
        saveCurrentInterviewPrep();
      });

      noteWrap.appendChild(noteLabel);
      noteWrap.appendChild(noteArea);
      panel.appendChild(noteWrap);

      li.appendChild(panel);
      iUl.appendChild(li);
    });
  }

  function renderResult(res, resumeText, jdText) {
    lastAnalysis = {
      res,
      resumeText: String(resumeText || "").trim(),
      jdText: String(jdText || "").trim()
    };
    setAnalysisCardsVisible(true);
    document.getElementById("resultSection").hidden = false;
    const numEl = document.getElementById("fitScoreNum");
    numEl.textContent = res.fit_score.toFixed(1) + " / 5";
    numEl.className = "score-num " + (res.verdict_level || "");
    const verdictText = currentLang === "en"
      ? (res.verdict_en || verdictForLevel(res.verdict_level, "en") || res.verdict)
      : (res.verdict || verdictForLevel(res.verdict_level, "zh"));
    document.getElementById("verdictLabel").textContent = verdictText;
    document.getElementById("atsPctLabel").textContent = t("atsPctPrefix") + res.ats_pct + "%";

    const mBox = document.getElementById("matchedKw");
    mBox.innerHTML = "";
    (res.matched_keywords.length ? res.matched_keywords : [t("matchedEmpty")]).forEach(k => {
      const sp = document.createElement("span");
      sp.className = "pill ok";
      sp.textContent = k;
      mBox.appendChild(sp);
    });

    const missBox = document.getElementById("missingKw");
    missBox.innerHTML = "";
    (res.missing_keywords.length ? res.missing_keywords : [t("missingEmpty")]).forEach(k => {
      const sp = document.createElement("span");
      sp.className = res.missing_keywords.length ? "pill miss" : "pill ok";
      sp.textContent = k;
      missBox.appendChild(sp);
    });

    const suggestions = (currentLang === "en" && Array.isArray(res.suggestions_en))
      ? res.suggestions_en
      : res.suggestions;
    const sUl = document.getElementById("suggestionsList");
    sUl.innerHTML = "";
    suggestions.forEach(s => { const li = document.createElement("li"); li.textContent = s; sUl.appendChild(li); });
    renderWeakBullets(sUl, res.weak_bullets);

    const prep = getInterviewPrepForJd(lastAnalysis.jdText);
    interviewPracticedIds = new Set(prep.practicedIds);
    interviewNotesMap = Object.assign({}, prep.notes);
    renderInterviewFlashcards(res);

    const jdKey = normalizeJdKey(lastAnalysis.jdText);
    if (!shareBaseline || shareBaseline.jdKey !== jdKey) {
      shareBaseline = createShareBaseline(lastAnalysis.jdText, res);
    }
    renderShareCardStudio(res, lastAnalysis.jdText);

    renderAtsPreview(document.getElementById("atsPreview"), resumeText);
    renderAtsPreflightBar(resumeText);
  }

  function replaceWeakVerbInLine(line) {
    let text = String(line || "");
    let replaced = false;
    for (const [weak, strong] of WEAK_VERB_MAP_ZH) {
      if (text.includes(weak)) {
        text = text.replace(weak, strong);
        replaced = true;
        break;
      }
    }
    if (!replaced) {
      for (const [re, strong] of WEAK_VERB_MAP_EN) {
        if (re.test(text)) {
          text = text.replace(re, strong);
          replaced = true;
          break;
        }
      }
    }
    return { text, replaced };
  }

  function generateOfflineStarRewrites(resumeText, missingKeywords, lang, weakBullets) {
    const raw = String(resumeText || "").trim();
    if (!raw) return [];
    const targetLang = lang === "en" ? "en" : "zh";
    const missing = Array.isArray(missingKeywords) ? missingKeywords.filter(Boolean) : [];
    const linted = Array.isArray(weakBullets) ? weakBullets : lintResumeBullets(raw);

    const candidates = [];
    const seen = new Set();
    const pushCandidate = line => {
      const trimmed = String(line || "").trim();
      if (!trimmed || seen.has(trimmed)) return;
      seen.add(trimmed);
      candidates.push(trimmed);
    };

    linted.forEach(item => {
      if (!item || !item.line) return;
      const ln = String(item.line).trim();
      if (isResumeMetadataLine(ln)) return;
      pushCandidate(ln);
    });

    const allLines = raw.split(/\r?\n+/).map(x => x.trim()).filter(Boolean);
    if (candidates.length < 3) {
      allLines.forEach(ln => {
        if (candidates.length >= 3) return;
        if (isBulletLine(ln) && !isResumeMetadataLine(ln)) pushCandidate(ln);
      });
    }
    if (candidates.length < 3) {
      allLines.forEach(ln => {
        if (candidates.length >= 3) return;
        if (ln.length > 20 && !isResumeMetadataLine(ln)) pushCandidate(ln);
      });
    }
    if (!candidates.length && allLines.length) {
      allLines.filter(ln => !isResumeMetadataLine(ln)).slice(0, 3).forEach(pushCandidate);
    }

    const picked = candidates.slice(0, 3);
    const sep = targetLang === "en" ? ", " : "、";

    return picked.map((origLine, idx) => {
      const prefixMatch = isBulletLine(origLine) ? BULLET_LINE_RE.exec(origLine) : null;
      const prefix = prefixMatch ? prefixMatch[0] : "";
      const rawBody = prefix ? origLine.slice(prefix.length).trim() : origLine;
      const body = stripInlineMarkdown(rawBody).replace(/\s+/g, " ").trim();

      const verbRes = replaceWeakVerbInLine(body);
      let core = verbRes.text.replace(/[。.;；\s]+$/, "");
      const hasMetric = METRIC_RE.test(core);

      const coreLow = core.toLowerCase();
      const addedKeywords = [];
      if (missing.length) {
        for (let step = 0; step < missing.length && addedKeywords.length < 2; step++) {
          const kw = missing[(idx * 2 + step) % missing.length];
          if (kw && !addedKeywords.includes(kw) && !matchesWithAliases(kw, core, coreLow)) {
            addedKeywords.push(kw);
          }
        }
      }

      const kwText = addedKeywords.join(sep);
      let rewrittenBody = core;

      if (targetLang === "en") {
        if (!hasMetric && kwText) {
          rewrittenBody = core + ", leveraging " + kwText + " to streamline execution and lift core KPIs by [X%] (saving [Y hrs/wk]).";
        } else if (!hasMetric) {
          rewrittenBody = core + ", delivering a [X%] improvement in core efficiency across [Y+] workflows.";
        } else if (kwText) {
          rewrittenBody = core + ", incorporating " + kwText + " to strengthen end-to-end business impact.";
        } else if (!verbRes.replaced) {
          rewrittenBody = core + ", scaling measurable outcomes across cross-functional teams.";
        } else {
          rewrittenBody = core + ".";
        }
      } else {
        if (!hasMetric && kwText) {
          rewrittenBody = core + "，结合「" + kwText + "」优化核心流程，推动关键指标提升 [X%]（或节省 [Y 小时/周]）。";
        } else if (!hasMetric) {
          rewrittenBody = core + "，通过方案落地将核心转化/效率提升 [X%]，覆盖 [Y+] 业务场景。";
        } else if (kwText) {
          rewrittenBody = core + "，并系统融入「" + kwText + "」能力强化端到端业务闭环。";
        } else if (!verbRes.replaced) {
          rewrittenBody = core + "，沉淀可复用方法论并扩大业务影响。";
        } else {
          rewrittenBody = core + "。";
        }
      }

      return {
        original: origLine,
        rewritten: (prefix || "") + rewrittenBody,
        addedKeywords,
        mode: "offline"
      };
    });
  }

  function normalizeChatCompletionsUrl(baseUrl) {
    let cleaned = String(baseUrl || "").trim().replace(/\/+$/, "");
    if (!cleaned) return "";
    if (!/^https?:\/\//i.test(cleaned)) {
      if (/^[a-z][a-z0-9+.-]*:\/\//i.test(cleaned)) return "";
      if (/^[a-z][a-z0-9+.-]*:(?!\d+(?:\/|$))/i.test(cleaned)) return "";
      const isLocal = /^(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:\/|$)/i.test(cleaned);
      cleaned = (isLocal ? "http://" : "https://") + cleaned;
    }
    if (/\/chat\/completions$/i.test(cleaned)) return cleaned;
    return cleaned + "/chat/completions";
  }

  function stripThinkingTags(rawText) {
    return String(rawText || "")
      .replace(/<(?:think|thinking)\b[^>]*>[\s\S]*?<\/(?:think|thinking)>/gi, "")
      .trim();
  }

  function extractByokMessageText(data) {
    const content = data && data.choices && data.choices[0] && data.choices[0].message
      ? data.choices[0].message.content
      : "";
    if (typeof content === "string") return content;
    if (Array.isArray(content)) {
      return content
        .map(part => {
          if (typeof part === "string") return part;
          if (part && typeof part === "object") {
            if (part.type && /^(?:thinking|reasoning)$/i.test(String(part.type))) return "";
            if (typeof part.text === "string") return part.text;
            if (typeof part.content === "string") return part.content;
          }
          return "";
        })
        .filter(Boolean)
        .join("\n");
    }
    return "";
  }

  function parseByokRewriteResponse(rawContent) {
    let text = stripThinkingTags(rawContent);
    if (!text) return [];
    text = text.replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/i, "").trim();

    let parsed = null;
    try {
      parsed = JSON.parse(text);
    } catch (_) {
      const start = text.indexOf("[");
      const end = text.lastIndexOf("]");
      if (start !== -1 && end > start) {
        try {
          parsed = JSON.parse(text.slice(start, end + 1));
        } catch (__) {
          return [];
        }
      } else {
        return [];
      }
    }

    const list = Array.isArray(parsed)
      ? parsed
      : (parsed && Array.isArray(parsed.items)
        ? parsed.items
        : (parsed && Array.isArray(parsed.rewrites) ? parsed.rewrites : []));

    const out = [];
    for (const item of list) {
      if (!item || typeof item !== "object") continue;
      const orig = String(item.original || "").trim();
      const rew = String(item.rewritten || "").trim();
      if (!orig || !rew) continue;
      const kws = Array.isArray(item.addedKeywords)
        ? item.addedKeywords.map(k => String(k || "").trim()).filter(Boolean).slice(0, 4)
        : [];
      out.push({ original: orig, rewritten: rew, addedKeywords: kws, mode: "byok" });
      if (out.length >= 3) break;
    }
    return out;
  }

  async function requestByokStarRewrites(resumeText, jdText, missingKeywords, lang, config) {
    const cfg = config || {};
    const provider = cfg.provider || "deepseek";
    const preset = BYOK_PROVIDERS[provider] || BYOK_PROVIDERS.deepseek;
    const baseUrl = String(cfg.baseUrl || "").trim();
    const model = String(cfg.model || "").trim();
    const apiKey = String(cfg.apiKey || "").trim();

    if ((preset.requiresKey && !apiKey) || !baseUrl || !model) {
      const err = new Error("MISSING_KEY");
      err.code = "MISSING_KEY";
      throw err;
    }

    const endpoint = normalizeChatCompletionsUrl(baseUrl);
    if (!endpoint) {
      const err = new Error("INVALID_BASE_URL");
      err.code = "INVALID_BASE_URL";
      throw err;
    }
    const targetLang = lang === "en" ? "en" : "zh";
    const missingStr = (Array.isArray(missingKeywords) ? missingKeywords.slice(0, 8) : []).join(", ");

    const sysPrompt = targetLang === "en"
      ? "You are an expert ATS resume coach. Rewrite up to 3 weak or unquantified resume bullets into concise STAR bullets that naturally weave in missing JD keywords and include realistic metric placeholders like [X%] if no numbers exist. Return ONLY a strict JSON array of objects: [{\"original\":\"exact original line from resume\",\"rewritten\":\"improved STAR bullet\",\"addedKeywords\":[\"kw1\"]}]."
      : "你是资深 ATS 简历优化顾问。请从简历中挑选最多 3 条弱动词或缺少量化数字的经历要点，改写为简洁有力的中文 STAR 表达，自然融入缺失 JD 关键词，缺少数字时使用 [X%] 等占位提示。仅返回严格合法的 JSON 数组：[{\"original\":\"简历中的原句\",\"rewritten\":\"改写后的 STAR 句子\",\"addedKeywords\":[\"关键词1\"]}]，不要输出额外解释。";

    const userPrompt = (targetLang === "en" ? "Target Missing Keywords: " : "优先融入缺失词：")
      + (missingStr || "N/A")
      + "\n\nJD:\n" + String(jdText || "").slice(0, 1600)
      + "\n\nResume:\n" + String(resumeText || "").slice(0, 2600);

    const headers = { "Content-Type": "application/json" };
    if (apiKey) headers["Authorization"] = "Bearer " + apiKey;

    let controller = null;
    let timer = null;
    if (typeof AbortController !== "undefined") {
      controller = new AbortController();
      timer = setTimeout(() => controller.abort(), 25000);
    }

    try {
      const resp = await fetch(endpoint, {
        method: "POST",
        headers,
        body: JSON.stringify({
          model,
          temperature: 0.4,
          messages: [
            { role: "system", content: sysPrompt },
            { role: "user", content: userPrompt }
          ]
        }),
        signal: controller ? controller.signal : undefined
      });
      if (!resp.ok) {
        throw new Error("HTTP_" + resp.status);
      }
      const data = await resp.json();
      const content = extractByokMessageText(data);
      const items = parseByokRewriteResponse(content);
      if (!items.length) {
        throw new Error("EMPTY_PARSED_RESPONSE");
      }
      return items;
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  function findStarPlaceholders(text) {
    const raw = String(text || "");
    if (!raw) return [];
    const re = /\[[XYNZ](?:[%+]|(?:\s+[^\]]{1,20})|(?:\s*[\u4e00-\u9fff][^\]]{0,19}))?\]/gi;
    const matches = raw.match(re);
    if (!matches) return [];
    const seen = new Set();
    const out = [];
    for (const m of matches) {
      if (!seen.has(m)) {
        seen.add(m);
        out.push(m);
      }
    }
    return out;
  }

  function applyRewriteToResume(resumeText, originalLine, rewrittenLine) {
    const raw = String(resumeText || "");
    const orig = String(originalLine || "").trim();
    const rew = String(rewrittenLine || "").trim();
    if (!rew) return raw;
    if (!raw.trim()) return rew;

    const lines = raw.split(/\r?\n/);
    if (lines.some(ln => ln.trim() === rew) || raw.includes(rew)) {
      return raw;
    }
    if (orig) {
      const exactIdx = lines.findIndex(ln => ln.trim() === orig);
      if (exactIdx !== -1) {
        const leading = /^(\s*)/.exec(lines[exactIdx])[1];
        lines[exactIdx] = leading + rew;
        return lines.join("\n");
      }
      if (raw.includes(orig)) {
        return raw.replace(orig, rew);
      }
    }
    return raw.replace(/\s+$/, "") + "\n" + rew;
  }

  function revertRewriteInResume(resumeText, originalLine, appliedLine) {
    const raw = String(resumeText || "");
    const orig = String(originalLine || "").trim();
    const applied = String(appliedLine || "").trim();
    if (!raw || !applied) return raw;

    const lines = raw.split(/\r?\n/);
    const exactIdx = lines.findIndex(ln => ln.trim() === applied);
    if (exactIdx !== -1) {
      if (orig) {
        const leading = /^(\s*)/.exec(lines[exactIdx])[1];
        lines[exactIdx] = leading + orig;
      } else {
        lines.splice(exactIdx, 1);
      }
      return lines.join("\n");
    }
    if (raw.includes(applied)) {
      return orig ? raw.replace(applied, orig) : raw.replace(applied, "");
    }
    return raw;
  }

  function formatSignedDiff(val, digits) {
    const n = Number(val) || 0;
    const fixed = digits > 0 ? n.toFixed(digits) : String(Math.round(n));
    return n > 0 ? "+" + fixed : fixed;
  }

  function renderScoreDelta() {
    const box = document.getElementById("starScoreDelta");
    if (!box) return;
    if (!lastScoreDelta) {
      box.hidden = true;
      box.textContent = "";
      return;
    }
    const d = lastScoreDelta;
    const scoreDiff = d.afterScore - d.beforeScore;
    const atsDiff = d.afterAts - d.beforeAts;
    box.textContent = t(d.reverted ? "starScoreDeltaRevertText" : "starScoreDeltaText", {
      beforeScore: d.beforeScore.toFixed(1),
      afterScore: d.afterScore.toFixed(1),
      scoreDiff: formatSignedDiff(scoreDiff, 1),
      beforeAts: d.beforeAts,
      afterAts: d.afterAts,
      atsDiff: formatSignedDiff(atsDiff, 0)
    });
    box.style.background = atsDiff >= 0 ? "var(--emerald-soft)" : "var(--amber-soft)";
    box.style.color = atsDiff >= 0 ? "var(--emerald)" : "var(--amber)";
    box.hidden = false;
  }

  function copyTextToClipboard(text) {
    const fallbackCopy = () => {
      try {
        if (typeof document === "undefined" || !document.body || typeof document.createElement !== "function") {
          return false;
        }
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        const ok = typeof document.execCommand === "function" ? document.execCommand("copy") : false;
        document.body.removeChild(ta);
        return Boolean(ok);
      } catch (_) {
        return false;
      }
    };

    if (typeof navigator !== "undefined" && navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        return Promise.resolve(navigator.clipboard.writeText(text))
          .then(() => true)
          .catch(() => fallbackCopy());
      } catch (_) {
        return Promise.resolve(fallbackCopy());
      }
    }
    return Promise.resolve(fallbackCopy());
  }

  function renderStarRewrites(items, mode) {
    lastStarRewrites = Array.isArray(items) ? items : [];
    lastStarMode = mode === "byok" ? "byok" : "offline";

    const badge = document.getElementById("starModeBadge");
    if (badge) {
      if (lastStarRewrites.length && lastStarMode === "byok") {
        badge.textContent = t("starBadgeByok");
        badge.className = "pill ok";
      } else {
        badge.textContent = t("starBadgeOffline");
        badge.className = "pill";
      }
    }

    const listEl = document.getElementById("starRewriteList");
    if (!listEl) return;
    listEl.innerHTML = "";

    if (!lastStarRewrites.length) {
      const p = document.createElement("p");
      p.className = "brand-sub";
      p.style.margin = "2px 0 0";
      p.setAttribute("data-i18n", "starEmptyHint");
      p.textContent = t("starEmptyHint");
      listEl.appendChild(p);
      return;
    }

    lastStarRewrites.forEach(item => {
      const card = document.createElement("div");
      card.style.background = "var(--bg)";
      card.style.border = "1px solid var(--border)";
      card.style.borderRadius = "var(--r-md)";
      card.style.padding = "12px 14px";

      const origHead = document.createElement("div");
      origHead.style.display = "flex";
      origHead.style.alignItems = "center";
      origHead.style.gap = "6px";
      origHead.style.flexWrap = "wrap";
      origHead.style.marginBottom = "4px";
      const origPill = document.createElement("span");
      origPill.className = "pill warn";
      origPill.textContent = t("starOriginalLabel");
      origHead.appendChild(origPill);
      card.appendChild(origHead);

      const origText = document.createElement("div");
      origText.style.fontSize = "13px";
      origText.style.color = "var(--ink-soft)";
      origText.style.marginBottom = "10px";
      origText.style.wordBreak = "break-word";
      origText.textContent = item.original;
      card.appendChild(origText);

      const rewHead = document.createElement("div");
      rewHead.style.display = "flex";
      rewHead.style.alignItems = "center";
      rewHead.style.gap = "6px";
      rewHead.style.flexWrap = "wrap";
      rewHead.style.marginBottom = "4px";
      const rewPill = document.createElement("span");
      rewPill.className = "pill ok";
      rewPill.textContent = t("starRewrittenLabel");
      rewHead.appendChild(rewPill);
      if (Array.isArray(item.addedKeywords) && item.addedKeywords.length) {
        const kwPill = document.createElement("span");
        kwPill.className = "pill";
        kwPill.textContent = t("starAddedKwPrefix") + item.addedKeywords.join(t("termSep"));
        rewHead.appendChild(kwPill);
      }
      const phPill = document.createElement("span");
      phPill.className = "pill warn";
      rewHead.appendChild(phPill);
      card.appendChild(rewHead);

      const refreshPlaceholderBadge = () => {
        const phs = findStarPlaceholders(item.rewritten);
        if (!item.applied && phs.length) {
          phPill.textContent = t("starPlaceholderWarn", { placeholders: phs.join(t("termSep")) });
          phPill.hidden = false;
          phPill.style.display = "";
        } else {
          phPill.textContent = "";
          phPill.hidden = true;
          phPill.style.display = "none";
        }
      };
      refreshPlaceholderBadge();

      const rewInput = document.createElement("textarea");
      rewInput.rows = 3;
      rewInput.value = item.rewritten || "";
      rewInput.disabled = Boolean(item.applied);
      rewInput.setAttribute("aria-label", t("starRewrittenLabel"));
      rewInput.style.width = "100%";
      rewInput.style.boxSizing = "border-box";
      rewInput.style.minHeight = "68px";
      rewInput.style.padding = "8px 10px";
      rewInput.style.fontSize = "13.5px";
      rewInput.style.fontWeight = "600";
      rewInput.style.fontFamily = "inherit";
      rewInput.style.lineHeight = "1.5";
      rewInput.style.color = "var(--ink)";
      rewInput.style.background = "var(--surface)";
      rewInput.style.border = "1px solid var(--border)";
      rewInput.style.borderRadius = "10px";
      rewInput.style.resize = "vertical";
      rewInput.style.marginBottom = "10px";
      rewInput.addEventListener("input", () => {
        item.rewritten = rewInput.value;
        refreshPlaceholderBadge();
      });
      card.appendChild(rewInput);

      const actions = document.createElement("div");
      actions.style.display = "flex";
      actions.style.gap = "8px";
      actions.style.flexWrap = "wrap";

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "btn";
      copyBtn.textContent = t("btnStarCopy");
      copyBtn.addEventListener("click", () => {
        copyTextToClipboard(item.rewritten).then(ok => {
          toast(ok ? t("toastStarCopied") : t("toastStarCopyFail"));
        });
      });

      const undoBtn = document.createElement("button");
      undoBtn.type = "button";
      undoBtn.className = "btn";
      undoBtn.textContent = t("btnStarUndo");
      undoBtn.hidden = !item.applied;
      undoBtn.style.display = item.applied ? "" : "none";

      const applyBtn = document.createElement("button");
      applyBtn.type = "button";
      applyBtn.className = item.applied ? "btn" : "btn btn-primary";
      applyBtn.disabled = Boolean(item.applied);
      applyBtn.textContent = item.applied ? t("btnStarApplied") : t("btnStarApply");
      applyBtn.addEventListener("click", async () => {
        if (item.applied) return;
        const rEl = document.getElementById("resumeInput");
        const jEl = document.getElementById("jdInput");
        if (!rEl || !jEl) return;
        const editedText = String(rewInput.value || item.rewritten || "").trim();
        if (!editedText) return;
        item.rewritten = editedText;
        const curR = rEl.value.trim();
        const curJ = jEl.value.trim();
        const beforeRes = (lastAnalysis && lastAnalysis.res && lastAnalysis.resumeText === curR && lastAnalysis.jdText === curJ)
          ? lastAnalysis.res
          : analyzeOffline(rEl.value, jEl.value);
        const beforeResume = rEl.value;
        const origTrimmed = String(item.original || "").trim();
        const beforeLines = beforeResume.split(/\r?\n/);
        const hadOriginal = Boolean(
          origTrimmed && (beforeLines.some(ln => ln.trim() === origTrimmed) || beforeResume.includes(origTrimmed))
        );
        const updatedResume = applyRewriteToResume(beforeResume, item.original, editedText);
        rEl.value = updatedResume;
        item.applied = true;
        item.appliedText = editedText;
        item.appliedAppended = !hadOriginal;
        rewInput.disabled = true;
        applyBtn.disabled = true;
        applyBtn.className = "btn";
        applyBtn.textContent = t("btnStarApplied");
        undoBtn.hidden = false;
        undoBtn.style.display = "";
        refreshPlaceholderBadge();
        updateCounters();
        const afterRes = await runAnalyzeAndRender(updatedResume, jEl.value.trim(), true);
        if (afterRes) {
          lastScoreDelta = {
            beforeScore: beforeRes.fit_score,
            afterScore: afterRes.fit_score,
            beforeAts: beforeRes.ats_pct,
            afterAts: afterRes.ats_pct,
            reverted: false
          };
          renderScoreDelta();
          toast(document.getElementById("starScoreDelta").textContent);
        }
      });

      undoBtn.addEventListener("click", async () => {
        if (!item.applied) return;
        const rEl = document.getElementById("resumeInput");
        const jEl = document.getElementById("jdInput");
        if (!rEl || !jEl) return;
        const curR = rEl.value.trim();
        const curJ = jEl.value.trim();
        const beforeRes = (lastAnalysis && lastAnalysis.res && lastAnalysis.resumeText === curR && lastAnalysis.jdText === curJ)
          ? lastAnalysis.res
          : analyzeOffline(rEl.value, jEl.value);
        const appliedLine = item.appliedText || item.rewritten;
        const revertTarget = item.appliedAppended ? "" : item.original;
        const revertedResume = revertRewriteInResume(rEl.value, revertTarget, appliedLine);
        rEl.value = revertedResume;
        item.applied = false;
        item.appliedText = "";
        item.appliedAppended = false;
        rewInput.disabled = false;
        applyBtn.disabled = false;
        applyBtn.className = "btn btn-primary";
        applyBtn.textContent = t("btnStarApply");
        undoBtn.hidden = true;
        undoBtn.style.display = "none";
        refreshPlaceholderBadge();
        updateCounters();
        const afterRes = await runAnalyzeAndRender(revertedResume, jEl.value.trim(), true);
        if (afterRes) {
          lastScoreDelta = {
            beforeScore: beforeRes.fit_score,
            afterScore: afterRes.fit_score,
            beforeAts: beforeRes.ats_pct,
            afterAts: afterRes.ats_pct,
            reverted: true
          };
          renderScoreDelta();
        }
        toast(t("toastStarReverted"));
      });

      actions.appendChild(copyBtn);
      actions.appendChild(applyBtn);
      actions.appendChild(undoBtn);
      card.appendChild(actions);
      listEl.appendChild(card);
    });
  }

  function loadByokConfig() {
    const savedProvider = storageGet(BYOK_STORAGE_KEYS.provider, "deepseek");
    const provider = BYOK_PROVIDERS[savedProvider] ? savedProvider : "deepseek";
    const preset = BYOK_PROVIDERS[provider];
    return {
      provider,
      baseUrl: storageGet(BYOK_STORAGE_KEYS.baseUrl, preset.baseUrl),
      model: storageGet(BYOK_STORAGE_KEYS.model, preset.model),
      apiKey: storageGet(BYOK_STORAGE_KEYS.apiKey, "")
    };
  }

  function saveByokConfig(cfg) {
    if (cfg.provider != null) storageSet(BYOK_STORAGE_KEYS.provider, cfg.provider);
    if (cfg.baseUrl != null) storageSet(BYOK_STORAGE_KEYS.baseUrl, cfg.baseUrl);
    if (cfg.model != null) storageSet(BYOK_STORAGE_KEYS.model, cfg.model);
    if (cfg.apiKey != null) storageSet(BYOK_STORAGE_KEYS.apiKey, cfg.apiKey);
  }

  function readByokConfigFromDom() {
    const pEl = document.getElementById("byokProvider");
    const uEl = document.getElementById("byokBaseUrl");
    const mEl = document.getElementById("byokModel");
    const kEl = document.getElementById("byokApiKey");
    if (!pEl || !uEl || !mEl || !kEl) return loadByokConfig();
    return {
      provider: pEl.value || "deepseek",
      baseUrl: uEl.value.trim(),
      model: mEl.value.trim(),
      apiKey: kEl.value.trim()
    };
  }

  function isStaticHostingMode() {
    if (staticApiUnavailable) return true;
    try {
      const loc = typeof location !== "undefined" ? location : null;
      if (!loc) return false;
      const proto = String(loc.protocol || "").toLowerCase();
      const host = String(loc.hostname || "").toLowerCase();
      if (proto === "file:" || host.endsWith(".github.io")) {
        return true;
      }
    } catch (_) {}
    return false;
  }

  async function runAnalyzeAndRender(resumeText, jdText, silentToast) {
    const r = String(resumeText || "").trim();
    const j = String(jdText || "").trim();
    if (!r || !j) {
      if (!silentToast) toast(t("toastNeedBoth"));
      return null;
    }
    if (!isStaticHostingMode() && typeof fetch === "function") {
      try {
        const resp = await fetch("/api/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ resume: r, jd: j })
        });
        if (resp && resp.ok) {
          const data = await resp.json();
          if (data.ok && data.result) {
            renderResult(data.result, r, j);
            if (!silentToast) toast(t("toastAnalyzeDone"));
            return data.result;
          }
        } else if (resp && (resp.status === 404 || resp.status === 405)) {
          staticApiUnavailable = true;
        }
      } catch (_) {}
    }
    const offlineRes = analyzeOffline(r, j);
    renderResult(offlineRes, r, j);
    if (!silentToast) toast(t("toastOfflineDone"));
    return offlineRes;
  }

  function trackerStatusLabel(status, lang) {
    const map = {
      saved: "trackerStatusSaved",
      applied: "trackerStatusApplied",
      interview: "trackerStatusInterview",
      offer: "trackerStatusOffer",
      skipped: "trackerStatusSkipped"
    };
    return t(map[status] || "trackerStatusSaved", null, lang);
  }

  function extractRoleTitleFromJd(jdText) {
    const raw = String(jdText || "").trim();
    if (!raw) return "";
    const lines = raw.split(/\r?\n+/).map(x => x.trim()).filter(ln => ln && !MARKDOWN_HR_RE.test(ln));
    if (!lines.length) return "";
    let first = stripInlineMarkdown(lines[0])
      .replace(/^[#>*•·\-–—\s]+/, "")
      .replace(/^(?:职位名称|岗位名称|招聘岗位|招聘职位|岗位|职位|job\s*title|position|role|title)\s*[:：\-—]\s*/i, "")
      .replace(/\s+/g, " ")
      .trim();
    if (!first && lines.length > 1) {
      first = stripInlineMarkdown(lines[1])
        .replace(/^[#>*•·\-–—\s]+/, "")
        .replace(/\s+/g, " ")
        .trim();
    }
    if (first.length > 80) {
      first = first.slice(0, 79).trim() + "…";
    }
    return first;
  }

  function createTrackerRecord(jdText, analysisResult, status) {
    const res = analysisResult && typeof analysisResult === "object" ? analysisResult : {};
    const normalizedStatus = TRACKER_STATUSES.includes(status) ? status : "saved";
    const fitScore = Math.round((Number(res.fit_score) || 0) * 10) / 10;
    const atsPct = Math.round(Number(res.ats_pct) || 0);
    const verdictLevel = (res.verdict_level === "strong" || res.verdict_level === "moderate" || res.verdict_level === "skip")
      ? res.verdict_level
      : (fitScore >= 4.0 ? "strong" : (fitScore >= 2.8 ? "moderate" : "skip"));
    const missingKeywords = Array.isArray(res.missing_keywords) ? res.missing_keywords.slice(0, 8) : [];
    const missingCount = Array.isArray(res.missing_keywords)
      ? res.missing_keywords.length
      : Math.max(0, parseInt(res.missing_count, 10) || 0);
    const nowIso = new Date().toISOString();
    const roleTitle = extractRoleTitleFromJd(jdText) || t("trackerUntitledRole");
    const safeJdText = typeof jdText === "string" ? jdText.trim().slice(0, 8000) : "";
    return {
      id: "trk_" + Date.now().toString(36) + "_" + Math.random().toString(36).slice(2, 7),
      roleTitle,
      status: normalizedStatus,
      fit_score: fitScore,
      ats_pct: atsPct,
      verdict_level: verdictLevel,
      missing_count: missingCount,
      missing_keywords: missingKeywords,
      jd_text: safeJdText,
      note: "",
      created_at: nowIso,
      updated_at: nowIso
    };
  }

  function escapeCsvCell(val) {
    let str = val == null ? "" : String(val);
    if (/^[=+\-@]/.test(str)) {
      str = "'" + str;
    }
    if (/[",\r\n]/.test(str)) {
      return '"' + str.replace(/"/g, '""') + '"';
    }
    return str;
  }

  function formatTrackerCsv(records, lang) {
    const useLang = lang === "en" ? "en" : (lang === "zh" ? "zh" : currentLang);
    const list = Array.isArray(records) ? records : [];
    const headers = [
      t("csvColRole", null, useLang),
      t("csvColStatus", null, useLang),
      t("csvColFitScore", null, useLang),
      t("csvColAtsPct", null, useLang),
      t("csvColVerdict", null, useLang),
      t("csvColMissingCount", null, useLang),
      t("csvColNote", null, useLang),
      t("csvColCreatedAt", null, useLang)
    ];
    const rows = [headers.map(escapeCsvCell).join(",")];
    list.forEach(item => {
      if (!item || typeof item !== "object") return;
      const row = [
        item.roleTitle || "",
        trackerStatusLabel(item.status, useLang),
        item.fit_score != null ? Number(item.fit_score).toFixed(1) : "0.0",
        item.ats_pct != null ? String(Math.round(Number(item.ats_pct))) : "0",
        verdictForLevel(item.verdict_level, useLang),
        item.missing_count != null ? String(Math.max(0, parseInt(item.missing_count, 10) || 0)) : "0",
        item.note || "",
        item.created_at || ""
      ];
      rows.push(row.map(escapeCsvCell).join(","));
    });
    return "\uFEFF" + rows.join("\r\n");
  }

  function normalizeTrackerItems(raw) {
    if (!Array.isArray(raw)) return [];
    return raw.filter(item => item && typeof item === "object" && item.id).map(item => ({
      id: String(item.id),
      roleTitle: String(item.roleTitle || ""),
      status: TRACKER_STATUSES.includes(item.status) ? item.status : "saved",
      fit_score: Math.round((Number(item.fit_score) || 0) * 10) / 10,
      ats_pct: Math.round(Number(item.ats_pct) || 0),
      verdict_level: (item.verdict_level === "strong" || item.verdict_level === "moderate" || item.verdict_level === "skip")
        ? item.verdict_level
        : "moderate",
      missing_count: Math.max(0, parseInt(item.missing_count, 10) || 0),
      missing_keywords: Array.isArray(item.missing_keywords) ? item.missing_keywords.slice(0, 8) : [],
      jd_text: typeof item.jd_text === "string" ? item.jd_text.trim().slice(0, 8000) : "",
      note: String(item.note || ""),
      created_at: String(item.created_at || ""),
      updated_at: String(item.updated_at || item.created_at || "")
    }));
  }

  function getTrackerStatusCounts(items) {
    const list = normalizeTrackerItems(items);
    const counts = { all: list.length, saved: 0, applied: 0, interview: 0, offer: 0, skipped: 0 };
    list.forEach(item => {
      if (Object.prototype.hasOwnProperty.call(counts, item.status)) {
        counts[item.status] += 1;
      }
    });
    return counts;
  }

  function loadTrackerItems() {
    const raw = storageGet(TRACKER_STORAGE_KEY, "[]");
    try {
      return normalizeTrackerItems(JSON.parse(raw));
    } catch (_) {
      return [];
    }
  }

  function saveTrackerItems(items) {
    const clean = normalizeTrackerItems(items);
    storageSet(TRACKER_STORAGE_KEY, JSON.stringify(clean));
    return clean;
  }

  function upsertTrackerItem(items, record) {
    const list = normalizeTrackerItems(items);
    if (!record || !record.id) return list;
    const filtered = list.filter(it => it.id !== record.id);
    return [record, ...filtered];
  }

  function updateTrackerItem(items, id, patch) {
    const list = normalizeTrackerItems(items);
    const changes = patch && typeof patch === "object" ? patch : {};
    const nowIso = new Date().toISOString();
    return list.map(item => {
      if (item.id !== id) return item;
      const nextStatus = changes.status !== undefined && TRACKER_STATUSES.includes(changes.status)
        ? changes.status
        : item.status;
      const nextNote = changes.note !== undefined ? String(changes.note).slice(0, 200) : item.note;
      return Object.assign({}, item, {
        status: nextStatus,
        note: nextNote,
        updated_at: nowIso
      });
    });
  }

  function deleteTrackerItem(items, id) {
    return normalizeTrackerItems(items).filter(item => item.id !== id);
  }

  function filterTrackerItems(items, filterStatus) {
    const list = normalizeTrackerItems(items);
    if (!filterStatus || filterStatus === "all") return list;
    return list.filter(item => item.status === filterStatus);
  }

  function formatShortTimestamp(isoStr) {
    if (!isoStr) return "";
    const d = new Date(isoStr);
    if (isNaN(d.getTime())) return String(isoStr).slice(0, 16);
    const pad = n => String(n).padStart(2, "0");
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate())
      + " " + pad(d.getHours()) + ":" + pad(d.getMinutes());
  }

  function renderTracker() {
    const listEl = document.getElementById("trackerList");
    if (!listEl) return;
    const allItems = loadTrackerItems();
    const visibleItems = filterTrackerItems(allItems, currentTrackerFilter);

    const badgeEl = document.getElementById("trackerCountBadge");
    if (badgeEl) {
      badgeEl.textContent = t("trackerCountBadge", { n: allItems.length });
    }

    const filterBar = document.getElementById("trackerFilterBar");
    if (filterBar) {
      const counts = getTrackerStatusCounts(allItems);
      filterBar.querySelectorAll("[data-tracker-filter]").forEach(btn => {
        const filterKey = btn.getAttribute("data-tracker-filter") || "all";
        const active = filterKey === currentTrackerFilter;
        btn.className = active ? "btn btn-primary" : "btn";
        btn.setAttribute("aria-pressed", String(active));
        const baseLabel = filterKey === "all" ? t("trackerFilterAll") : trackerStatusLabel(filterKey);
        const countVal = Object.prototype.hasOwnProperty.call(counts, filterKey) ? counts[filterKey] : 0;
        btn.textContent = baseLabel + " (" + countVal + ")";
      });
    }

    listEl.innerHTML = "";
    if (!visibleItems.length) {
      const p = document.createElement("p");
      p.className = "brand-sub";
      p.style.margin = "2px 0 0";
      p.textContent = allItems.length ? t("trackerEmptyFilter") : t("trackerEmptyAll");
      listEl.appendChild(p);
      return;
    }

    visibleItems.forEach(item => {
      const row = document.createElement("div");
      row.style.background = "var(--bg)";
      row.style.border = "1px solid var(--border)";
      row.style.borderRadius = "var(--r-md)";
      row.style.padding = "12px 14px";
      row.style.display = "flex";
      row.style.flexDirection = "column";
      row.style.gap = "10px";

      const topRow = document.createElement("div");
      topRow.style.display = "flex";
      topRow.style.justifyContent = "space-between";
      topRow.style.alignItems = "flex-start";
      topRow.style.gap = "8px";
      topRow.style.flexWrap = "wrap";

      const titleWrap = document.createElement("div");
      titleWrap.style.flex = "1 1 200px";
      titleWrap.style.minWidth = "0";

      const titleEl = document.createElement("div");
      titleEl.style.fontWeight = "700";
      titleEl.style.fontSize = "14.5px";
      titleEl.style.color = "var(--ink)";
      titleEl.style.wordBreak = "break-word";
      titleEl.textContent = item.roleTitle || t("trackerUntitledRole");
      titleWrap.appendChild(titleEl);

      const metaEl = document.createElement("div");
      metaEl.className = "brand-sub";
      metaEl.style.marginTop = "2px";
      metaEl.textContent = formatShortTimestamp(item.created_at) + " · " + verdictForLevel(item.verdict_level);
      titleWrap.appendChild(metaEl);

      const pillsWrap = document.createElement("div");
      pillsWrap.style.display = "flex";
      pillsWrap.style.gap = "6px";
      pillsWrap.style.flexWrap = "wrap";
      pillsWrap.style.alignItems = "center";

      const scorePill = document.createElement("span");
      scorePill.className = item.verdict_level === "strong"
        ? "pill ok"
        : (item.verdict_level === "skip" ? "pill miss" : "pill warn");
      scorePill.textContent = Number(item.fit_score).toFixed(1) + " / 5";
      pillsWrap.appendChild(scorePill);

      const atsPill = document.createElement("span");
      atsPill.className = "pill";
      atsPill.textContent = "ATS " + item.ats_pct + "%";
      pillsWrap.appendChild(atsPill);

      const missPill = document.createElement("span");
      missPill.className = item.missing_count > 0 ? "pill miss" : "pill ok";
      missPill.textContent = t("trackerMissingBadge", { n: item.missing_count });
      pillsWrap.appendChild(missPill);

      topRow.appendChild(titleWrap);
      topRow.appendChild(pillsWrap);
      row.appendChild(topRow);

      if (Array.isArray(item.missing_keywords) && item.missing_keywords.length > 0) {
        const kwRow = document.createElement("div");
        kwRow.style.display = "flex";
        kwRow.style.flexWrap = "wrap";
        kwRow.style.gap = "6px";
        kwRow.style.alignItems = "center";
        const previewKws = item.missing_keywords.slice(0, 5);
        previewKws.forEach(kw => {
          const kwPill = document.createElement("span");
          kwPill.className = "pill miss";
          kwPill.style.fontSize = "12px";
          kwPill.textContent = String(kw);
          kwRow.appendChild(kwPill);
        });
        if (item.missing_keywords.length > 5) {
          const morePill = document.createElement("span");
          morePill.className = "pill";
          morePill.style.fontSize = "12px";
          morePill.textContent = "+" + (item.missing_keywords.length - 5);
          kwRow.appendChild(morePill);
        }
        row.appendChild(kwRow);
      }

      const controls = document.createElement("div");
      controls.style.display = "flex";
      controls.style.gap = "8px";
      controls.style.flexWrap = "wrap";
      controls.style.alignItems = "center";

      const statusSel = document.createElement("select");
      statusSel.setAttribute("aria-label", t("trackerStatusLabel"));
      statusSel.style.padding = "7px 10px";
      statusSel.style.border = "1px solid var(--border)";
      statusSel.style.borderRadius = "10px";
      statusSel.style.background = "var(--surface)";
      statusSel.style.color = "var(--ink)";
      statusSel.style.fontSize = "13px";
      statusSel.style.fontFamily = "inherit";
      statusSel.style.maxWidth = "100%";
      TRACKER_STATUSES.forEach(st => {
        const opt = document.createElement("option");
        opt.value = st;
        opt.textContent = trackerStatusLabel(st);
        if (st === item.status) opt.selected = true;
        statusSel.appendChild(opt);
      });
      statusSel.addEventListener("change", () => {
        const nextStatus = statusSel.value;
        saveTrackerItems(updateTrackerItem(loadTrackerItems(), item.id, { status: nextStatus }));
        renderTracker();
        toast(t("toastTrackerStatusUpdated", { status: trackerStatusLabel(nextStatus) }));
      });

      const noteInput = document.createElement("input");
      noteInput.type = "text";
      noteInput.value = item.note || "";
      noteInput.maxLength = 200;
      noteInput.placeholder = t("trackerNotePlaceholder");
      noteInput.style.flex = "1 1 180px";
      noteInput.style.minWidth = "0";
      noteInput.style.maxWidth = "100%";
      noteInput.style.padding = "7px 10px";
      noteInput.style.border = "1px solid var(--border)";
      noteInput.style.borderRadius = "10px";
      noteInput.style.background = "var(--surface)";
      noteInput.style.color = "var(--ink)";
      noteInput.style.fontSize = "13px";
      noteInput.style.fontFamily = "inherit";
      noteInput.addEventListener("change", () => {
        saveTrackerItems(updateTrackerItem(loadTrackerItems(), item.id, { note: noteInput.value.trim() }));
      });

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn";
      delBtn.style.color = "var(--coral)";
      delBtn.textContent = t("btnTrackerDelete");
      delBtn.addEventListener("click", () => {
        saveTrackerItems(deleteTrackerItem(loadTrackerItems(), item.id));
        renderTracker();
        toast(t("toastTrackerDeleted"));
      });

      controls.appendChild(statusSel);
      controls.appendChild(noteInput);
      if (item.jd_text) {
        const reloadBtn = document.createElement("button");
        reloadBtn.type = "button";
        reloadBtn.className = "btn";
        reloadBtn.textContent = t("btnTrackerReload");
        reloadBtn.addEventListener("click", async () => {
          const jEl = document.getElementById("jdInput");
          const rEl = document.getElementById("resumeInput");
          if (jEl) {
            jEl.value = item.jd_text;
          }
          updateCounters();
          const roleName = item.roleTitle || t("trackerUntitledRole");
          if (rEl && rEl.value.trim()) {
            await runAnalyzeAndRender(rEl.value, item.jd_text, true);
            const resultSec = document.getElementById("resultSection");
            if (resultSec && typeof resultSec.scrollIntoView === "function") {
              resultSec.scrollIntoView({ behavior: "smooth", block: "start" });
            }
            toast(t("toastTrackerReloaded", { role: roleName }));
          } else {
            toast(t("toastTrackerReloadNeedResume", { role: roleName }));
          }
        });
        controls.appendChild(reloadBtn);
      }
      controls.appendChild(delBtn);
      row.appendChild(controls);
      listEl.appendChild(row);
    });
  }

  function triggerBlobAnchorDownload(blob, filename) {
    if (typeof URL === "undefined" || !URL.createObjectURL || typeof document === "undefined") return false;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    return true;
  }

  function saveBlobWithNativePicker(blob, filename, mimeType, description, extensions, fallbackSyncFn, onSaved) {
    const runFallback = () => {
      const ok = typeof fallbackSyncFn === "function" ? fallbackSyncFn() : false;
      if (ok !== false && typeof onSaved === "function") onSaved();
      return ok;
    };
    const picker = typeof window !== "undefined" && window && typeof window.showSaveFilePicker === "function"
      ? window.showSaveFilePicker
      : null;
    if (!picker) {
      return runFallback();
    }
    const cleanMime = String(mimeType || "application/octet-stream").split(";")[0].trim() || "application/octet-stream";
    const acceptMap = {};
    acceptMap[cleanMime] = Array.isArray(extensions) ? extensions : [];
    const opts = {
      suggestedName: filename,
      types: [{ description: description || "File", accept: acceptMap }]
    };
    return Promise.resolve()
      .then(() => picker.call(window, opts))
      .then(handle => handle.createWritable().then(writable =>
        Promise.resolve()
          .then(() => writable.write(blob))
          .then(() => writable.close())
      ))
      .then(() => {
        if (typeof onSaved === "function") onSaved();
        return "saved";
      })
      .catch(err => {
        if (err && err.name === "AbortError") {
          toast(t("toastSaveCancelled"));
          return "cancelled";
        }
        runFallback();
        return "fallback";
      });
  }

  function downloadCsvFile(csvContent, filename, onSaved) {
    if (typeof Blob === "undefined") return false;
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    return saveBlobWithNativePicker(
      blob,
      filename,
      "text/csv",
      "CSV Spreadsheet",
      [".csv"],
      () => triggerBlobAnchorDownload(blob, filename),
      onSaved
    );
  }

  function downloadTextFile(textContent, filename, onSaved) {
    if (typeof Blob === "undefined") return false;
    const blob = new Blob([String(textContent || "")], { type: "text/plain;charset=utf-8;" });
    return saveBlobWithNativePicker(
      blob,
      filename,
      "text/plain",
      "Text Document",
      [".txt"],
      () => triggerBlobAnchorDownload(blob, filename),
      onSaved
    );
  }

  function downloadJsonFile(jsonContent, filename, onSaved) {
    if (typeof Blob === "undefined") return false;
    const blob = new Blob([String(jsonContent || "")], { type: "application/json;charset=utf-8;" });
    return saveBlobWithNativePicker(
      blob,
      filename,
      "application/json",
      "JSON Backup",
      [".json"],
      () => triggerBlobAnchorDownload(blob, filename),
      onSaved
    );
  }

  function getUtf8ByteLength(text) {
    const str = String(text || "");
    if (typeof Buffer !== "undefined" && typeof Buffer.byteLength === "function") {
      return Buffer.byteLength(str, "utf8");
    }
    if (typeof TextEncoder !== "undefined") {
      return new TextEncoder().encode(str).length;
    }
    if (typeof Blob !== "undefined") {
      return new Blob([str]).size;
    }
    return str.length;
  }

  function buildLocalBackupPayload(stateOverride) {
    const override = stateOverride && typeof stateOverride === "object" ? stateOverride : null;
    const rawLang = override && override.prefs && override.prefs.lang !== undefined
      ? override.prefs.lang
      : storageGet(LANG_STORAGE_KEY, currentLang || "zh");
    const resolvedLang = rawLang === "en" ? "en" : "zh";
    const rawPreset = override && override.prefs && override.prefs.ats_preset !== undefined
      ? override.prefs.ats_preset
      : storageGet(ATS_PRESET_STORAGE_KEY, currentAtsPreset || "classic");
    const resolvedPreset = normalizeAtsPreset(rawPreset);

    let resumeDraft = "";
    let jdDraft = "";
    if (override && override.drafts && typeof override.drafts === "object") {
      resumeDraft = typeof override.drafts.resume === "string" ? override.drafts.resume : "";
      jdDraft = typeof override.drafts.jd === "string" ? override.drafts.jd : "";
    } else {
      const rEl = typeof document !== "undefined" ? document.getElementById("resumeInput") : null;
      const jEl = typeof document !== "undefined" ? document.getElementById("jdInput") : null;
      resumeDraft = rEl && typeof rEl.value === "string" ? rEl.value : storageGet("offerforge_draft_resume", "");
      jdDraft = jEl && typeof jEl.value === "string" ? jEl.value : storageGet("offerforge_draft_jd", "");
    }

    const versions = override && Array.isArray(override.resume_versions)
      ? normalizeResumeVersions(override.resume_versions)
      : loadResumeVersions();
    const trackerItems = override && Array.isArray(override.tracker_items)
      ? normalizeTrackerItems(override.tracker_items)
      : loadTrackerItems();

    return {
      app: "offerforge",
      schema_version: LOCAL_BACKUP_SCHEMA_VERSION,
      exported_at: new Date().toISOString(),
      prefs: {
        lang: resolvedLang,
        ats_preset: resolvedPreset
      },
      drafts: {
        resume: String(resumeDraft || ""),
        jd: String(jdDraft || "")
      },
      resume_versions: versions,
      tracker_items: trackerItems
    };
  }

  function parseAndValidateBackupJson(rawText) {
    if (typeof rawText !== "string" || !rawText.trim()) {
      return { ok: false, error: "empty", payload: null };
    }
    if (getUtf8ByteLength(rawText) > MAX_BACKUP_FILE_BYTES) {
      return { ok: false, error: "too_large", payload: null };
    }
    let parsed;
    try {
      parsed = JSON.parse(rawText);
    } catch (_) {
      return { ok: false, error: "invalid_json", payload: null };
    }
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return { ok: false, error: "invalid_structure", payload: null };
    }
    if (parsed.app !== undefined && parsed.app !== "offerforge") {
      return { ok: false, error: "invalid_structure", payload: null };
    }
    if (parsed.resume_versions !== undefined && !Array.isArray(parsed.resume_versions)) {
      return { ok: false, error: "invalid_structure", payload: null };
    }
    if (parsed.tracker_items !== undefined && !Array.isArray(parsed.tracker_items)) {
      return { ok: false, error: "invalid_structure", payload: null };
    }
    if (parsed.drafts !== undefined && (!parsed.drafts || typeof parsed.drafts !== "object" || Array.isArray(parsed.drafts))) {
      return { ok: false, error: "invalid_structure", payload: null };
    }
    if (parsed.prefs !== undefined && (!parsed.prefs || typeof parsed.prefs !== "object" || Array.isArray(parsed.prefs))) {
      return { ok: false, error: "invalid_structure", payload: null };
    }

    const hasRecognizedField =
      Array.isArray(parsed.resume_versions) ||
      Array.isArray(parsed.tracker_items) ||
      (parsed.drafts && typeof parsed.drafts === "object") ||
      (parsed.prefs && typeof parsed.prefs === "object");
    if (!hasRecognizedField) {
      return { ok: false, error: "invalid_structure", payload: null };
    }

    const rawTracker = Array.isArray(parsed.tracker_items)
      ? parsed.tracker_items.map((item, idx) => {
          if (!item || typeof item !== "object") return item;
          if (item.id) return item;
          const fallbackId = "trk_imp_" + idx + "_" + String(item.created_at || "").replace(/[^a-zA-Z0-9]/g, "").slice(0, 12);
          return Object.assign({}, item, { id: fallbackId });
        })
      : [];

    const payload = {
      app: "offerforge",
      schema_version: Number(parsed.schema_version) || LOCAL_BACKUP_SCHEMA_VERSION,
      exported_at: typeof parsed.exported_at === "string" ? parsed.exported_at : "",
      prefs: {
        lang: parsed.prefs && parsed.prefs.lang === "en" ? "en" : (parsed.prefs && parsed.prefs.lang === "zh" ? "zh" : ""),
        ats_preset: parsed.prefs && parsed.prefs.ats_preset ? normalizeAtsPreset(parsed.prefs.ats_preset) : ""
      },
      drafts: {
        resume: parsed.drafts && typeof parsed.drafts.resume === "string" ? parsed.drafts.resume : "",
        jd: parsed.drafts && typeof parsed.drafts.jd === "string" ? parsed.drafts.jd : ""
      },
      resume_versions: normalizeResumeVersions(parsed.resume_versions || []),
      tracker_items: normalizeTrackerItems(rawTracker)
    };
    return { ok: true, error: "", payload };
  }

  function parseIsoTimestampMs(isoStr) {
    if (!isoStr || typeof isoStr !== "string") return 0;
    const ms = Date.parse(isoStr);
    return Number.isFinite(ms) ? ms : 0;
  }

  function mergeLocalBackupData(currentState, backupPayload) {
    const cur = currentState && typeof currentState === "object" ? currentState : {};
    const inc = backupPayload && typeof backupPayload === "object" ? backupPayload : {};

    // 1. Merge resume_versions by case-insensitive name, keeping newer updated_at, capped at MAX_RESUME_VERSIONS
    const curVersions = normalizeResumeVersions(cur.resume_versions || []);
    const incVersions = normalizeResumeVersions(inc.resume_versions || []);
    const versionMap = new Map();
    curVersions.forEach((v, idx) => {
      versionMap.set(v.name.toLowerCase(), { item: v, order: idx });
    });
    let addedVersions = 0;
    incVersions.forEach((v, idx) => {
      const key = v.name.toLowerCase();
      if (!versionMap.has(key)) {
        versionMap.set(key, { item: v, order: curVersions.length + idx });
        addedVersions += 1;
      } else {
        const existing = versionMap.get(key);
        if (parseIsoTimestampMs(v.updated_at) > parseIsoTimestampMs(existing.item.updated_at)) {
          versionMap.set(key, { item: v, order: existing.order });
        }
      }
    });
    const mergedVersions = Array.from(versionMap.values())
      .sort((a, b) => {
        const diff = parseIsoTimestampMs(b.item.updated_at) - parseIsoTimestampMs(a.item.updated_at);
        return diff !== 0 ? diff : a.order - b.order;
      })
      .map(entry => entry.item)
      .slice(0, MAX_RESUME_VERSIONS);

    // 2. Merge tracker_items by id, or by roleTitle + created_at when id differs
    const curTracker = normalizeTrackerItems(cur.tracker_items || []);
    const incTrackerRaw = Array.isArray(inc.tracker_items)
      ? inc.tracker_items.map((item, idx) => {
          if (!item || typeof item !== "object") return item;
          if (item.id) return item;
          return Object.assign({}, item, { id: "trk_mrg_" + idx });
        })
      : [];
    const incTracker = normalizeTrackerItems(incTrackerRaw);

    const mergedTrackerList = curTracker.slice();
    const idIndex = new Map();
    const roleTimeIndex = new Map();
    const makeRoleTimeKey = item => {
      const role = String(item.roleTitle || "").trim().toLowerCase();
      const created = String(item.created_at || "").trim();
      return role && created ? (role + "||" + created) : "";
    };
    mergedTrackerList.forEach((item, idx) => {
      idIndex.set(item.id, idx);
      const rtKey = makeRoleTimeKey(item);
      if (rtKey) roleTimeIndex.set(rtKey, idx);
    });

    let addedTracker = 0;
    incTracker.forEach(item => {
      let existingIdx = idIndex.has(item.id) ? idIndex.get(item.id) : -1;
      const rtKey = makeRoleTimeKey(item);
      if (existingIdx < 0 && rtKey && roleTimeIndex.has(rtKey)) {
        existingIdx = roleTimeIndex.get(rtKey);
      }
      if (existingIdx < 0) {
        const nextIdx = mergedTrackerList.length;
        mergedTrackerList.push(item);
        idIndex.set(item.id, nextIdx);
        if (rtKey) roleTimeIndex.set(rtKey, nextIdx);
        addedTracker += 1;
      } else {
        const existing = mergedTrackerList[existingIdx];
        const incTs = parseIsoTimestampMs(item.updated_at || item.created_at);
        const curTs = parseIsoTimestampMs(existing.updated_at || existing.created_at);
        if (incTs > curTs) {
          mergedTrackerList[existingIdx] = Object.assign({}, item, { id: existing.id });
        }
      }
    });
    const mergedTracker = normalizeTrackerItems(mergedTrackerList);

    // 3. Backfill drafts only when current draft is empty
    const curResume = cur.drafts && typeof cur.drafts.resume === "string" ? cur.drafts.resume : "";
    const curJd = cur.drafts && typeof cur.drafts.jd === "string" ? cur.drafts.jd : "";
    const incResume = inc.drafts && typeof inc.drafts.resume === "string" ? inc.drafts.resume : "";
    const incJd = inc.drafts && typeof inc.drafts.jd === "string" ? inc.drafts.jd : "";

    let restoredDrafts = 0;
    let mergedResume = curResume;
    let mergedJd = curJd;
    if (!curResume.trim() && incResume.trim()) {
      mergedResume = incResume;
      restoredDrafts += 1;
    }
    if (!curJd.trim() && incJd.trim()) {
      mergedJd = incJd;
      restoredDrafts += 1;
    }

    const mergedPrefs = {
      lang: (cur.prefs && cur.prefs.lang) || (inc.prefs && inc.prefs.lang) || "zh",
      ats_preset: normalizeAtsPreset((cur.prefs && cur.prefs.ats_preset) || (inc.prefs && inc.prefs.ats_preset) || "classic")
    };

    return {
      prefs: mergedPrefs,
      drafts: {
        resume: mergedResume,
        jd: mergedJd
      },
      resume_versions: mergedVersions,
      tracker_items: mergedTracker,
      addedVersions,
      addedTracker,
      restoredDrafts,
      stats: {
        addedVersions,
        addedTracker,
        restoredDrafts
      }
    };
  }

  function extractCandidateName(resumeText) {
    const raw = String(resumeText || "").trim();
    if (!raw) return "";
    const lines = raw.split(/\r?\n+/).map(x => x.trim()).filter(ln => ln && !MARKDOWN_HR_RE.test(ln));
    if (!lines.length) return "";
    let first = lines[0].replace(/^[#>\s]+/, "").trim();
    if (!first || isBulletLine(first)) return "";
    first = stripInlineMarkdown(first).replace(/^[*_\s]+|[*_\s]+$/g, "").trim();
    if (!first) return "";
    first = first.replace(/^(?:姓名|候选人|name)\s*[:：\-—]\s*/i, "").trim();
    const parts = first.split(/\s*(?:\||｜|—|–| - |\/)\s*/);
    const candidate = (parts[0] || "").replace(/^[*_\s]+|[*_\s]+$/g, "").trim();
    if (!candidate || candidate.length > 32) return "";
    if (/@|https?:|github\.com|linkedin\.com|\d{3,}/i.test(candidate)) return "";
    if (/^(?:核心经历|工作经历|项目经历|教育背景|个人简介|个人总结|技能清单|experience|work experience|summary|profile|education|skills|projects|resume|cv)$/i.test(candidate)) {
      return "";
    }
    if (/(?:产品经理|工程师|总监|经理|负责人|设计师|分析师|架构师|顾问|科学家|实习生|开发|运营)/.test(candidate)) {
      return "";
    }
    if (/^[A-Za-z\s.'-]+$/.test(candidate)) {
      const words = candidate.split(/\s+/).filter(Boolean);
      if (words.length > 4) return "";
      if (/\b(?:engineer|manager|developer|designer|analyst|director|specialist|consultant|years|experience|senior|junior|staff|principal|lead|product|software|frontend|backend|fullstack)\b/i.test(candidate)) {
        return "";
      }
    }
    return candidate;
  }

  function extractCoverLetterHighlights(resumeText, maxCount) {
    const limit = maxCount || 2;
    const raw = String(resumeText || "").trim();
    if (!raw) return [];
    const lines = raw.split(/\r?\n+/).map(x => x.trim()).filter(Boolean);
    const cleanLine = ln => {
      const s = String(ln || "").trim();
      const stripped = isBulletLine(s) ? s.replace(BULLET_LINE_RE, "") : s;
      return stripInlineMarkdown(stripped).replace(/\s+/g, " ").trim();
    };
    const isContentLine = (ln, idx) => {
      if (!ln) return false;
      if (isResumeMetadataLine(ln)) return false;
      const bullet = isBulletLine(ln);
      if (idx === 0 && !bullet && (ln.includes("|") || ln.includes("｜") || ln.length <= 24)) return false;
      const body = cleanLine(ln);
      return body.length >= 10;
    };

    const quantified = [];
    const fallback = [];
    const seen = new Set();

    lines.forEach((ln, idx) => {
      if (!isContentLine(ln, idx)) return;
      const body = cleanLine(ln);
      if (!body || seen.has(body)) return;
      seen.add(body);
      if (METRIC_RE.test(body)) {
        quantified.push(body);
      } else if (isBulletLine(ln) || body.length >= 18) {
        fallback.push(body);
      }
    });

    if (quantified.length >= limit) return quantified.slice(0, limit);
    return quantified.concat(fallback).slice(0, limit);
  }

  function generateOfflineCoverLetter(resumeText, jdText, analysisResult, opts) {
    const resClean = String(resumeText || "").trim();
    const jdClean = String(jdText || "").trim();
    if (!resClean || !jdClean) return "";

    const options = opts && typeof opts === "object" ? opts : {};
    const targetLang = options.lang === "en" ? "en" : (options.lang === "zh" ? "zh" : (currentLang === "en" ? "en" : "zh"));
    const tone = COVER_LETTER_TONES.includes(options.tone) ? options.tone : "professional";
    const analysis = (analysisResult && typeof analysisResult === "object" && Array.isArray(analysisResult.matched_keywords))
      ? analysisResult
      : analyzeOffline(resClean, jdClean);

    const roleTitle = extractRoleTitleFromJd(jdClean) || t("coverLetterFallbackRole", null, targetLang);
    const senderName = extractCandidateName(resClean) || t("coverLetterFallbackSender", null, targetLang);
    const matched = (Array.isArray(analysis.matched_keywords) ? analysis.matched_keywords : [])
      .map(k => String(k || "").trim())
      .filter(Boolean)
      .slice(0, 5);
    const kwText = matched.length
      ? matched.join(t("termSep", null, targetLang))
      : t("coverLetterFallbackSkills", null, targetLang);
    const highlights = extractCoverLetterHighlights(resClean, 2);

    if (targetLang === "en") {
      const proofLines = highlights.length
        ? highlights.map(h => (tone === "concise" ? "- " : "• ") + h).join("\n")
        : (tone === "concise"
          ? "- Delivered cross-functional initiatives on schedule with measurable business impact."
          : "• Consistently partnered across functions to scope priorities, ship high-impact deliverables, and iterate on measurable outcomes.");

      if (tone === "concise") {
        return [
          "Hello Hiring Team,",
          "",
          "I am excited to apply for the " + roleTitle + " role. I bring hands-on execution across " + kwText + " and a strong focus on measurable outcomes.",
          "",
          "Key highlights:",
          proofLines,
          "",
          "My resume is attached, and I would love to connect this week to discuss how I can contribute right away.",
          "",
          "Best regards,",
          senderName
        ].join("\n");
      }

      if (tone === "cold_email") {
        return [
          "Subject: " + roleTitle + " — " + kwText + " Background (" + senderName + ")",
          "",
          "Hi there,",
          "",
          "I noticed your opening for " + roleTitle + " and wanted to reach out directly. My background spans " + kwText + ", with a track record of shipping verifiable results:",
          proofLines,
          "",
          "Would you be open to a brief 10–15 minute chat this week to explore how I could help the team? Thank you for your time!",
          "",
          "Best,",
          senderName
        ].join("\n");
      }

      return [
        "Dear Hiring Team,",
        "",
        "I am writing to express my strong interest in the " + roleTitle + " position. My hands-on experience in " + kwText + " aligns closely with the core priorities in your job description, and I am eager to bring measurable impact to your team.",
        "",
        "Selected highlights from my recent work include:",
        proofLines,
        "",
        "I would welcome the opportunity to discuss how my background and execution rigor can support your roadmap for the " + roleTitle + " role. Thank you for your time and consideration.",
        "",
        "Sincerely,",
        senderName
      ].join("\n");
    }

    const zhProofLines = highlights.length
      ? highlights.map(h => (tone === "concise" ? "- " : "• ") + h).join("\n")
      : (tone === "concise"
        ? "- 以业务结果为导向推进核心项目落地，在跨部门协作中保障关键里程碑如期交付。"
        : "• 在过往项目中始终以业务结果为导向，擅长在跨部门协作中拆解目标、推进方案落地并持续复盘优化。");

    if (tone === "concise") {
      return [
        "您好：",
        "",
        "我对贵司「" + roleTitle + "」岗位非常感兴趣。我的核心优势集中在 " + kwText + "，能够快速承接团队重点业务目标。",
        "",
        "关键量化成果：",
        zhProofLines,
        "",
        "随信附上简历，期待本周内与您约一个简短面试，进一步交流岗位匹配度。",
        "",
        "祝好，",
        senderName
      ].join("\n");
    }

    if (tone === "cold_email") {
      return [
        "主题：自荐申请「" + roleTitle + "」｜" + kwText + " 实战背景 — " + senderName,
        "",
        "您好，",
        "",
        "冒昧打扰！关注到贵司正在推进「" + roleTitle + "」相关业务，我长期深耕 " + kwText + "，希望毛遂自荐：",
        zhProofLines,
        "",
        "如果您方便，非常期待占用您 10–15 分钟简短沟通，分享我对岗位的思考与过往实战案例。感谢抽空阅读！",
        "",
        senderName
      ].join("\n");
    }

    return [
      "尊敬的招聘团队：",
      "",
      "您好！看到贵司正在招聘「" + roleTitle + "」，我非常期待能够申请该岗位。结合过往实战经历，我在 " + kwText + " 等核心方向积累了扎实的一线落地能力，与岗位要求高度契合。",
      "",
      "过往代表性成果包括：",
      zhProofLines,
      "",
      "我相信这些经过业务验证的方法论与交付经验，能够帮助团队快速创造可衡量的价值。期待有机会进一步沟通交流，探讨我如何为「" + roleTitle + "」贡献力量。",
      "",
      "此致",
      "敬礼！",
      senderName
    ].join("\n");
  }

  async function requestByokCoverLetter(resumeText, jdText, analysisResult, lang, tone, config) {
    const cfg = config || loadByokConfig();
    const provider = cfg.provider || "deepseek";
    const preset = BYOK_PROVIDERS[provider] || BYOK_PROVIDERS.deepseek;
    const baseUrl = String(cfg.baseUrl || "").trim();
    const model = String(cfg.model || "").trim();
    const apiKey = String(cfg.apiKey || "").trim();

    if ((preset.requiresKey && !apiKey) || !baseUrl || !model) {
      const err = new Error("MISSING_KEY");
      err.code = "MISSING_KEY";
      throw err;
    }

    const endpoint = normalizeChatCompletionsUrl(baseUrl);
    if (!endpoint) {
      const err = new Error("INVALID_BASE_URL");
      err.code = "INVALID_BASE_URL";
      throw err;
    }
    const targetLang = lang === "en" ? "en" : "zh";
    const safeTone = COVER_LETTER_TONES.includes(tone) ? tone : "professional";
    const roleTitle = extractRoleTitleFromJd(jdText) || t("coverLetterFallbackRole", null, targetLang);
    const matched = (analysisResult && Array.isArray(analysisResult.matched_keywords))
      ? analysisResult.matched_keywords.slice(0, 6).join(", ")
      : "";

    const toneDescEn = safeTone === "concise"
      ? "concise and punchy (under 180 words)"
      : (safeTone === "cold_email"
        ? "direct cold outreach email with a crisp Subject line and low-friction 15-minute chat CTA"
        : "polished, formal, and persuasive");
    const toneDescZh = safeTone === "concise"
      ? "精炼直达（控制在 250 字以内，直奔亮点）"
      : (safeTone === "cold_email"
        ? "直邮自荐信（包含简洁有力的「主题：」行、量化背书与 10-15 分钟沟通邀约）"
        : "专业正式、结构完整且有说服力");

    const sysPrompt = targetLang === "en"
      ? "You are an expert career coach. Write a tailored plain-text cover letter in English with a " + toneDescEn + " tone. Naturally weave in the candidate's real quantified achievements and matched keywords from the JD. Never invent fake numbers or placeholders. Output ONLY the final plain-text letter without markdown fences."
      : "你是资深求职顾问。请撰写一封针对目标岗位 JD 的中文纯文本求职信，语气要求：" + toneDescZh + "。自然融入简历中的真实量化成果与 JD 命中关键词，严禁编造虚假数字或保留占位符。仅输出最终求职信正文，不要加 Markdown 代码块。";

    const userPrompt = (targetLang === "en" ? "Target Role: " : "目标岗位：") + roleTitle
      + "\n" + (targetLang === "en" ? "Matched Keywords: " : "已命中核心词：") + (matched || "N/A")
      + "\n\nJD:\n" + String(jdText || "").slice(0, 1600)
      + "\n\nResume:\n" + String(resumeText || "").slice(0, 2600);

    const headers = { "Content-Type": "application/json" };
    if (apiKey) headers["Authorization"] = "Bearer " + apiKey;

    let controller = null;
    let timer = null;
    if (typeof AbortController !== "undefined") {
      controller = new AbortController();
      timer = setTimeout(() => controller.abort(), 25000);
    }

    try {
      const resp = await fetch(endpoint, {
        method: "POST",
        headers,
        body: JSON.stringify({
          model,
          temperature: 0.5,
          messages: [
            { role: "system", content: sysPrompt },
            { role: "user", content: userPrompt }
          ]
        }),
        signal: controller ? controller.signal : undefined
      });
      if (!resp.ok) {
        throw new Error("HTTP_" + resp.status);
      }
      const data = await resp.json();
      const raw = stripThinkingTags(extractByokMessageText(data));
      const cleaned = raw.replace(/^```(?:text|markdown)?\s*/i, "").replace(/\s*```$/i, "").trim();
      if (!cleaned) {
        throw new Error("EMPTY_COVER_LETTER");
      }
      return cleaned;
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  function formatCoverLetterFilename(roleTitle, lang) {
    const useLang = lang === "en" ? "en" : "zh";
    let slug = String(roleTitle || "")
      .trim()
      .replace(/\.\.+/g, "-")
      .replace(/[\\/:*?"<>|\x00-\x1f\x7f]/g, "-")
      .replace(/\s+/g, "-")
      .replace(/-+/g, "-")
      .replace(/^[._-]+|[._-]+$/g, "");
    if (slug.length > 48) {
      slug = slug.slice(0, 48).replace(/[._-]+$/, "");
    }
    if (!slug) {
      slug = useLang === "en" ? "general" : "position";
    }
    return "cover-letter-" + useLang + "-" + slug + ".txt";
  }

  function updateCoverLetterBadge() {
    const badge = document.getElementById("coverLetterModeBadge");
    if (!badge) return;
    if (lastCoverLetterGenerated && lastCoverLetterMode === "byok") {
      badge.textContent = t("coverLetterBadgeByok");
      badge.className = "pill ok";
    } else {
      badge.textContent = t("coverLetterBadgeOffline");
      badge.className = "pill";
    }
  }

  function updateCoverLetterToneButtons() {
    const bar = document.getElementById("coverLetterToneBar");
    if (!bar) return;
    bar.setAttribute("aria-label", t("coverLetterToneGroupAria"));
    bar.querySelectorAll("[data-cl-tone]").forEach(btn => {
      const isActive = btn.getAttribute("data-cl-tone") === currentCoverLetterTone;
      btn.setAttribute("aria-pressed", String(isActive));
      btn.className = isActive ? "btn btn-primary" : "btn";
    });
  }

  function resetCoverLetterStudio() {
    lastCoverLetterGenerated = false;
    coverLetterUserEdited = false;
    lastCoverLetterMode = "offline";
    const outEl = document.getElementById("coverLetterOutput");
    if (outEl) outEl.value = "";
    updateCoverLetterBadge();
  }

  function normalizeJdKey(jdText) {
    return String(jdText || "").trim().replace(/\s+/g, " ");
  }

  function createShareBaseline(jdText, analysisResult) {
    const res = analysisResult && typeof analysisResult === "object" ? analysisResult : {};
    const fitScore = Math.round((Number(res.fit_score) || 0) * 10) / 10;
    const atsPct = Math.round(Number(res.ats_pct) || 0);
    const matchedKeywords = Array.isArray(res.matched_keywords)
      ? res.matched_keywords.map(k => String(k || "").trim()).filter(Boolean)
      : [];
    const missingKeywords = Array.isArray(res.missing_keywords)
      ? res.missing_keywords.map(k => String(k || "").trim()).filter(Boolean)
      : [];
    const verdictLevel = (res.verdict_level === "strong" || res.verdict_level === "moderate" || res.verdict_level === "skip")
      ? res.verdict_level
      : (fitScore >= 4.0 ? "strong" : (fitScore >= 2.8 ? "moderate" : "skip"));
    const roleTitle = extractRoleTitleFromJd(jdText) || "";
    return {
      jdKey: normalizeJdKey(jdText),
      fit_score: fitScore,
      ats_pct: atsPct,
      matched_keywords: matchedKeywords,
      missing_keywords: missingKeywords,
      verdict_level: verdictLevel,
      roleTitle
    };
  }

  function buildShareCardModel(currentRes, baselineSnapshot, opts) {
    if (!currentRes || typeof currentRes !== "object") return null;
    const options = opts && typeof opts === "object" ? opts : {};
    const targetLang = options.lang === "en" ? "en" : (options.lang === "zh" ? "zh" : (currentLang === "en" ? "en" : "zh"));
    const jdText = options.jdText != null ? String(options.jdText) : "";
    const currentJdKey = normalizeJdKey(jdText);

    const curScore = Math.round((Number(currentRes.fit_score) || 0) * 10) / 10;
    const curAts = Math.round(Number(currentRes.ats_pct) || 0);
    const curLevel = (currentRes.verdict_level === "strong" || currentRes.verdict_level === "moderate" || currentRes.verdict_level === "skip")
      ? currentRes.verdict_level
      : (curScore >= 4.0 ? "strong" : (curScore >= 2.8 ? "moderate" : "skip"));
    const curMatched = Array.isArray(currentRes.matched_keywords)
      ? currentRes.matched_keywords.map(k => String(k || "").trim()).filter(Boolean)
      : [];
    const curMissing = Array.isArray(currentRes.missing_keywords)
      ? currentRes.missing_keywords.map(k => String(k || "").trim()).filter(Boolean)
      : [];
    const jdKeywordCount = Number.isFinite(Number(currentRes.jd_keyword_count))
      ? Math.max(0, Math.round(Number(currentRes.jd_keyword_count)))
      : (curMatched.length + curMissing.length);

    const hasBaselineObj = Boolean(baselineSnapshot && typeof baselineSnapshot === "object");
    const baseJdKey = hasBaselineObj && baselineSnapshot.jdKey ? normalizeJdKey(baselineSnapshot.jdKey) : "";
    const jdCompatible = !hasBaselineObj || !baseJdKey || !currentJdKey || baseJdKey === currentJdKey;

    let isComparison = false;
    let before = null;
    let scoreDiff = 0;
    let atsDiff = 0;
    const addedKeywords = [];

    if (hasBaselineObj && jdCompatible) {
      const baseScore = Math.round((Number(baselineSnapshot.fit_score) || 0) * 10) / 10;
      const baseAts = Math.round(Number(baselineSnapshot.ats_pct) || 0);
      const baseLevel = (baselineSnapshot.verdict_level === "strong" || baselineSnapshot.verdict_level === "moderate" || baselineSnapshot.verdict_level === "skip")
        ? baselineSnapshot.verdict_level
        : (baseScore >= 4.0 ? "strong" : (baseScore >= 2.8 ? "moderate" : "skip"));
      const baseMatched = Array.isArray(baselineSnapshot.matched_keywords)
        ? baselineSnapshot.matched_keywords.map(k => String(k || "").trim()).filter(Boolean)
        : [];

      scoreDiff = Math.round((curScore - baseScore) * 10) / 10;
      atsDiff = Math.round(curAts - baseAts);

      const baseSet = new Set(baseMatched.map(k => k.toLowerCase()));
      const seenAdded = new Set();
      curMatched.forEach(kw => {
        const low = kw.toLowerCase();
        if (!baseSet.has(low) && !seenAdded.has(low)) {
          seenAdded.add(low);
          addedKeywords.push(kw);
        }
      });

      const curSet = new Set(curMatched.map(k => k.toLowerCase()));
      const removedCount = baseMatched.filter(k => !curSet.has(k.toLowerCase())).length;

      if (
        scoreDiff !== 0 ||
        atsDiff !== 0 ||
        addedKeywords.length > 0 ||
        removedCount > 0 ||
        baseLevel !== curLevel
      ) {
        isComparison = true;
        before = {
          fit_score: baseScore,
          ats_pct: baseAts,
          verdict_level: baseLevel,
          verdict_label: verdictForLevel(baseLevel, targetLang),
          matched_count: baseMatched.length
        };
      }
    }

    const roleTitle = String(
      options.roleTitle ||
      extractRoleTitleFromJd(jdText) ||
      (hasBaselineObj && jdCompatible ? baselineSnapshot.roleTitle : "") ||
      ""
    ).trim() || t("shareCardUntitledRole", null, targetLang);

    return {
      mode: isComparison ? "compare" : "single",
      isComparison,
      lang: targetLang,
      roleTitle,
      before,
      after: {
        fit_score: curScore,
        ats_pct: curAts,
        verdict_level: curLevel,
        verdict_label: verdictForLevel(curLevel, targetLang),
        matched_count: curMatched.length,
        missing_count: curMissing.length,
        jd_keyword_count: jdKeywordCount,
        matched_keywords: curMatched.slice(0, 8),
        missing_keywords: curMissing.slice(0, 6)
      },
      delta: {
        fit_score: isComparison ? scoreDiff : 0,
        ats_pct: isComparison ? atsDiff : 0,
        added_keywords: isComparison ? addedKeywords : []
      }
    };
  }

  function formatShareSummaryText(model, lang) {
    if (!model || typeof model !== "object" || !model.after) return "";
    const useLang = lang === "en" ? "en" : (lang === "zh" ? "zh" : (model.lang === "en" ? "en" : "zh"));
    const sep = t("termSep", null, useLang);
    const role = model.roleTitle || t("shareCardUntitledRole", null, useLang);
    const afterVerdict = verdictForLevel(model.after.verdict_level, useLang);
    const lines = [];

    if (model.isComparison && model.before) {
      const beforeVerdict = verdictForLevel(model.before.verdict_level, useLang);
      const scoreDiffStr = formatSignedDiff(model.delta ? model.delta.fit_score : 0, 1);
      const atsDiffStr = formatSignedDiff(model.delta ? model.delta.ats_pct : 0, 0) + "%";
      const added = model.delta && Array.isArray(model.delta.added_keywords) ? model.delta.added_keywords : [];

      lines.push(t("shareCardSummaryTitleCompare", { role }, useLang));
      if (useLang === "en") {
        lines.push(
          t("shareCardFitLabel", null, useLang) + ": " +
          model.before.fit_score.toFixed(1) + " / 5 → " +
          model.after.fit_score.toFixed(1) + " / 5 (" + scoreDiffStr + ")"
        );
        lines.push(
          t("shareCardAtsLabel", null, useLang) + ": " +
          model.before.ats_pct + "% → " +
          model.after.ats_pct + "% (" + atsDiffStr + ")"
        );
        lines.push(
          t("shareCardSummaryVerdictLabel", null, useLang) + ": " +
          beforeVerdict + " → " + afterVerdict
        );
        if (added.length) {
          lines.push(t("shareCardAddedKwLabel", null, useLang) + ": " + added.slice(0, 8).join(sep));
        }
      } else {
        lines.push(
          t("shareCardFitLabel", null, useLang) + "：" +
          model.before.fit_score.toFixed(1) + " / 5 → " +
          model.after.fit_score.toFixed(1) + " / 5（" + scoreDiffStr + "）"
        );
        lines.push(
          t("shareCardAtsLabel", null, useLang) + "：" +
          model.before.ats_pct + "% → " +
          model.after.ats_pct + "%（" + atsDiffStr + "）"
        );
        lines.push(
          t("shareCardSummaryVerdictLabel", null, useLang) + "：" +
          beforeVerdict + " → " + afterVerdict
        );
        if (added.length) {
          lines.push(t("shareCardAddedKwLabel", null, useLang) + "：" + added.slice(0, 8).join(sep));
        }
      }
      lines.push(t("shareCardFooterTag", null, useLang));
      return lines.join("\n");
    }

    const matched = Array.isArray(model.after.matched_keywords) ? model.after.matched_keywords : [];
    lines.push(t("shareCardSummaryTitleSingle", { role }, useLang));
    if (useLang === "en") {
      lines.push(
        t("shareCardFitLabel", null, useLang) + ": " +
        model.after.fit_score.toFixed(1) + " / 5 (" + afterVerdict + ")"
      );
      lines.push(t("shareCardAtsLabel", null, useLang) + ": " + model.after.ats_pct + "%");
      if (matched.length) {
        lines.push(
          t("shareCardMatchedKwLabel", null, useLang) + " (" + model.after.matched_count + "): " +
          matched.slice(0, 8).join(sep)
        );
      }
    } else {
      lines.push(
        t("shareCardFitLabel", null, useLang) + "：" +
        model.after.fit_score.toFixed(1) + " / 5（" + afterVerdict + "）"
      );
      lines.push(t("shareCardAtsLabel", null, useLang) + "：" + model.after.ats_pct + "%");
      if (matched.length) {
        lines.push(
          t("shareCardMatchedKwLabel", null, useLang) + "（" + model.after.matched_count + "）：" +
          matched.slice(0, 8).join(sep)
        );
      }
    }
    lines.push(t("shareCardFooterTag", null, useLang));
    return lines.join("\n");
  }

  function formatShareCardFilename(roleTitle, lang, isComparison) {
    const useLang = lang === "en" ? "en" : "zh";
    const prefix = isComparison ? "offerforge-compare-" : "offerforge-report-";
    let slug = String(roleTitle || "")
      .trim()
      .replace(/\.\.+/g, "-")
      .replace(/[\\/:*?"<>|\x00-\x1f\x7f]/g, "-")
      .replace(/\s+/g, "-")
      .replace(/-+/g, "-")
      .replace(/^[._-]+|[._-]+$/g, "");
    if (slug.length > 48) {
      slug = slug.slice(0, 48).replace(/[._-]+$/, "");
    }
    if (!slug) {
      slug = useLang === "en" ? "general" : "position";
    }
    return prefix + useLang + "-" + slug + ".png";
  }

  function verdictColorHex(level) {
    if (level === "strong") return "#16795A";
    if (level === "skip") return "#C2412D";
    return "#B46A09";
  }

  function verdictPillClass(level) {
    if (level === "strong") return "pill ok";
    if (level === "skip") return "pill miss";
    return "pill warn";
  }

  function renderShareCardStudio(res, jdText) {
    const previewEl = document.getElementById("shareCardPreview");
    const badgeEl = document.getElementById("shareCardModeBadge");
    if (!previewEl) return;

    const model = buildShareCardModel(res, shareBaseline, { lang: currentLang, jdText });
    previewEl.innerHTML = "";
    if (!model) {
      if (badgeEl) {
        badgeEl.textContent = t("shareCardModeSingle");
        badgeEl.className = "pill";
      }
      return;
    }

    if (badgeEl) {
      badgeEl.textContent = model.isComparison ? t("shareCardModeCompare") : t("shareCardModeSingle");
      badgeEl.className = model.isComparison ? "pill ok" : "pill";
    }

    const headRow = document.createElement("div");
    headRow.style.display = "flex";
    headRow.style.alignItems = "center";
    headRow.style.justifyContent = "space-between";
    headRow.style.gap = "8px";
    headRow.style.flexWrap = "wrap";
    headRow.style.marginBottom = "12px";

    const roleEl = document.createElement("div");
    roleEl.style.fontWeight = "700";
    roleEl.style.fontSize = "15px";
    roleEl.style.color = "var(--ink)";
    roleEl.style.wordBreak = "break-word";
    roleEl.style.minWidth = "0";
    roleEl.textContent = "⚡ " + model.roleTitle;
    headRow.appendChild(roleEl);

    const verdictPill = document.createElement("span");
    verdictPill.className = verdictPillClass(model.after.verdict_level);
    verdictPill.textContent = model.after.verdict_label;
    headRow.appendChild(verdictPill);
    previewEl.appendChild(headRow);

    if (model.isComparison && model.before) {
      const grid = document.createElement("div");
      grid.style.display = "grid";
      grid.style.gridTemplateColumns = "repeat(auto-fit,minmax(min(200px,100%),1fr))";
      grid.style.gap = "12px";
      grid.style.marginBottom = "12px";

      const makeMetricCard = (title, score, ats, level, showDelta) => {
        const box = document.createElement("div");
        box.style.background = showDelta ? "var(--surface)" : "var(--surface-soft)";
        box.style.border = showDelta ? "1.5px solid var(--emerald)" : "1px solid var(--border)";
        box.style.borderRadius = "var(--r-md)";
        box.style.padding = "12px 14px";
        box.style.minWidth = "0";

        const labelRow = document.createElement("div");
        labelRow.style.display = "flex";
        labelRow.style.alignItems = "center";
        labelRow.style.justifyContent = "space-between";
        labelRow.style.gap = "6px";
        labelRow.style.flexWrap = "wrap";
        labelRow.style.marginBottom = "6px";

        const labelEl = document.createElement("span");
        labelEl.style.fontSize = "12px";
        labelEl.style.fontWeight = "700";
        labelEl.style.color = showDelta ? "var(--emerald)" : "var(--muted)";
        labelEl.textContent = title;
        labelRow.appendChild(labelEl);

        if (showDelta) {
          const dScore = model.delta.fit_score;
          const dPill = document.createElement("span");
          dPill.className = dScore >= 0 ? "pill ok" : "pill miss";
          dPill.textContent = formatSignedDiff(dScore, 1);
          labelRow.appendChild(dPill);
        }
        box.appendChild(labelRow);

        const scoreEl = document.createElement("div");
        scoreEl.style.fontSize = "26px";
        scoreEl.style.fontWeight = "800";
        scoreEl.style.lineHeight = "1.15";
        scoreEl.style.color = verdictColorHex(level);
        scoreEl.textContent = score.toFixed(1) + " / 5";
        box.appendChild(scoreEl);

        const atsRow = document.createElement("div");
        atsRow.style.display = "flex";
        atsRow.style.alignItems = "center";
        atsRow.style.gap = "6px";
        atsRow.style.flexWrap = "wrap";
        atsRow.style.marginTop = "6px";
        atsRow.style.fontSize = "12.5px";
        atsRow.style.color = "var(--ink-soft)";

        const atsText = document.createElement("span");
        atsText.textContent = t("shareCardAtsLabel") + ": " + ats + "%";
        atsRow.appendChild(atsText);

        if (showDelta) {
          const dAts = model.delta.ats_pct;
          const atsPill = document.createElement("span");
          atsPill.className = dAts >= 0 ? "pill ok" : "pill miss";
          atsPill.textContent = formatSignedDiff(dAts, 0) + "%";
          atsRow.appendChild(atsPill);
        }
        box.appendChild(atsRow);
        return box;
      };

      grid.appendChild(makeMetricCard(
        t("shareCardBeforeLabel"),
        model.before.fit_score,
        model.before.ats_pct,
        model.before.verdict_level,
        false
      ));
      grid.appendChild(makeMetricCard(
        t("shareCardAfterLabel"),
        model.after.fit_score,
        model.after.ats_pct,
        model.after.verdict_level,
        true
      ));
      previewEl.appendChild(grid);

      if (model.delta.added_keywords.length) {
        const kwHead = document.createElement("div");
        kwHead.style.fontSize = "12.5px";
        kwHead.style.fontWeight = "700";
        kwHead.style.color = "var(--emerald)";
        kwHead.style.marginBottom = "6px";
        kwHead.textContent = t("shareCardAddedKwLabel") + " (+" + model.delta.added_keywords.length + ")";
        previewEl.appendChild(kwHead);

        const kwWrap = document.createElement("div");
        kwWrap.className = "kw-wrap";
        kwWrap.style.marginTop = "0";
        model.delta.added_keywords.slice(0, 10).forEach(kw => {
          const sp = document.createElement("span");
          sp.className = "pill ok";
          sp.textContent = "+ " + kw;
          kwWrap.appendChild(sp);
        });
        previewEl.appendChild(kwWrap);
      }
    } else {
      const singleBox = document.createElement("div");
      singleBox.style.display = "flex";
      singleBox.style.alignItems = "center";
      singleBox.style.justifyContent = "space-between";
      singleBox.style.gap = "12px";
      singleBox.style.flexWrap = "wrap";
      singleBox.style.background = "var(--surface)";
      singleBox.style.border = "1px solid var(--border)";
      singleBox.style.borderRadius = "var(--r-md)";
      singleBox.style.padding = "12px 14px";
      singleBox.style.marginBottom = "10px";

      const leftStat = document.createElement("div");
      const scoreEl = document.createElement("div");
      scoreEl.style.fontSize = "28px";
      scoreEl.style.fontWeight = "800";
      scoreEl.style.lineHeight = "1.1";
      scoreEl.style.color = verdictColorHex(model.after.verdict_level);
      scoreEl.textContent = model.after.fit_score.toFixed(1) + " / 5";
      leftStat.appendChild(scoreEl);

      const atsEl = document.createElement("div");
      atsEl.style.fontSize = "12.5px";
      atsEl.style.color = "var(--ink-soft)";
      atsEl.style.marginTop = "4px";
      atsEl.textContent = t("shareCardAtsLabel") + ": " + model.after.ats_pct + "%";
      leftStat.appendChild(atsEl);
      singleBox.appendChild(leftStat);

      const kwWrap = document.createElement("div");
      kwWrap.className = "kw-wrap";
      kwWrap.style.marginTop = "0";
      kwWrap.style.flex = "1 1 200px";
      const topMatched = model.after.matched_keywords.slice(0, 6);
      if (topMatched.length) {
        topMatched.forEach(kw => {
          const sp = document.createElement("span");
          sp.className = "pill ok";
          sp.textContent = kw;
          kwWrap.appendChild(sp);
        });
      } else {
        const sp = document.createElement("span");
        sp.className = "pill";
        sp.textContent = t("matchedEmpty");
        kwWrap.appendChild(sp);
      }
      singleBox.appendChild(kwWrap);
      previewEl.appendChild(singleBox);

      const hintEl = document.createElement("div");
      hintEl.className = "brand-sub";
      hintEl.textContent = t("shareCardCompareHint");
      previewEl.appendChild(hintEl);
    }
  }

  function drawRoundedRect(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.lineTo(x + w - rad, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
    ctx.lineTo(x + w, y + h - rad);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    ctx.lineTo(x + rad, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
    ctx.lineTo(x, y + rad);
    ctx.quadraticCurveTo(x, y, x + rad, y);
    ctx.closePath();
  }

  function truncateCanvasText(ctx, text, maxWidth) {
    const raw = String(text || "");
    if (!raw || ctx.measureText(raw).width <= maxWidth) return raw;
    let lo = 0;
    let hi = raw.length;
    while (lo < hi) {
      const mid = Math.ceil((lo + hi) / 2);
      if (ctx.measureText(raw.slice(0, mid) + "…").width <= maxWidth) {
        lo = mid;
      } else {
        hi = mid - 1;
      }
    }
    return raw.slice(0, Math.max(1, lo)) + "…";
  }

  function renderShareCardToCanvas(model) {
    if (!model || typeof document === "undefined" || typeof document.createElement !== "function") {
      return null;
    }
    const canvas = document.createElement("canvas");
    canvas.width = 1200;
    canvas.height = 680;
    const ctx = canvas.getContext && canvas.getContext("2d");
    if (!ctx) return null;

    const fontStack = '-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", sans-serif';
    const useLang = model.lang === "en" ? "en" : "zh";

    // Warm paper background
    ctx.fillStyle = "#FAF8F4";
    ctx.fillRect(0, 0, 1200, 680);

    // Outer card surface
    drawRoundedRect(ctx, 40, 36, 1120, 608, 24);
    ctx.fillStyle = "#FFFFFF";
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = "#E6DFD3";
    ctx.stroke();

    // Top emerald accent stripe
    drawRoundedRect(ctx, 40, 36, 1120, 10, 5);
    ctx.fillStyle = "#16795A";
    ctx.fill();

    // Brand mark
    drawRoundedRect(ctx, 80, 76, 46, 46, 12);
    ctx.fillStyle = "#16795A";
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 24px " + fontStack;
    ctx.textBaseline = "middle";
    ctx.textAlign = "center";
    ctx.fillText("⚡", 103, 100);

    ctx.textAlign = "left";
    ctx.fillStyle = "#1B2028";
    ctx.font = "800 24px " + fontStack;
    ctx.fillText("OfferForge", 140, 99);

    // Mode pill on top right
    const modeLabel = model.isComparison
      ? t("shareCardModeCompare", null, useLang)
      : t("shareCardModeSingle", null, useLang);
    ctx.font = "700 18px " + fontStack;
    const modeWidth = Math.ceil(ctx.measureText(modeLabel).width) + 34;
    drawRoundedRect(ctx, 1120 - modeWidth, 80, modeWidth, 38, 19);
    ctx.fillStyle = model.isComparison ? "#E8F5EF" : "#F3EFE8";
    ctx.fill();
    ctx.fillStyle = model.isComparison ? "#16795A" : "#4B5563";
    ctx.textAlign = "center";
    ctx.fillText(modeLabel, 1120 - modeWidth / 2, 100);

    // Role title
    ctx.textAlign = "left";
    ctx.fillStyle = "#1B2028";
    ctx.font = "800 32px " + fontStack;
    ctx.fillText(truncateCanvasText(ctx, model.roleTitle, 1040), 80, 168);

    const drawChipRow = (label, chips, startY, chipBg, chipFg, prefix) => {
      ctx.textAlign = "left";
      ctx.fillStyle = "#4B5563";
      ctx.font = "700 18px " + fontStack;
      ctx.fillText(label, 80, startY);

      let cx = 80;
      const cy = startY + 22;
      ctx.font = "600 17px " + fontStack;
      chips.slice(0, 8).forEach(rawKw => {
        const text = (prefix || "") + rawKw;
        const tw = Math.min(260, Math.ceil(ctx.measureText(text).width) + 28);
        if (cx + tw > 1120) return;
        drawRoundedRect(ctx, cx, cy, tw, 36, 18);
        ctx.fillStyle = chipBg;
        ctx.fill();
        ctx.fillStyle = chipFg;
        ctx.textAlign = "left";
        ctx.fillText(truncateCanvasText(ctx, text, tw - 24), cx + 14, cy + 18);
        cx += tw + 10;
      });
    };

    if (model.isComparison && model.before) {
      // Before box
      drawRoundedRect(ctx, 80, 214, 468, 224, 18);
      ctx.fillStyle = "#FAF8F4";
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = "#E6DFD3";
      ctx.stroke();

      ctx.textAlign = "left";
      ctx.fillStyle = "#6B7280";
      ctx.font = "700 18px " + fontStack;
      ctx.fillText(t("shareCardBeforeLabel", null, useLang), 110, 250);

      ctx.fillStyle = verdictColorHex(model.before.verdict_level);
      ctx.font = "800 62px " + fontStack;
      ctx.fillText(model.before.fit_score.toFixed(1) + " / 5", 110, 326);

      ctx.fillStyle = "#4B5563";
      ctx.font = "600 21px " + fontStack;
      ctx.fillText(
        t("shareCardAtsLabel", null, useLang) + ": " + model.before.ats_pct + "%",
        110,
        396
      );

      // Center arrow
      ctx.fillStyle = "#16795A";
      ctx.font = "800 44px " + fontStack;
      ctx.textAlign = "center";
      ctx.fillText("→", 600, 326);

      // After box
      drawRoundedRect(ctx, 652, 214, 468, 224, 18);
      ctx.fillStyle = "#F4FBF8";
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#16795A";
      ctx.stroke();

      ctx.textAlign = "left";
      ctx.fillStyle = "#16795A";
      ctx.font = "700 18px " + fontStack;
      ctx.fillText(t("shareCardAfterLabel", null, useLang), 682, 250);

      const scoreDiffStr = formatSignedDiff(model.delta.fit_score, 1);
      ctx.font = "700 18px " + fontStack;
      const dW = Math.ceil(ctx.measureText(scoreDiffStr).width) + 26;
      drawRoundedRect(ctx, 1090 - dW, 234, dW, 32, 16);
      ctx.fillStyle = model.delta.fit_score >= 0 ? "#E8F5EF" : "#FDEEEB";
      ctx.fill();
      ctx.fillStyle = model.delta.fit_score >= 0 ? "#16795A" : "#C2412D";
      ctx.textAlign = "center";
      ctx.fillText(scoreDiffStr, 1090 - dW / 2, 250);

      ctx.textAlign = "left";
      ctx.fillStyle = verdictColorHex(model.after.verdict_level);
      ctx.font = "800 62px " + fontStack;
      ctx.fillText(model.after.fit_score.toFixed(1) + " / 5", 682, 326);

      const atsDiffStr = formatSignedDiff(model.delta.ats_pct, 0) + "%";
      ctx.fillStyle = "#1B2028";
      ctx.font = "700 21px " + fontStack;
      ctx.fillText(
        t("shareCardAtsLabel", null, useLang) + ": " + model.after.ats_pct + "% (" + atsDiffStr + ")",
        682,
        396
      );

      const added = model.delta.added_keywords;
      if (added.length) {
        drawChipRow(
          t("shareCardAddedKwLabel", null, useLang) + " (+" + added.length + ")",
          added,
          482,
          "#E8F5EF",
          "#16795A",
          "+ "
        );
      } else if (model.after.matched_keywords.length) {
        drawChipRow(
          t("shareCardMatchedKwLabel", null, useLang),
          model.after.matched_keywords,
          482,
          "#E8F5EF",
          "#16795A",
          ""
        );
      }
    } else {
      // Single report box
      drawRoundedRect(ctx, 80, 214, 1040, 210, 18);
      ctx.fillStyle = "#FAF8F4";
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = "#E6DFD3";
      ctx.stroke();

      ctx.textAlign = "left";
      ctx.fillStyle = verdictColorHex(model.after.verdict_level);
      ctx.font = "800 72px " + fontStack;
      ctx.fillText(model.after.fit_score.toFixed(1) + " / 5", 116, 298);

      ctx.fillStyle = "#1B2028";
      ctx.font = "700 24px " + fontStack;
      ctx.fillText(model.after.verdict_label, 116, 376);

      // Right side ATS progress bar
      ctx.fillStyle = "#4B5563";
      ctx.font = "700 20px " + fontStack;
      ctx.fillText(
        t("shareCardAtsLabel", null, useLang) + ": " + model.after.ats_pct + "%",
        520,
        282
      );
      drawRoundedRect(ctx, 520, 312, 556, 24, 12);
      ctx.fillStyle = "#E6DFD3";
      ctx.fill();
      const fillW = Math.max(24, Math.round((Math.max(0, Math.min(100, model.after.ats_pct)) / 100) * 556));
      drawRoundedRect(ctx, 520, 312, fillW, 24, 12);
      ctx.fillStyle = "#16795A";
      ctx.fill();

      if (model.after.matched_keywords.length) {
        drawChipRow(
          t("shareCardMatchedKwLabel", null, useLang),
          model.after.matched_keywords,
          476,
          "#E8F5EF",
          "#16795A",
          ""
        );
      }
    }

    // Footer divider & tagline
    ctx.beginPath();
    ctx.moveTo(80, 578);
    ctx.lineTo(1120, 578);
    ctx.strokeStyle = "#E6DFD3";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    ctx.textAlign = "left";
    ctx.fillStyle = "#6B7280";
    ctx.font = "600 17px " + fontStack;
    ctx.fillText(t("shareCardFooterTag", null, useLang), 80, 610);

    const dateTag = new Date().toISOString().slice(0, 10);
    ctx.textAlign = "right";
    ctx.fillText(dateTag, 1120, 610);

    return canvas;
  }

  function exportShareCardPng(model) {
    const canvas = renderShareCardToCanvas(model);
    if (!canvas) return false;
    const filename = formatShareCardFilename(model.roleTitle, model.lang, model.isComparison);

    const triggerDownload = href => {
      const a = document.createElement("a");
      a.href = href;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    };

    try {
      const canUseBlob = typeof canvas.toBlob === "function" && (
        (typeof URL !== "undefined" && typeof URL.createObjectURL === "function") ||
        (typeof window !== "undefined" && window && typeof window.showSaveFilePicker === "function")
      );
      if (canUseBlob) {
        canvas.toBlob(blob => {
          if (!blob) {
            try {
              const dataUrl = canvas.toDataURL("image/png");
              triggerDownload(dataUrl);
              toast(t("toastSharePngDone", { name: filename }));
            } catch (_) {
              toast(t("toastSharePngFail"));
            }
            return;
          }
          saveBlobWithNativePicker(
            blob,
            filename,
            "image/png",
            "PNG Image",
            [".png"],
            () => {
              if (typeof URL === "undefined" || typeof URL.createObjectURL !== "function") return false;
              const url = URL.createObjectURL(blob);
              triggerDownload(url);
              setTimeout(() => URL.revokeObjectURL(url), 1000);
              return true;
            },
            () => toast(t("toastSharePngDone", { name: filename }))
          );
        }, "image/png");
        return true;
      }
      if (typeof canvas.toDataURL === "function") {
        const dataUrl = canvas.toDataURL("image/png");
        triggerDownload(dataUrl);
        toast(t("toastSharePngDone", { name: filename }));
        return true;
      }
    } catch (_) {
      return false;
    }
    return false;
  }

  function validateImportFileMeta(fileName, fileSize) {
    const cleanName = String(fileName || "").trim();
    if (!/\.(txt|md)$/i.test(cleanName)) {
      return { ok: false, errorKey: "toastImportUnsupported" };
    }
    if (typeof fileSize !== "number" || !Number.isFinite(fileSize) || fileSize <= 0) {
      return { ok: false, errorKey: "toastImportEmpty" };
    }
    if (fileSize > MAX_IMPORT_FILE_BYTES) {
      return { ok: false, errorKey: "toastImportTooLarge" };
    }
    return { ok: true, errorKey: "" };
  }

  function normalizeImportedText(rawText) {
    if (rawText === null || rawText === undefined) return "";
    return String(rawText)
      .replace(/^\uFEFF/, "")
      .replace(/\r\n?/g, "\n")
      .replace(/^(?:[ \t]*\n)+/, "")
      .replace(/(?:\n[ \t]*)+$/, "")
      .trim();
  }

  function updateCounters() {
    const rEl = document.getElementById("resumeInput");
    const jEl = document.getElementById("jdInput");
    const r = rEl ? rEl.value : "";
    const j = jEl ? jEl.value : "";
    const rCount = document.getElementById("resumeCount");
    const jCount = document.getElementById("jdCount");
    if (rCount) rCount.textContent = t("countUnit", { n: r.length });
    if (jCount) jCount.textContent = t("countUnit", { n: j.length });
    storageSet("offerforge_draft_resume", r);
    storageSet("offerforge_draft_jd", j);
  }

  const ATS_PAGE_PRESET_WEIGHTS = {
    classic: {
      charsPerLine: 72,
      linesPerPage: 42,
      name: 2.4,
      contact: 1.5,
      section: 2.2,
      role: 1.7,
      bulletGap: 0.35,
      bulletBlockGap: 0.6,
      paraGap: 0.7
    },
    modern: {
      charsPerLine: 78,
      linesPerPage: 45,
      name: 2.2,
      contact: 1.4,
      section: 2.0,
      role: 1.6,
      bulletGap: 0.3,
      bulletBlockGap: 0.55,
      paraGap: 0.65
    },
    compact: {
      charsPerLine: 90,
      linesPerPage: 56,
      name: 1.8,
      contact: 1.2,
      section: 1.5,
      role: 1.25,
      bulletGap: 0.2,
      bulletBlockGap: 0.4,
      paraGap: 0.45
    }
  };

  function estimateVisualCharLen(str) {
    const s = String(str || "");
    let len = 0;
    for (let i = 0; i < s.length; i += 1) {
      len += s.charCodeAt(i) > 0x2e7f ? 1.85 : 1;
    }
    return len;
  }

  function buildAtsPreflightReport(resumeText, preset) {
    const normalizedPreset = normalizeAtsPreset(preset != null ? preset : currentAtsPreset);
    const raw = String(resumeText || "").trim();
    const placeholders = findStarPlaceholders(raw);
    if (!raw) {
      return {
        preset: normalizedPreset,
        estimatedPages: 0,
        pageStatus: "one_page",
        bulletCount: 0,
        hasContact: false,
        placeholders
      };
    }

    const blocks = parseAtsResumeBlocks(raw);
    const cfg = ATS_PAGE_PRESET_WEIGHTS[normalizedPreset] || ATS_PAGE_PRESET_WEIGHTS.classic;
    let totalLines = 0;
    let bulletCount = 0;
    let hasContact = false;

    for (let i = 0; i < blocks.length; i += 1) {
      const block = blocks[i];
      if (block.type === "name") {
        const wrapped = Math.max(1, Math.ceil(estimateVisualCharLen(block.text) / (cfg.charsPerLine * 0.65)));
        totalLines += cfg.name + (wrapped - 1) * 1.4;
      } else if (block.type === "contact") {
        hasContact = true;
        const wrapped = Math.max(1, Math.ceil(estimateVisualCharLen(block.text) / cfg.charsPerLine));
        totalLines += cfg.contact + (wrapped - 1);
      } else if (block.type === "section") {
        totalLines += cfg.section;
      } else if (block.type === "role") {
        const wrapped = Math.max(1, Math.ceil(estimateVisualCharLen(block.text) / cfg.charsPerLine));
        totalLines += cfg.role + (wrapped - 1);
      } else if (block.type === "bullets") {
        const items = Array.isArray(block.items) ? block.items : [];
        bulletCount += items.length;
        totalLines += cfg.bulletBlockGap;
        for (let j = 0; j < items.length; j += 1) {
          const wrapped = Math.max(1, Math.ceil(estimateVisualCharLen(items[j]) / (cfg.charsPerLine - 4)));
          totalLines += wrapped + cfg.bulletGap;
        }
      } else {
        const wrapped = Math.max(1, Math.ceil(estimateVisualCharLen(block.text) / cfg.charsPerLine));
        totalLines += wrapped + cfg.paraGap;
      }
    }

    const rawPages = totalLines > 0 ? totalLines / cfg.linesPerPage : 0;
    const estimatedPages = totalLines > 0
      ? Math.max(0.1, Math.round(rawPages * 10) / 10)
      : 0;
    const pageStatus = estimatedPages <= 1.05
      ? "one_page"
      : (estimatedPages <= 1.25 ? "borderline" : "multi_page");

    return {
      preset: normalizedPreset,
      estimatedPages,
      pageStatus,
      bulletCount,
      hasContact,
      placeholders
    };
  }

  function formatAtsPlainText(resumeText) {
    const blocks = parseAtsResumeBlocks(resumeText);
    if (!blocks.length) return "";
    const out = [];
    let prevType = "";

    for (let i = 0; i < blocks.length; i += 1) {
      const block = blocks[i];
      if (block.type === "name") {
        if (out.length) out.push("");
        out.push(block.text);
      } else if (block.type === "contact") {
        if (out.length && prevType !== "name" && prevType !== "contact") {
          out.push("");
        }
        out.push(block.text);
      } else if (block.type === "section") {
        if (out.length) out.push("");
        out.push(block.text);
      } else if (block.type === "role") {
        if (out.length && prevType !== "section") {
          out.push("");
        }
        out.push(block.text);
      } else if (block.type === "bullets") {
        const items = Array.isArray(block.items) ? block.items : [];
        if (!items.length) continue;
        if (out.length && prevType !== "section" && prevType !== "role") {
          out.push("");
        }
        for (let j = 0; j < items.length; j += 1) {
          out.push("- " + items[j]);
        }
      } else {
        if (out.length && prevType !== "section" && prevType !== "role") {
          out.push("");
        }
        out.push(block.text);
      }
      prevType = block.type;
    }

    return out.join("\n");
  }

  function formatResumeExportFilename(resumeText, lang) {
    const useLang = lang === "en" ? "en" : "zh";
    let rawSource = extractCandidateName(resumeText);
    if (!rawSource) {
      const blocks = parseAtsResumeBlocks(resumeText);
      const nameBlock = blocks.find(b => b.type === "name");
      rawSource = nameBlock ? nameBlock.text : "";
    }
    let slug = String(rawSource || "")
      .trim()
      .replace(/\.\.+/g, "-")
      .replace(/[\\/:*?"<>|\x00-\x1f\x7f]/g, "-")
      .replace(/\s+/g, "-")
      .replace(/-+/g, "-")
      .replace(/^[._-]+|[._-]+$/g, "");
    if (slug.length > 48) {
      slug = slug.slice(0, 48).replace(/[._-]+$/, "");
    }
    if (!slug) {
      slug = useLang === "en" ? "draft" : "resume";
    }
    return "offerforge-resume-" + useLang + "-" + slug + ".txt";
  }

  function resolveCurrentResumeTextForAts(overrideText) {
    if (overrideText !== undefined && overrideText !== null) {
      return String(overrideText);
    }
    if (typeof document !== "undefined") {
      const rEl = document.getElementById("resumeInput");
      if (rEl && typeof rEl.value === "string") {
        return rEl.value;
      }
    }
    return lastAnalysis && lastAnalysis.resumeText ? lastAnalysis.resumeText : "";
  }

  function triggerAtsPdfExport(openLicenseModalFn) {
    if (typeof document === "undefined") return false;
    const rEl = document.getElementById("resumeInput");
    const r = (rEl && typeof rEl.value === "string" ? rEl.value : resolveCurrentResumeTextForAts()).trim();
    if (!r) {
      toast(t("toastNeedResume"));
      return false;
    }
    if (!getProTier()) {
      const used = getExportsUsed();
      if (used >= FREE_EXPORT_LIMIT) {
        if (typeof openLicenseModalFn === "function") {
          openLicenseModalFn();
        } else {
          const modal = document.getElementById("licenseModal");
          if (modal && modal.classList) modal.classList.add("open");
        }
        toast(t("toastFreeLimit"));
        return false;
      }
      storageSet("offerforge_exports_used", String(used + 1));
      refreshPlanBadge();
    }
    renderAtsPreview(document.getElementById("atsPreview"), r);
    renderAtsPreflightBar(r);
    setAnalysisCardsVisible(Boolean(lastAnalysis));
    const resultSec = document.getElementById("resultSection");
    if (resultSec) resultSec.hidden = false;

    const placeholders = findStarPlaceholders(r);
    if (placeholders.length) {
      toast(t("toastAtsPdfPlaceholderWarn", {
        count: placeholders.length,
        placeholders: placeholders.slice(0, 3).join(t("termSep"))
      }));
    }
    if (typeof window !== "undefined" && typeof window.print === "function") {
      window.print();
    }
    return true;
  }

  function mountAtsPreflightBar() {
    if (typeof document === "undefined") return null;
    const previewEl = document.getElementById("atsPreview");
    if (!previewEl || !previewEl.parentNode) return null;
    let bar = document.getElementById("atsPreflightBar");
    if (!bar) {
      bar = document.createElement("div");
      bar.id = "atsPreflightBar";
      bar.className = "ats-preflight-bar no-print";
      bar.setAttribute("role", "region");
      bar.setAttribute("aria-label", t("atsPreflightAria"));

      const pillsWrap = document.createElement("div");
      pillsWrap.id = "atsPreflightPills";
      pillsWrap.className = "ats-preflight-pills";

      const pagePill = document.createElement("span");
      pagePill.id = "atsPageEstimatePill";
      pagePill.className = "pill";
      pillsWrap.appendChild(pagePill);

      const placeholderPill = document.createElement("span");
      placeholderPill.id = "atsPlaceholderPill";
      placeholderPill.className = "pill miss";
      placeholderPill.hidden = true;
      placeholderPill.style.display = "none";
      pillsWrap.appendChild(placeholderPill);

      const contactPill = document.createElement("span");
      contactPill.id = "atsContactWarnPill";
      contactPill.className = "pill warn";
      contactPill.hidden = true;
      contactPill.style.display = "none";
      pillsWrap.appendChild(contactPill);

      const actionsWrap = document.createElement("div");
      actionsWrap.className = "ats-preflight-actions";

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.id = "btnCopyAtsPlain";
      copyBtn.className = "btn";
      copyBtn.setAttribute("data-i18n", "btnCopyAtsPlain");
      copyBtn.textContent = t("btnCopyAtsPlain");
      copyBtn.addEventListener("click", () => {
        const r = resolveCurrentResumeTextForAts().trim();
        if (!r) {
          toast(t("toastNeedResume"));
          return;
        }
        const plain = formatAtsPlainText(r);
        copyTextToClipboard(plain).then(ok => {
          toast(ok ? t("toastAtsPlainCopied") : t("toastAtsPlainCopyFail"));
        });
      });

      const downloadBtn = document.createElement("button");
      downloadBtn.type = "button";
      downloadBtn.id = "btnDownloadAtsTxt";
      downloadBtn.className = "btn";
      downloadBtn.setAttribute("data-i18n", "btnDownloadAtsTxt");
      downloadBtn.textContent = t("btnDownloadAtsTxt");
      downloadBtn.addEventListener("click", () => {
        const r = resolveCurrentResumeTextForAts().trim();
        if (!r) {
          toast(t("toastNeedResume"));
          return;
        }
        const plain = formatAtsPlainText(r);
        const filename = formatResumeExportFilename(r, currentLang);
        downloadTextFile(plain, filename, () => {
          toast(t("toastAtsTxtDownloaded", { name: filename }));
        });
      });

      const pdfBtn = document.createElement("button");
      pdfBtn.type = "button";
      pdfBtn.id = "btnAtsQuickPrintPdf";
      pdfBtn.className = "btn btn-primary";
      pdfBtn.setAttribute("data-i18n", "btnAtsQuickPrintPdf");
      pdfBtn.textContent = t("btnAtsQuickPrintPdf");
      pdfBtn.addEventListener("click", () => {
        triggerAtsPdfExport();
      });

      actionsWrap.appendChild(copyBtn);
      actionsWrap.appendChild(downloadBtn);
      actionsWrap.appendChild(pdfBtn);

      bar.appendChild(pillsWrap);
      bar.appendChild(actionsWrap);

      previewEl.parentNode.insertBefore(bar, previewEl);
    }
    return bar;
  }

  function renderAtsPreflightBar(resumeText) {
    const text = resolveCurrentResumeTextForAts(resumeText);
    const report = buildAtsPreflightReport(text, currentAtsPreset);
    if (typeof document === "undefined") return report;

    const bar = document.getElementById("atsPreflightBar") || mountAtsPreflightBar();
    if (!bar) return report;
    bar.setAttribute("aria-label", t("atsPreflightAria"));

    const pagePill = document.getElementById("atsPageEstimatePill");
    if (pagePill) {
      const trimmed = String(text || "").trim();
      const pagesStr = report.estimatedPages.toFixed(1);
      if (!trimmed) {
        pagePill.className = "pill";
        pagePill.textContent = t("atsPageEmpty");
      } else if (report.pageStatus === "one_page") {
        pagePill.className = "pill ok";
        pagePill.textContent = t("atsPageOnePage", { pages: pagesStr });
      } else if (report.pageStatus === "borderline") {
        pagePill.className = "pill warn";
        pagePill.textContent = t(
          report.preset === "compact" ? "atsPageBorderlineTrimTip" : "atsPageBorderlineCompactTip",
          { pages: pagesStr }
        );
      } else {
        pagePill.className = "pill warn";
        pagePill.textContent = t(
          report.preset === "compact" ? "atsPageMultiTrimTip" : "atsPageMultiCompactTip",
          { pages: pagesStr }
        );
      }
    }

    const placeholderPill = document.getElementById("atsPlaceholderPill");
    if (placeholderPill) {
      if (report.placeholders.length > 0) {
        placeholderPill.className = "pill miss";
        placeholderPill.textContent = t("atsPlaceholderAlert", {
          count: report.placeholders.length,
          placeholders: report.placeholders.slice(0, 3).join(t("termSep"))
        });
        placeholderPill.hidden = false;
        placeholderPill.style.display = "";
      } else {
        placeholderPill.textContent = "";
        placeholderPill.hidden = true;
        placeholderPill.style.display = "none";
      }
    }

    const contactPill = document.getElementById("atsContactWarnPill");
    if (contactPill) {
      if (String(text || "").trim() && !report.hasContact) {
        contactPill.className = "pill warn";
        contactPill.textContent = t("atsMissingContactWarn");
        contactPill.hidden = false;
        contactPill.style.display = "";
      } else {
        contactPill.textContent = "";
        contactPill.hidden = true;
        contactPill.style.display = "none";
      }
    }

    return report;
  }

  function syncAtsPreviewIfOpen(resumeText) {
    if (typeof document === "undefined") return;
    const resultSec = document.getElementById("resultSection");
    const atsEl = document.getElementById("atsPreview");
    if (resultSec && !resultSec.hidden && atsEl) {
      renderAtsPreview(atsEl, resumeText);
      renderAtsPreflightBar(resumeText);
    }
  }

  function normalizeResumeVersions(raw) {
    if (!Array.isArray(raw)) return [];
    const out = [];
    const seenIds = new Set();
    const seenNames = new Set();
    for (let i = 0; i < raw.length; i += 1) {
      const item = raw[i];
      if (!item || typeof item !== "object") continue;
      const name = typeof item.name === "string" ? item.name.trim().slice(0, 40) : "";
      const content = typeof item.content === "string" ? item.content.trim() : "";
      if (!name || !content) continue;
      const nameKey = name.toLowerCase();
      if (seenNames.has(nameKey)) continue;
      let id = typeof item.id === "string" ? item.id.trim() : "";
      if (!id) id = "rv_" + i;
      if (seenIds.has(id)) continue;
      seenIds.add(id);
      seenNames.add(nameKey);
      const updatedAt = typeof item.updated_at === "string" ? item.updated_at.trim() : "";
      out.push({
        id,
        name,
        content,
        updated_at: updatedAt
      });
      if (out.length >= MAX_RESUME_VERSIONS) break;
    }
    return out;
  }

  function suggestResumeVersionName(resumeText, lang) {
    const resolvedLang = lang === "en" ? "en" : (lang === "zh" ? "zh" : currentLang);
    const candidate = extractCandidateName(resumeText);
    if (candidate) return candidate.slice(0, 40);

    const raw = String(resumeText || "").trim();
    if (raw) {
      const lines = raw.split(/\r?\n+/).map(x => x.trim()).filter(Boolean);
      for (let i = 0; i < lines.length; i += 1) {
        const line = lines[i];
        if (/^[-=*_]{3,}$/.test(line)) continue;
        let cleaned = line.replace(/^[#>\-\*•·\s]+/, "").trim();
        cleaned = stripInlineMarkdown(cleaned).replace(/^[*_\s]+|[*_\s]+$/g, "").trim();
        if (!cleaned) continue;
        if (/@|https?:|www\.|github\.com|linkedin\.com/i.test(cleaned)) continue;
        if (/^(?:email|e-mail|mail|phone|tel|mobile|wechat|address|location|邮箱|电话|手机|微信|地址)\s*[:：]/i.test(cleaned)) continue;
        const primary = cleaned.split(/\s*(?:\||｜|—|–)\s*/)[0].trim() || cleaned;
        if (primary) return primary.slice(0, 40);
      }
    }

    const now = new Date();
    const pad = n => String(n).padStart(2, "0");
    const stamp = pad(now.getMonth() + 1) + "-" + pad(now.getDate())
      + " " + pad(now.getHours()) + ":" + pad(now.getMinutes());
    return (resolvedLang === "en" ? "Resume " : "简历版本 ") + stamp;
  }

  function upsertResumeVersion(list, name, content) {
    const cleanList = normalizeResumeVersions(list);
    const cleanContent = typeof content === "string" ? content.trim() : "";
    if (!cleanContent) return cleanList;
    const rawName = typeof name === "string" ? name.trim().slice(0, 40) : "";
    const finalName = rawName || suggestResumeVersionName(cleanContent, currentLang);
    const nameKey = finalName.toLowerCase();
    const nowIso = new Date().toISOString();

    const existing = cleanList.find(item => item.name.toLowerCase() === nameKey);
    const rest = cleanList.filter(item => item.name.toLowerCase() !== nameKey);
    const record = {
      id: existing ? existing.id : ("rv_" + Date.now() + "_" + Math.random().toString(36).slice(2, 7)),
      name: finalName,
      content: cleanContent,
      updated_at: nowIso
    };
    return [record, ...rest].slice(0, MAX_RESUME_VERSIONS);
  }

  function deleteResumeVersion(list, id) {
    const cleanList = normalizeResumeVersions(list);
    const targetId = String(id == null ? "" : id).trim();
    if (!targetId) return cleanList;
    return cleanList.filter(item => item.id !== targetId);
  }

  function loadResumeVersions() {
    const raw = storageGet(RESUME_VERSIONS_STORAGE_KEY, "[]");
    try {
      return normalizeResumeVersions(JSON.parse(raw));
    } catch (_) {
      return [];
    }
  }

  function saveResumeVersions(list) {
    const clean = normalizeResumeVersions(list);
    storageSet(RESUME_VERSIONS_STORAGE_KEY, JSON.stringify(clean));
    return clean;
  }

  function renderResumeVersionBar(selectedId) {
    const versions = loadResumeVersions();
    if (typeof document === "undefined") return versions;
    const selectEl = document.getElementById("resumeVersionSelect");
    const deleteBtn = document.getElementById("btnDeleteResumeVersion");
    if (!selectEl) return versions;

    if (selectedId !== undefined) {
      selectedResumeVersionId = String(selectedId || "");
    }
    if (selectedResumeVersionId && !versions.some(v => v.id === selectedResumeVersionId)) {
      selectedResumeVersionId = "";
    }

    selectEl.setAttribute("aria-label", t("resumeVersionSelectAria"));
    selectEl.textContent = "";

    const placeholderOpt = document.createElement("option");
    placeholderOpt.value = "";
    placeholderOpt.textContent = versions.length
      ? t("resumeVersionSelectPlaceholder", { n: versions.length, max: MAX_RESUME_VERSIONS })
      : t("resumeVersionSelectEmpty");
    selectEl.appendChild(placeholderOpt);

    versions.forEach(v => {
      const opt = document.createElement("option");
      opt.value = v.id;
      const ts = v.updated_at ? formatShortTimestamp(v.updated_at).slice(5) : "";
      opt.textContent = ts ? (v.name + " · " + ts) : v.name;
      selectEl.appendChild(opt);
    });

    selectEl.value = selectedResumeVersionId;
    if (deleteBtn) {
      deleteBtn.disabled = !selectedResumeVersionId;
    }
    syncResumeVersionComparePanelIfOpen(versions);
    return versions;
  }

  function rankResumeVersionsForJd(versions, jdText) {
    const cleanJd = typeof jdText === "string" ? jdText.trim() : "";
    if (!cleanJd) return [];
    const cleanVersions = normalizeResumeVersions(versions);
    if (!cleanVersions.length) return [];

    const ranked = cleanVersions.map(v => {
      const analysis = analyzeOffline(v.content, cleanJd);
      const matched = Array.isArray(analysis.matched_keywords) ? analysis.matched_keywords : [];
      const missing = Array.isArray(analysis.missing_keywords) ? analysis.missing_keywords : [];
      return {
        id: v.id,
        name: v.name,
        content: v.content,
        updated_at: v.updated_at || "",
        fit_score: Number(analysis.fit_score) || 0,
        ats_pct: Number(analysis.ats_pct) || 0,
        verdict_level: analysis.verdict_level || "skip",
        matched_count: matched.length,
        missing_count: missing.length,
        missing_keywords: missing.slice(0, 3)
      };
    });

    ranked.sort((a, b) => {
      if (b.fit_score !== a.fit_score) return b.fit_score - a.fit_score;
      if (b.ats_pct !== a.ats_pct) return b.ats_pct - a.ats_pct;
      if (a.missing_count !== b.missing_count) return a.missing_count - b.missing_count;
      const ta = Date.parse(a.updated_at || "");
      const tb = Date.parse(b.updated_at || "");
      if (!Number.isNaN(ta) && !Number.isNaN(tb) && tb !== ta) return tb - ta;
      if (a.updated_at !== b.updated_at) return b.updated_at.localeCompare(a.updated_at);
      return a.name.localeCompare(b.name);
    });

    return ranked;
  }

  function hideResumeVersionComparePanel() {
    if (typeof document === "undefined") return;
    const panel = document.getElementById("resumeVersionComparePanel");
    const toggleBtn = document.getElementById("btnCompareResumeVersions");
    if (panel) {
      panel.hidden = true;
      panel.textContent = "";
    }
    if (toggleBtn) {
      toggleBtn.setAttribute("aria-expanded", "false");
    }
  }

  function renderResumeVersionComparePanel(versionsArg, jdTextArg) {
    if (typeof document === "undefined") return [];
    const panel = document.getElementById("resumeVersionComparePanel");
    const toggleBtn = document.getElementById("btnCompareResumeVersions");
    if (!panel) return [];

    const versions = Array.isArray(versionsArg) ? normalizeResumeVersions(versionsArg) : loadResumeVersions();
    const jEl = document.getElementById("jdInput");
    const jdText = typeof jdTextArg === "string" ? jdTextArg.trim() : (jEl ? String(jEl.value || "").trim() : "");
    const ranked = rankResumeVersionsForJd(versions, jdText);
    if (!ranked.length) {
      hideResumeVersionComparePanel();
      return [];
    }

    panel.textContent = "";
    panel.hidden = false;
    if (toggleBtn) {
      toggleBtn.setAttribute("aria-expanded", "true");
    }

    const header = document.createElement("div");
    header.style.display = "flex";
    header.style.alignItems = "center";
    header.style.justifyContent = "space-between";
    header.style.gap = "8px";
    header.style.flexWrap = "wrap";
    header.style.marginBottom = "8px";
    header.style.maxWidth = "100%";

    const title = document.createElement("div");
    title.style.fontWeight = "700";
    title.style.fontSize = "13px";
    title.style.color = "var(--ink)";
    title.style.minWidth = "0";
    title.textContent = t("resumeVersionCompareTitle", { n: ranked.length });
    header.appendChild(title);

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.id = "btnCloseResumeCompare";
    closeBtn.className = "btn";
    closeBtn.style.padding = "4px 9px";
    closeBtn.style.fontSize = "12px";
    closeBtn.style.whiteSpace = "nowrap";
    closeBtn.textContent = t("btnCloseResumeCompare");
    closeBtn.addEventListener("click", () => hideResumeVersionComparePanel());
    header.appendChild(closeBtn);

    panel.appendChild(header);

    const listEl = document.createElement("div");
    listEl.style.display = "flex";
    listEl.style.flexDirection = "column";
    listEl.style.gap = "8px";
    listEl.style.maxWidth = "100%";

    const sep = currentLang === "en" ? ", " : "、";

    ranked.forEach((item, idx) => {
      const row = document.createElement("div");
      row.dataset.compareVersionId = item.id;
      row.style.display = "flex";
      row.style.alignItems = "flex-start";
      row.style.justifyContent = "space-between";
      row.style.gap = "8px";
      row.style.flexWrap = "wrap";
      row.style.padding = "8px 10px";
      row.style.background = "var(--surface)";
      row.style.border = idx === 0 ? "1px solid var(--emerald)" : "1px solid var(--border)";
      row.style.borderRadius = "10px";
      row.style.maxWidth = "100%";
      row.style.minWidth = "0";

      const info = document.createElement("div");
      info.style.flex = "1 1 180px";
      info.style.minWidth = "0";
      info.style.maxWidth = "100%";

      const topLine = document.createElement("div");
      topLine.style.display = "flex";
      topLine.style.alignItems = "center";
      topLine.style.gap = "6px";
      topLine.style.flexWrap = "wrap";
      topLine.style.minWidth = "0";

      const nameEl = document.createElement("strong");
      nameEl.style.fontSize = "13px";
      nameEl.style.color = "var(--ink)";
      nameEl.style.overflowWrap = "anywhere";
      nameEl.textContent = "#" + (idx + 1) + " " + item.name;
      topLine.appendChild(nameEl);

      if (idx === 0) {
        const bestBadge = document.createElement("span");
        bestBadge.className = "pill ok";
        bestBadge.textContent = t("resumeVersionBestBadge");
        topLine.appendChild(bestBadge);
      }

      info.appendChild(topLine);

      const metricsLine = document.createElement("div");
      metricsLine.style.display = "flex";
      metricsLine.style.alignItems = "center";
      metricsLine.style.gap = "6px";
      metricsLine.style.flexWrap = "wrap";
      metricsLine.style.marginTop = "4px";
      metricsLine.style.minWidth = "0";

      const scorePill = document.createElement("span");
      scorePill.className = item.verdict_level === "strong"
        ? "pill ok"
        : (item.verdict_level === "moderate" ? "pill warn" : "pill miss");
      scorePill.textContent = t("resumeVersionCompareScore", { score: item.fit_score.toFixed(1) });
      metricsLine.appendChild(scorePill);

      const atsPill = document.createElement("span");
      atsPill.className = "pill";
      atsPill.textContent = t("resumeVersionCompareAts", { pct: item.ats_pct });
      metricsLine.appendChild(atsPill);

      info.appendChild(metricsLine);

      const missingLine = document.createElement("div");
      missingLine.style.marginTop = "4px";
      missingLine.style.fontSize = "12px";
      missingLine.style.color = "var(--muted)";
      missingLine.style.overflowWrap = "anywhere";
      missingLine.textContent = item.missing_count > 0
        ? t("resumeVersionCompareMissing", {
            count: item.missing_count,
            keywords: item.missing_keywords.join(sep)
          })
        : t("resumeVersionCompareNoMissing");
      info.appendChild(missingLine);

      row.appendChild(info);

      const loadBtn = document.createElement("button");
      loadBtn.type = "button";
      loadBtn.className = idx === 0 ? "btn btn-primary" : "btn";
      loadBtn.dataset.compareLoadId = item.id;
      loadBtn.style.padding = "5px 10px";
      loadBtn.style.fontSize = "12px";
      loadBtn.style.whiteSpace = "nowrap";
      loadBtn.style.flexShrink = "0";
      loadBtn.textContent = t("btnLoadAndAnalyzeVersion");
      loadBtn.addEventListener("click", async () => {
        const rEl = document.getElementById("resumeInput");
        const jElLive = document.getElementById("jdInput");
        const rvNameEl = document.getElementById("resumeVersionName");
        if (rEl) rEl.value = item.content;
        selectedResumeVersionId = item.id;
        if (rvNameEl) rvNameEl.value = item.name;
        renderResumeVersionBar(item.id);
        updateCounters();
        syncAtsPreviewIfOpen(item.content);
        const liveJd = jElLive ? String(jElLive.value || "").trim() : jdText;
        await runAnalyzeAndRender(item.content, liveJd, true);
        toast(t("toastResumeVersionCompareLoaded", { name: item.name }));
      });
      row.appendChild(loadBtn);

      listEl.appendChild(row);
    });

    panel.appendChild(listEl);
    return ranked;
  }

  function syncResumeVersionComparePanelIfOpen(versionsArg) {
    if (typeof document === "undefined") return;
    const panel = document.getElementById("resumeVersionComparePanel");
    if (!panel || panel.hidden) return;
    renderResumeVersionComparePanel(versionsArg);
  }

  function normalizeAtsPreset(preset) {
    const clean = String(preset || "").trim().toLowerCase();
    return ATS_PRESETS.includes(clean) ? clean : "classic";
  }

  function applyAtsPreset(preset, persist) {
    const normalized = normalizeAtsPreset(preset);
    currentAtsPreset = normalized;
    if (persist !== false) {
      storageSet(ATS_PRESET_STORAGE_KEY, normalized);
    }
    if (typeof document !== "undefined") {
      const previewEl = document.getElementById("atsPreview");
      if (previewEl) {
        ATS_PRESETS.forEach(p => previewEl.classList.remove("preset-" + p));
        previewEl.classList.add("preset-" + normalized);
      }
      document.querySelectorAll("[data-ats-preset]").forEach(btn => {
        const isActive = btn.getAttribute("data-ats-preset") === normalized;
        btn.setAttribute("aria-pressed", String(isActive));
        btn.classList.toggle("btn-primary", isActive);
      });
      renderAtsPreflightBar();
    }
    return normalized;
  }

  function mountAtsPresetBar() {
    if (typeof document === "undefined") return;
    const previewEl = document.getElementById("atsPreview");
    if (!previewEl || !previewEl.parentNode) return;
    if (!document.getElementById("atsPresetBar")) {
      const bar = document.createElement("div");
      bar.id = "atsPresetBar";
      bar.className = "ats-preset-bar no-print";
      bar.setAttribute("role", "group");
      bar.setAttribute("aria-label", t("atsPresetGroupAria"));

      const label = document.createElement("span");
      label.className = "ats-preset-label";
      label.setAttribute("data-i18n", "atsPresetLabel");
      label.textContent = t("atsPresetLabel");
      bar.appendChild(label);

      const presetI18nMap = {
        classic: "atsPresetClassic",
        modern: "atsPresetModern",
        compact: "atsPresetCompact"
      };
      ATS_PRESETS.forEach(preset => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn";
        btn.setAttribute("data-ats-preset", preset);
        btn.setAttribute("aria-pressed", "false");
        btn.setAttribute("data-i18n", presetI18nMap[preset]);
        btn.textContent = t(presetI18nMap[preset]);
        btn.addEventListener("click", () => applyAtsPreset(preset, true));
        bar.appendChild(btn);
      });

      previewEl.parentNode.insertBefore(bar, previewEl);
    }
    const savedPreset = storageGet(ATS_PRESET_STORAGE_KEY, "classic");
    applyAtsPreset(savedPreset, false);
  }

  function applyLanguage(lang, persist) {
    currentLang = lang === "en" ? "en" : "zh";
    if (persist !== false) {
      storageSet(LANG_STORAGE_KEY, currentLang);
    }
    document.documentElement.lang = currentLang === "en" ? "en" : "zh-CN";
    document.title = t("pageTitle");

    const toggleBtn = document.getElementById("btnLangToggle");
    if (toggleBtn) {
      toggleBtn.textContent = t("langToggleLabel");
      toggleBtn.setAttribute("aria-label", t("langToggleAria"));
    }

    document.querySelectorAll("[data-i18n]").forEach(el => {
      const key = el.getAttribute("data-i18n");
      if (key) el.textContent = t(key);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach(el => {
      const key = el.getAttribute("data-i18n-placeholder");
      if (key) el.setAttribute("placeholder", t(key));
    });

    const byokPanel = document.getElementById("byokConfigPanel");
    const byokToggle = document.getElementById("btnToggleByokConfig");
    if (byokPanel && byokToggle) {
      byokToggle.textContent = byokPanel.hidden ? t("btnByokConfig") : t("btnByokConfigClose");
    }

    const atsPresetBar = document.getElementById("atsPresetBar");
    if (atsPresetBar) {
      atsPresetBar.setAttribute("aria-label", t("atsPresetGroupAria"));
    }

    const resultTabsBar = document.getElementById("resultWorkspaceTabs");
    if (resultTabsBar) {
      resultTabsBar.setAttribute("aria-label", t("resultTabsAria"));
      if (typeof resultTabsBar.querySelectorAll === "function") {
        resultTabsBar.querySelectorAll("[data-result-tab]").forEach(btn => {
          const tabKey = btn.getAttribute("data-result-tab");
          const i18nKey = RESULT_TAB_I18N_MAP[tabKey];
          if (i18nKey) btn.textContent = t(i18nKey);
        });
      }
    }

    updateCounters();
    refreshPlanBadge();
    if (lastAnalysis && !document.getElementById("resultSection").hidden) {
      renderResult(lastAnalysis.res, lastAnalysis.resumeText, lastAnalysis.jdText);
      const rElLive = document.getElementById("resumeInput");
      if (rElLive && rElLive.value.trim() !== lastAnalysis.resumeText) {
        renderAtsPreview(document.getElementById("atsPreview"), rElLive.value);
        renderAtsPreflightBar(rElLive.value);
      }
    } else {
      updateInterviewHeaderControls();
    }
    renderScoreDelta();
    if (lastStarRewrites.length) {
      renderStarRewrites(lastStarRewrites, lastStarMode);
    }
    updateCoverLetterToneButtons();
    updateCoverLetterBadge();
    if (lastCoverLetterGenerated && lastCoverLetterMode === "offline" && !coverLetterUserEdited) {
      const rEl = document.getElementById("resumeInput");
      const jEl = document.getElementById("jdInput");
      const clOut = document.getElementById("coverLetterOutput");
      if (rEl && jEl && clOut && rEl.value.trim() && jEl.value.trim()) {
        const analysis = (lastAnalysis && lastAnalysis.res && lastAnalysis.resumeText === rEl.value.trim() && lastAnalysis.jdText === jEl.value.trim())
          ? lastAnalysis.res
          : analyzeOffline(rEl.value.trim(), jEl.value.trim());
        clOut.value = generateOfflineCoverLetter(rEl.value, jEl.value, analysis, {
          lang: currentLang,
          tone: currentCoverLetterTone
        });
      }
    }
    renderTracker();
    renderResumeVersionBar();
    renderAtsPreflightBar();
  }

  function registerPwaServiceWorker() {
    try {
      if (typeof location === "undefined" || String(location.protocol || "").toLowerCase() === "file:") {
        return;
      }
      if (typeof navigator !== "undefined" && navigator && navigator.serviceWorker && typeof navigator.serviceWorker.register === "function") {
        navigator.serviceWorker.register("./sw.js").catch(() => {});
      }
    } catch (_) {}
  }

  function mountPwaInstallButton() {
    if (typeof document === "undefined") return null;
    let btn = document.getElementById("btnInstallApp");
    if (btn) return btn;
    const actions = typeof document.querySelector === "function" ? document.querySelector(".top-actions") : null;
    if (!actions || typeof actions.appendChild !== "function") return null;
    btn = document.createElement("button");
    btn.type = "button";
    btn.id = "btnInstallApp";
    btn.className = "btn";
    btn.setAttribute("data-i18n", "btnInstallApp");
    btn.textContent = t("btnInstallApp");
    btn.addEventListener("click", async () => {
      if (!deferredInstallPrompt) return;
      const promptEv = deferredInstallPrompt;
      deferredInstallPrompt = null;
      try {
        await promptEv.prompt();
        const choice = promptEv.userChoice ? await promptEv.userChoice : null;
        if (choice && choice.outcome === "accepted") {
          toast(t("toastInstallAccepted"));
        }
      } catch (_) {}
      if (btn && btn.parentNode && typeof btn.parentNode.removeChild === "function") {
        btn.parentNode.removeChild(btn);
      }
    });
    const licenseBtn = document.getElementById("btnOpenLicense");
    if (licenseBtn && licenseBtn.parentNode === actions && typeof actions.insertBefore === "function") {
      actions.insertBefore(btn, licenseBtn);
    } else {
      actions.appendChild(btn);
    }
    return btn;
  }

  function initPwaInstallPrompt() {
    if (typeof window === "undefined" || typeof window.addEventListener !== "function") return;
    window.addEventListener("beforeinstallprompt", e => {
      if (!e || typeof e.preventDefault !== "function") return;
      e.preventDefault();
      deferredInstallPrompt = e;
      mountPwaInstallButton();
    });
    window.addEventListener("appinstalled", () => {
      deferredInstallPrompt = null;
      const btn = typeof document !== "undefined" ? document.getElementById("btnInstallApp") : null;
      if (btn && btn.parentNode && typeof btn.parentNode.removeChild === "function") {
        btn.parentNode.removeChild(btn);
      }
    });
  }

  if (typeof document !== "undefined") {
    document.addEventListener("DOMContentLoaded", () => {
      registerPwaServiceWorker();
      initPwaInstallPrompt();
      const rEl = document.getElementById("resumeInput");
      const jEl = document.getElementById("jdInput");
      rEl.value = storageGet("offerforge_draft_resume", "");
      jEl.value = storageGet("offerforge_draft_jd", "");

      const byokProviderEl = document.getElementById("byokProvider");
      const byokBaseUrlEl = document.getElementById("byokBaseUrl");
      const byokModelEl = document.getElementById("byokModel");
      const byokApiKeyEl = document.getElementById("byokApiKey");
      if (byokProviderEl && byokBaseUrlEl && byokModelEl && byokApiKeyEl) {
        const savedByok = loadByokConfig();
        byokProviderEl.value = savedByok.provider;
        byokBaseUrlEl.value = savedByok.baseUrl;
        byokModelEl.value = savedByok.model;
        byokApiKeyEl.value = savedByok.apiKey;

        byokProviderEl.addEventListener("change", () => {
          const preset = BYOK_PROVIDERS[byokProviderEl.value] || BYOK_PROVIDERS.deepseek;
          byokBaseUrlEl.value = preset.baseUrl;
          byokModelEl.value = preset.model;
          saveByokConfig({
            provider: byokProviderEl.value,
            baseUrl: preset.baseUrl,
            model: preset.model
          });
        });
        byokBaseUrlEl.addEventListener("input", () => saveByokConfig({ baseUrl: byokBaseUrlEl.value.trim() }));
        byokModelEl.addEventListener("input", () => saveByokConfig({ model: byokModelEl.value.trim() }));
        byokApiKeyEl.addEventListener("input", () => saveByokConfig({ apiKey: byokApiKeyEl.value.trim() }));
      }

      const byokToggleBtn = document.getElementById("btnToggleByokConfig");
      const byokPanel = document.getElementById("byokConfigPanel");
      if (byokToggleBtn && byokPanel) {
        byokToggleBtn.addEventListener("click", () => {
          const nextHidden = !byokPanel.hidden;
          byokPanel.hidden = nextHidden;
          byokToggleBtn.setAttribute("aria-expanded", String(!nextHidden));
          byokToggleBtn.textContent = nextHidden ? t("btnByokConfig") : t("btnByokConfigClose");
        });
      }

      mountAtsPresetBar();
      mountAtsPreflightBar();
      mountResultWorkspaceTabs();

      const savedLang = storageGet(LANG_STORAGE_KEY, "zh");
      applyLanguage(savedLang === "en" ? "en" : "zh", false);

      rEl.addEventListener("input", () => {
        updateCounters();
        syncAtsPreviewIfOpen(rEl.value);
      });
      jEl.addEventListener("input", () => {
        updateCounters();
        if (!String(jEl.value || "").trim()) {
          hideResumeVersionComparePanel();
        }
      });

      const handleAnalyzeShortcut = e => {
        if (!e) return;
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
          if (typeof e.preventDefault === "function") e.preventDefault();
          const analyzeBtn = document.getElementById("btnAnalyze");
          if (analyzeBtn && typeof analyzeBtn.click === "function") {
            analyzeBtn.click();
          }
        }
      };
      rEl.addEventListener("keydown", handleAnalyzeShortcut);
      jEl.addEventListener("keydown", handleAnalyzeShortcut);

      const rvSelectEl = document.getElementById("resumeVersionSelect");
      const rvNameEl = document.getElementById("resumeVersionName");
      const btnSaveRv = document.getElementById("btnSaveResumeVersion");
      const btnCompareRv = document.getElementById("btnCompareResumeVersions");
      const btnDeleteRv = document.getElementById("btnDeleteResumeVersion");

      const handleSaveResumeVersion = () => {
        const content = rEl.value.trim();
        if (!content) {
          toast(t("toastResumeVersionNeedContent"));
          return;
        }
        const rawName = rvNameEl ? rvNameEl.value.trim() : "";
        const finalName = (rawName || suggestResumeVersionName(content, currentLang)).slice(0, 40);
        const prev = loadResumeVersions();
        const existed = prev.some(v => v.name.toLowerCase() === finalName.toLowerCase());
        const next = saveResumeVersions(upsertResumeVersion(prev, finalName, content));
        const saved = next[0] || null;
        selectedResumeVersionId = saved ? saved.id : "";
        if (rvNameEl) rvNameEl.value = saved ? saved.name : finalName;
        renderResumeVersionBar(selectedResumeVersionId);
        toast(t(existed ? "toastResumeVersionUpdated" : "toastResumeVersionSaved", { name: saved ? saved.name : finalName }));
      };

      if (btnSaveRv) {
        btnSaveRv.addEventListener("click", handleSaveResumeVersion);
      }
      if (btnCompareRv) {
        btnCompareRv.addEventListener("click", () => {
          const jdText = jEl ? String(jEl.value || "").trim() : "";
          if (!jdText) {
            hideResumeVersionComparePanel();
            toast(t("toastResumeVersionCompareNeedJd"));
            return;
          }
          const versions = loadResumeVersions();
          if (!versions.length) {
            hideResumeVersionComparePanel();
            toast(t("toastResumeVersionCompareNeedVersions"));
            return;
          }
          renderResumeVersionComparePanel(versions, jdText);
        });
      }
      if (rvNameEl) {
        rvNameEl.addEventListener("keydown", e => {
          if (e.key === "Enter") {
            e.preventDefault();
            handleSaveResumeVersion();
          }
        });
      }
      if (rvSelectEl) {
        rvSelectEl.addEventListener("change", () => {
          const id = rvSelectEl.value;
          selectedResumeVersionId = id;
          if (!id) {
            if (btnDeleteRv) btnDeleteRv.disabled = true;
            return;
          }
          const versions = loadResumeVersions();
          const target = versions.find(v => v.id === id);
          if (!target) {
            renderResumeVersionBar("");
            return;
          }
          rEl.value = target.content;
          if (rvNameEl) rvNameEl.value = target.name;
          if (btnDeleteRv) btnDeleteRv.disabled = false;
          updateCounters();
          syncAtsPreviewIfOpen(target.content);
          toast(t("toastResumeVersionLoaded", { name: target.name }));
        });
      }
      if (btnDeleteRv) {
        btnDeleteRv.addEventListener("click", () => {
          const id = rvSelectEl ? rvSelectEl.value : selectedResumeVersionId;
          if (!id) {
            toast(t("toastResumeVersionSelectFirst"));
            return;
          }
          const prev = loadResumeVersions();
          const target = prev.find(v => v.id === id);
          if (!target) {
            renderResumeVersionBar("");
            return;
          }
          saveResumeVersions(deleteResumeVersion(prev, id));
          selectedResumeVersionId = "";
          if (rvNameEl && rvNameEl.value.trim() === target.name) {
            rvNameEl.value = "";
          }
          renderResumeVersionBar("");
          toast(t("toastResumeVersionDeleted", { name: target.name }));
        });
      }

      const importLocalTextFile = (file, targetEl, isResume) => {
        if (!file || !targetEl) return;
        const check = validateImportFileMeta(file.name, file.size);
        if (!check.ok) {
          toast(t(check.errorKey));
          return;
        }
        const reader = new FileReader();
        reader.onload = () => {
          const cleaned = normalizeImportedText(reader.result);
          if (!cleaned) {
            toast(t("toastImportEmpty"));
            return;
          }
          targetEl.value = cleaned;
          updateCounters();
          if (isResume) syncAtsPreviewIfOpen(cleaned);
          toast(t("toastImportSuccess", { name: file.name }));
        };
        reader.onerror = () => {
          toast(t("toastImportReadError"));
        };
        reader.readAsText(file, "UTF-8");
      };

      function resetDraftAnalysisState(isResume) {
        lastAnalysis = null;
        lastScoreDelta = null;
        lastStarRewrites = [];
        shareBaseline = null;
        interviewPracticedIds.clear();
        interviewExpandedIds.clear();
        interviewNotesMap = {};
        renderScoreDelta();
        renderStarRewrites([], "offline");
        renderShareCardStudio(null, "");
        resetCoverLetterStudio();
        const resultSec = document.getElementById("resultSection");
        if (resultSec) resultSec.hidden = true;
        if (isResume) {
          const preview = document.getElementById("atsPreview");
          if (preview) renderAtsPreview(preview, "");
          renderAtsPreflightBar("");
        } else {
          hideResumeVersionComparePanel();
        }
      }

      const bindImportAndClear = ({ btnImportId, fileInputId, btnClearId, textareaEl, isResume }) => {
        const btnImport = document.getElementById(btnImportId);
        const fileInput = document.getElementById(fileInputId);
        const btnClear = document.getElementById(btnClearId);
        if (btnImport && fileInput) {
          btnImport.addEventListener("click", () => fileInput.click());
          fileInput.addEventListener("change", () => {
            const file = fileInput.files && fileInput.files[0];
            if (file) importLocalTextFile(file, textareaEl, isResume);
            fileInput.value = "";
          });
        }
        if (btnClear && textareaEl) {
          btnClear.addEventListener("click", () => {
            textareaEl.value = "";
            updateCounters();
            resetDraftAnalysisState(isResume);
            toast(t(isResume ? "toastClearedResume" : "toastClearedJd"));
          });
        }
        if (textareaEl) {
          const setDropHighlight = active => {
            textareaEl.style.borderColor = active ? "var(--emerald)" : "";
            textareaEl.style.backgroundColor = active ? "var(--emerald-soft)" : "";
          };
          textareaEl.addEventListener("dragover", e => {
            e.preventDefault();
            setDropHighlight(true);
          });
          textareaEl.addEventListener("dragleave", () => {
            setDropHighlight(false);
          });
          textareaEl.addEventListener("drop", e => {
            e.preventDefault();
            setDropHighlight(false);
            const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
            if (file) importLocalTextFile(file, textareaEl, isResume);
          });
        }
      };

      bindImportAndClear({
        btnImportId: "btnImportResume",
        fileInputId: "resumeFileInput",
        btnClearId: "btnClearResume",
        textareaEl: rEl,
        isResume: true
      });
      bindImportAndClear({
        btnImportId: "btnImportJd",
        fileInputId: "jdFileInput",
        btnClearId: "btnClearJd",
        textareaEl: jEl,
        isResume: false
      });

      const langBtn = document.getElementById("btnLangToggle");
      if (langBtn) {
        langBtn.addEventListener("click", () => {
          applyLanguage(currentLang === "zh" ? "en" : "zh", true);
        });
      }

      document.getElementById("btnSample").addEventListener("click", () => {
        rEl.value = currentLang === "en" ? SAMPLE_RESUME_EN : SAMPLE_RESUME;
        jEl.value = currentLang === "en" ? SAMPLE_JD_EN : SAMPLE_JD;
        lastScoreDelta = null;
        shareBaseline = null;
        interviewPracticedIds.clear();
        interviewExpandedIds.clear();
        interviewNotesMap = {};
        renderScoreDelta();
        renderStarRewrites([], "offline");
        resetCoverLetterStudio();
        updateCounters();
        renderResult(analyzeOffline(rEl.value, jEl.value), rEl.value, jEl.value);
        toast(t("toastSampleLoaded"));
      });

      document.getElementById("btnAnalyze").addEventListener("click", async () => {
        const r = rEl.value.trim();
        const j = jEl.value.trim();
        if (!r || !j) {
          toast(t("toastNeedBoth"));
          return;
        }
        const prevJdKey = lastAnalysis && lastAnalysis.jdText ? normalizeJdKey(lastAnalysis.jdText) : "";
        const nextJdKey = normalizeJdKey(j);
        const isSameJd = Boolean(prevJdKey && nextJdKey && prevJdKey === nextJdKey);
        lastScoreDelta = null;
        if (!isSameJd) {
          interviewPracticedIds.clear();
          interviewNotesMap = {};
        }
        interviewExpandedIds.clear();
        renderScoreDelta();
        renderStarRewrites([], "offline");
        resetCoverLetterStudio();
        await runAnalyzeAndRender(r, j, false);
      });

      const btnToggleAllFlashcards = document.getElementById("btnToggleAllFlashcards");
      if (btnToggleAllFlashcards) {
        btnToggleAllFlashcards.addEventListener("click", () => {
          const cards = lastInterviewFlashcards.length
            ? lastInterviewFlashcards
            : (lastAnalysis && lastAnalysis.res ? buildInterviewFlashcards(lastAnalysis.res, currentLang) : []);
          if (!cards.length) return;
          const allExpanded = cards.every(c => interviewExpandedIds.has(c.id));
          if (allExpanded) {
            interviewExpandedIds.clear();
          } else {
            cards.forEach(c => interviewExpandedIds.add(c.id));
          }
          if (lastAnalysis && lastAnalysis.res) {
            renderInterviewFlashcards(lastAnalysis.res);
          } else {
            updateInterviewHeaderControls();
          }
        });
      }

      const getCurrentInterviewExportBundle = () => {
        const cards = lastInterviewFlashcards.length
          ? lastInterviewFlashcards
          : (lastAnalysis && lastAnalysis.res ? buildInterviewFlashcards(lastAnalysis.res, currentLang) : []);
        if (!cards.length) return null;
        const jdText = (lastAnalysis && lastAnalysis.jdText) || (jEl ? jEl.value : "");
        const roleTitle = extractRoleTitleFromJd(jdText) || "";
        const markdown = formatInterviewPrepMarkdown(cards, interviewNotesMap, {
          lang: currentLang,
          roleTitle,
          practicedIds: interviewPracticedIds
        });
        const filename = formatInterviewPrepFilename(roleTitle, currentLang);
        return { cards, roleTitle, markdown, filename };
      };

      const btnCopyAllFlashcards = document.getElementById("btnCopyAllFlashcards");
      if (btnCopyAllFlashcards) {
        btnCopyAllFlashcards.addEventListener("click", () => {
          const bundle = getCurrentInterviewExportBundle();
          if (!bundle) return;
          copyTextToClipboard(bundle.markdown).then(ok => {
            toast(ok ? t("toastAllFlashcardsCopied") : t("toastFlashcardCopyFail"));
          });
        });
      }

      const btnExportInterviewPrep = document.getElementById("btnExportInterviewPrep");
      if (btnExportInterviewPrep) {
        btnExportInterviewPrep.addEventListener("click", () => {
          const bundle = getCurrentInterviewExportBundle();
          if (!bundle) return;
          downloadMarkdownFile(bundle.markdown, bundle.filename, () => {
            toast(t("toastInterviewPrepExported"));
          });
        });
      }

      const runOfflineStar = toastKey => {
        const r = rEl.value.trim();
        const j = jEl.value.trim();
        if (!r) { toast(t("toastStarNeedResume")); return; }
        const analysis = (lastAnalysis && lastAnalysis.res && lastAnalysis.resumeText === r && lastAnalysis.jdText === j)
          ? lastAnalysis.res
          : analyzeOffline(r, j);
        const items = generateOfflineStarRewrites(
          r,
          analysis.missing_keywords || [],
          currentLang,
          analysis.weak_bullets
        );
        renderStarRewrites(items, "offline");
        if (!items.length) {
          toast(t("toastStarEmpty"));
        } else {
          toast(t(toastKey || "toastStarOfflineDone", { count: items.length }));
        }
      };

      const btnStarOffline = document.getElementById("btnStarOffline");
      if (btnStarOffline) {
        btnStarOffline.addEventListener("click", () => runOfflineStar("toastStarOfflineDone"));
      }

      const btnStarByok = document.getElementById("btnStarByok");
      if (btnStarByok) {
        btnStarByok.addEventListener("click", async () => {
          const r = rEl.value.trim();
          const j = jEl.value.trim();
          if (!r) { toast(t("toastStarNeedResume")); return; }
          const analysis = (lastAnalysis && lastAnalysis.res && lastAnalysis.resumeText === r && lastAnalysis.jdText === j)
            ? lastAnalysis.res
            : analyzeOffline(r, j);
          const cfg = readByokConfigFromDom();
          saveByokConfig(cfg);

          btnStarByok.disabled = true;
          btnStarByok.textContent = t("btnStarByokLoading");
          try {
            const items = await requestByokStarRewrites(
              r,
              j,
              analysis.missing_keywords || [],
              currentLang,
              cfg
            );
            renderStarRewrites(items, "byok");
            toast(t("toastStarByokDone", { count: items.length }));
          } catch (err) {
            const fallbackKey = (err && err.code === "MISSING_KEY")
              ? "toastByokFallbackNoKey"
              : "toastByokFallbackError";
            runOfflineStar(fallbackKey);
          } finally {
            btnStarByok.disabled = false;
            btnStarByok.textContent = t("btnStarByok");
          }
        });
      }

      const btnDownloadShareCard = document.getElementById("btnDownloadShareCard");
      if (btnDownloadShareCard) {
        btnDownloadShareCard.addEventListener("click", () => {
          if (!lastAnalysis || !lastAnalysis.res) {
            toast(t("toastShareNeedAnalysis"));
            return;
          }
          const model = buildShareCardModel(lastAnalysis.res, shareBaseline, {
            lang: currentLang,
            jdText: lastAnalysis.jdText
          });
          if (!model || !exportShareCardPng(model)) {
            toast(t("toastSharePngFail"));
          }
        });
      }

      const btnCopyShareSummary = document.getElementById("btnCopyShareSummary");
      if (btnCopyShareSummary) {
        btnCopyShareSummary.addEventListener("click", () => {
          if (!lastAnalysis || !lastAnalysis.res) {
            toast(t("toastShareNeedAnalysis"));
            return;
          }
          const model = buildShareCardModel(lastAnalysis.res, shareBaseline, {
            lang: currentLang,
            jdText: lastAnalysis.jdText
          });
          const summary = formatShareSummaryText(model, currentLang);
          if (!summary) {
            toast(t("toastShareNeedAnalysis"));
            return;
          }
          copyTextToClipboard(summary).then(ok => {
            toast(ok ? t("toastShareSummaryCopied") : t("toastShareSummaryCopyFail"));
          });
        });
      }

      const btnResetShareBaseline = document.getElementById("btnResetShareBaseline");
      if (btnResetShareBaseline) {
        btnResetShareBaseline.addEventListener("click", () => {
          if (!lastAnalysis || !lastAnalysis.res) {
            toast(t("toastShareNeedAnalysis"));
            return;
          }
          shareBaseline = createShareBaseline(lastAnalysis.jdText, lastAnalysis.res);
          renderShareCardStudio(lastAnalysis.res, lastAnalysis.jdText);
          toast(t("toastShareBaselineReset"));
        });
      }

      const coverLetterOutput = document.getElementById("coverLetterOutput");
      if (coverLetterOutput) {
        coverLetterOutput.addEventListener("input", () => {
          coverLetterUserEdited = true;
        });
      }

      const runOfflineCoverLetter = toastKey => {
        const r = rEl.value.trim();
        const j = jEl.value.trim();
        if (!r || !j) {
          toast(t("toastCoverLetterNeedBoth"));
          return;
        }
        const analysis = (lastAnalysis && lastAnalysis.res && lastAnalysis.resumeText === r && lastAnalysis.jdText === j)
          ? lastAnalysis.res
          : analyzeOffline(r, j);
        const letter = generateOfflineCoverLetter(r, j, analysis, {
          lang: currentLang,
          tone: currentCoverLetterTone
        });
        if (coverLetterOutput) coverLetterOutput.value = letter;
        lastCoverLetterMode = "offline";
        lastCoverLetterGenerated = Boolean(letter);
        coverLetterUserEdited = false;
        updateCoverLetterBadge();
        if (toastKey) toast(t(toastKey));
      };

      const coverLetterToneBar = document.getElementById("coverLetterToneBar");
      if (coverLetterToneBar) {
        coverLetterToneBar.addEventListener("click", e => {
          const btn = e.target && e.target.closest ? e.target.closest("[data-cl-tone]") : null;
          if (!btn) return;
          const nextTone = btn.getAttribute("data-cl-tone") || "professional";
          if (!COVER_LETTER_TONES.includes(nextTone)) return;
          currentCoverLetterTone = nextTone;
          updateCoverLetterToneButtons();
          if (lastCoverLetterGenerated && lastCoverLetterMode === "offline" && !coverLetterUserEdited && rEl.value.trim() && jEl.value.trim()) {
            runOfflineCoverLetter(null);
          }
        });
      }

      const btnCoverLetterOffline = document.getElementById("btnCoverLetterOffline");
      if (btnCoverLetterOffline) {
        btnCoverLetterOffline.addEventListener("click", () => {
          runOfflineCoverLetter("toastCoverLetterOfflineDone");
        });
      }

      const btnCoverLetterByok = document.getElementById("btnCoverLetterByok");
      if (btnCoverLetterByok) {
        btnCoverLetterByok.addEventListener("click", async () => {
          const r = rEl.value.trim();
          const j = jEl.value.trim();
          if (!r || !j) {
            toast(t("toastCoverLetterNeedBoth"));
            return;
          }
          const analysis = (lastAnalysis && lastAnalysis.res && lastAnalysis.resumeText === r && lastAnalysis.jdText === j)
            ? lastAnalysis.res
            : analyzeOffline(r, j);
          const cfg = readByokConfigFromDom();
          saveByokConfig(cfg);

          btnCoverLetterByok.disabled = true;
          btnCoverLetterByok.textContent = t("btnCoverLetterByokLoading");
          try {
            const letter = await requestByokCoverLetter(
              r,
              j,
              analysis,
              currentLang,
              currentCoverLetterTone,
              cfg
            );
            if (coverLetterOutput) coverLetterOutput.value = letter;
            lastCoverLetterMode = "byok";
            lastCoverLetterGenerated = true;
            coverLetterUserEdited = false;
            updateCoverLetterBadge();
            toast(t("toastCoverLetterByokDone"));
          } catch (err) {
            const fallbackKey = (err && err.code === "MISSING_KEY")
              ? "toastCoverLetterByokFallbackNoKey"
              : "toastCoverLetterByokFallbackError";
            runOfflineCoverLetter(fallbackKey);
          } finally {
            btnCoverLetterByok.disabled = false;
            btnCoverLetterByok.textContent = t("btnCoverLetterByok");
          }
        });
      }

      const btnCopyCoverLetter = document.getElementById("btnCopyCoverLetter");
      if (btnCopyCoverLetter) {
        btnCopyCoverLetter.addEventListener("click", () => {
          const text = coverLetterOutput ? coverLetterOutput.value.trim() : "";
          if (!text) {
            toast(t("toastCoverLetterEmpty"));
            return;
          }
          copyTextToClipboard(text).then(ok => {
            toast(ok ? t("toastCoverLetterCopied") : t("toastCoverLetterCopyFail"));
          });
        });
      }

      const btnDownloadCoverLetter = document.getElementById("btnDownloadCoverLetter");
      if (btnDownloadCoverLetter) {
        btnDownloadCoverLetter.addEventListener("click", () => {
          const text = coverLetterOutput ? coverLetterOutput.value.trim() : "";
          if (!text) {
            toast(t("toastCoverLetterEmpty"));
            return;
          }
          const roleTitle = extractRoleTitleFromJd(jEl.value);
          const filename = formatCoverLetterFilename(roleTitle, currentLang);
          downloadTextFile(text, filename, () => {
            toast(t("toastCoverLetterDownloaded", { name: filename }));
          });
        });
      }

      const licenseModal = document.getElementById("licenseModal");
      const licenseInput = document.getElementById("licenseInput");
      const openLicenseModal = () => {
        if (!licenseModal) return;
        licenseModal.classList.add("open");
        if (licenseInput && typeof licenseInput.focus === "function") {
          licenseInput.focus();
        }
      };
      const closeLicenseModal = () => {
        if (!licenseModal) return;
        licenseModal.classList.remove("open");
      };
      const submitLicenseKey = () => {
        const v = verifyLicenseOffline(licenseInput ? licenseInput.value : "");
        if (!v.ok) { toast(v.error); return; }
        storageSet("offerforge_pro_key", v.key);
        refreshPlanBadge();
        closeLicenseModal();
        toast(t("toastLicenseActivated", { tier: v.tier }));
      };

      document.getElementById("btnPrintPdf").addEventListener("click", () => {
        triggerAtsPdfExport(openLicenseModal);
      });

      const btnSaveToTracker = document.getElementById("btnSaveToTracker");
      if (btnSaveToTracker) {
        btnSaveToTracker.addEventListener("click", () => {
          const r = rEl.value.trim();
          const j = jEl.value.trim();
          const analysis = (lastAnalysis && lastAnalysis.res && lastAnalysis.resumeText === r && lastAnalysis.jdText === j)
            ? lastAnalysis.res
            : (r && j ? analyzeOffline(r, j) : null);
          if (!analysis) {
            toast(t("toastTrackerNeedAnalysis"));
            return;
          }
          const rec = createTrackerRecord(j, analysis, "saved");
          saveTrackerItems(upsertTrackerItem(loadTrackerItems(), rec));
          renderTracker();
          toast(t("toastTrackerSaved", { role: rec.roleTitle }));
        });
      }

      const trackerFilterBar = document.getElementById("trackerFilterBar");
      if (trackerFilterBar) {
        trackerFilterBar.addEventListener("click", e => {
          const btn = e.target && e.target.closest ? e.target.closest("[data-tracker-filter]") : null;
          if (!btn) return;
          currentTrackerFilter = btn.getAttribute("data-tracker-filter") || "all";
          renderTracker();
        });
      }

      const btnExportLocalBackup = document.getElementById("btnExportLocalBackup");
      if (btnExportLocalBackup) {
        btnExportLocalBackup.addEventListener("click", () => {
          const payload = buildLocalBackupPayload();
          const dateTag = new Date().toISOString().slice(0, 10);
          downloadJsonFile(JSON.stringify(payload, null, 2), "offerforge-backup-" + dateTag + ".json", () => {
            toast(t("toastLocalBackupExported", {
              versions: payload.resume_versions.length,
              tracker: payload.tracker_items.length
            }));
          });
        });
      }

      const btnImportLocalBackup = document.getElementById("btnImportLocalBackup");
      const localBackupFileInput = document.getElementById("localBackupFileInput");
      if (btnImportLocalBackup && localBackupFileInput) {
        btnImportLocalBackup.addEventListener("click", () => {
          localBackupFileInput.value = "";
          localBackupFileInput.click();
        });
        localBackupFileInput.addEventListener("change", () => {
          const files = localBackupFileInput.files;
          const file = files && files[0] ? files[0] : null;
          if (!file) return;
          if (typeof file.size === "number" && file.size > MAX_BACKUP_FILE_BYTES) {
            toast(t("toastLocalBackupTooLarge"));
            localBackupFileInput.value = "";
            return;
          }
          const applyRawBackup = rawText => {
            const parsed = parseAndValidateBackupJson(rawText);
            if (!parsed.ok) {
              toast(t(parsed.error === "too_large" ? "toastLocalBackupTooLarge" : "toastLocalBackupInvalid"));
              localBackupFileInput.value = "";
              return;
            }
            const currentState = buildLocalBackupPayload();
            const merged = mergeLocalBackupData(currentState, parsed.payload);
            saveResumeVersions(merged.resume_versions);
            saveTrackerItems(merged.tracker_items);
            storageSet("offerforge_draft_resume", merged.drafts.resume);
            storageSet("offerforge_draft_jd", merged.drafts.jd);
            if (rEl && !rEl.value.trim() && merged.drafts.resume.trim()) {
              rEl.value = merged.drafts.resume;
            }
            if (jEl && !jEl.value.trim() && merged.drafts.jd.trim()) {
              jEl.value = merged.drafts.jd;
            }
            renderResumeVersionBar(selectedResumeVersionId);
            renderTracker();
            updateCounters();
            if (rEl) syncAtsPreviewIfOpen(rEl.value);
            localBackupFileInput.value = "";
            toast(t("toastLocalBackupImported", {
              versions: merged.addedVersions,
              tracker: merged.addedTracker,
              drafts: merged.restoredDrafts
            }));
          };

          if (typeof file.text === "function") {
            file.text().then(applyRawBackup, () => {
              toast(t("toastLocalBackupInvalid"));
              localBackupFileInput.value = "";
            });
          } else if (typeof FileReader !== "undefined") {
            const reader = new FileReader();
            reader.onload = () => applyRawBackup(typeof reader.result === "string" ? reader.result : "");
            reader.onerror = () => {
              toast(t("toastLocalBackupInvalid"));
              localBackupFileInput.value = "";
            };
            reader.readAsText(file, "utf-8");
          } else {
            toast(t("toastLocalBackupInvalid"));
            localBackupFileInput.value = "";
          }
        });
      }

      const btnExportTrackerCsv = document.getElementById("btnExportTrackerCsv");
      if (btnExportTrackerCsv) {
        btnExportTrackerCsv.addEventListener("click", () => {
          const visible = filterTrackerItems(loadTrackerItems(), currentTrackerFilter);
          if (!visible.length) {
            toast(t("toastTrackerExportEmpty"));
            return;
          }
          const csv = formatTrackerCsv(visible, currentLang);
          const dateTag = new Date().toISOString().slice(0, 10);
          downloadCsvFile(csv, "offerforge-tracker-" + dateTag + ".csv", () => {
            toast(t("toastTrackerExported", { n: visible.length }));
          });
        });
      }

      document.getElementById("btnOpenLicense").addEventListener("click", () => {
        openLicenseModal();
      });
      const btnPricingOpenLicense = document.getElementById("btnPricingOpenLicense");
      if (btnPricingOpenLicense) {
        btnPricingOpenLicense.addEventListener("click", () => {
          openLicenseModal();
        });
      }
      document.getElementById("btnCloseLicense").addEventListener("click", () => {
        closeLicenseModal();
      });
      document.getElementById("btnVerifyLicense").addEventListener("click", () => {
        submitLicenseKey();
      });
      if (licenseModal) {
        licenseModal.addEventListener("click", e => {
          if (e.target === licenseModal) closeLicenseModal();
        });
      }
      if (licenseInput) {
        licenseInput.addEventListener("keydown", e => {
          if (e.key === "Enter") {
            e.preventDefault();
            submitLicenseKey();
          }
        });
      }
      document.addEventListener("keydown", e => {
        if (e.key === "Escape" && licenseModal && licenseModal.classList.contains("open")) {
          closeLicenseModal();
        }
      });
    });
  }

  if (typeof globalThis !== "undefined" && globalThis.__OFFERFORGE_TEST__) {
    globalThis.__OFFERFORGE_TEST__ = {
      KNOWN_SKILLS,
      BILINGUAL_ALIASES,
      I18N,
      BYOK_PROVIDERS,
      BYOK_STORAGE_KEYS,
      TRACKER_STORAGE_KEY,
      TRACKER_STATUSES,
      RESUME_VERSIONS_STORAGE_KEY,
      MAX_RESUME_VERSIONS,
      ATS_PRESET_STORAGE_KEY,
      ATS_PRESETS,
      RESULT_TABS,
      RESULT_TAB_STORAGE_KEY,
      SAMPLE_RESUME,
      SAMPLE_JD,
      SAMPLE_RESUME_EN,
      SAMPLE_JD_EN,
      t,
      extractKeywordsOffline,
      analyzeOffline,
      isResumeMetadataLine,
      stripInlineMarkdown,
      extractCandidateName,
      parseAtsResumeBlocks,
      renderAtsPreview,
      lintResumeBullets,
      buildInterviewFlashcards,
      formatFlashcardOutline,
      INTERVIEW_PREP_STORAGE_KEY,
      MAX_INTERVIEW_PREP_RECORDS,
      MAX_INTERVIEW_NOTE_CHARS,
      normalizeInterviewPrepStore,
      loadInterviewPrepStore,
      saveInterviewPrepStore,
      getInterviewPrepForJd,
      saveInterviewPrepForJd,
      formatInterviewPrepMarkdown,
      formatInterviewPrepFilename,
      generateOfflineStarRewrites,
      normalizeChatCompletionsUrl,
      copyTextToClipboard,
      stripThinkingTags,
      extractByokMessageText,
      parseByokRewriteResponse,
      requestByokStarRewrites,
      requestByokCoverLetter,
      findStarPlaceholders,
      applyRewriteToResume,
      revertRewriteInResume,
      renderStarRewrites,
      extractRoleTitleFromJd,
      createTrackerRecord,
      normalizeTrackerItems,
      getTrackerStatusCounts,
      formatTrackerCsv,
      upsertTrackerItem,
      updateTrackerItem,
      deleteTrackerItem,
      filterTrackerItems,
      loadTrackerItems,
      saveTrackerItems,
      normalizeResumeVersions,
      upsertResumeVersion,
      deleteResumeVersion,
      suggestResumeVersionName,
      loadResumeVersions,
      saveResumeVersions,
      renderResumeVersionBar,
      rankResumeVersionsForJd,
      renderResumeVersionComparePanel,
      hideResumeVersionComparePanel,
      syncAtsPreviewIfOpen,
      buildAtsPreflightReport,
      formatAtsPlainText,
      formatResumeExportFilename,
      mountAtsPreflightBar,
      renderAtsPreflightBar,
      triggerAtsPdfExport,
      renderResult,
      renderTracker,
      setAnalysisCardsVisible,
      normalizeResultTab,
      applyResultTab,
      mountResultWorkspaceTabs,
      normalizeAtsPreset,
      applyAtsPreset,
      applyLanguage,
      refreshPlanBadge,
      MAX_IMPORT_FILE_BYTES,
      validateImportFileMeta,
      normalizeImportedText,
      COVER_LETTER_TONES,
      extractCoverLetterHighlights,
      generateOfflineCoverLetter,
      formatCoverLetterFilename,
      normalizeJdKey,
      createShareBaseline,
      buildShareCardModel,
      formatShareSummaryText,
      formatShareCardFilename,
      LOCAL_BACKUP_SCHEMA_VERSION,
      MAX_BACKUP_FILE_BYTES,
      buildLocalBackupPayload,
      parseAndValidateBackupJson,
      mergeLocalBackupData,
      saveBlobWithNativePicker,
      downloadTextFile,
      downloadMarkdownFile,
      downloadCsvFile,
      downloadJsonFile,
      exportShareCardPng,
      isStaticHostingMode,
      runAnalyzeAndRender,
      resetStaticApiUnavailable: () => { staticApiUnavailable = false; }
    };
  }
})();

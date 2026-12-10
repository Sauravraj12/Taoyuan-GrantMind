"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  BriefcaseBusiness,
  ChevronDown,
  CircleAlert,
  FileCheck2,
  FileText,
  Gauge,
  Globe2,
  LayoutDashboard,
  Menu,
  Search,
  Settings2,
  Sparkles,
  UsersRound,
} from "lucide-react";
import { LanguageProvider, useLanguage } from "./LanguageProvider";
import { API_URL } from "../services/api";

const navigation = [
  { href: "/", labelZh: "總覽儀表板", labelEn: "Overview", Icon: LayoutDashboard },
  { href: "/grants", labelZh: "補助計畫探索", labelEn: "Grant explorer", Icon: BriefcaseBusiness },
  { href: "/recommendations", labelZh: "AI 智慧配對", labelEn: "AI matching", Icon: Sparkles },
  { href: "/profiles", labelZh: "申請人資料", labelEn: "Applicant profiles", Icon: UsersRound },
  { href: "/documents", labelZh: "文件與擷取", labelEn: "Documents", Icon: FileText },
  { href: "/verification", labelZh: "人工資料驗證", labelEn: "Human verification", Icon: FileCheck2 },
  { href: "/evaluation", labelZh: "研究分析", labelEn: "Research analytics", Icon: Activity },
  { href: "/tenders", labelZh: "政府採購標案", labelEn: "Public tenders", Icon: BriefcaseBusiness },
  { href: "/api", labelZh: "API 與 MCP", labelEn: "API & MCP", Icon: Settings2 },
];

const pageMeta: Record<string, { zh: string; en: string; groupZh: string; groupEn: string }> = {
  "/": { zh: "總覽儀表板", en: "Overview", groupZh: "工作區", groupEn: "Workspace" },
  "/grants": { zh: "補助計畫探索", en: "Grant explorer", groupZh: "機會探索", groupEn: "Discover" },
  "/recommendations": { zh: "AI 智慧配對", en: "AI matching", groupZh: "智慧工具", groupEn: "Intelligence" },
  "/profiles": { zh: "申請人資料", en: "Applicant profiles", groupZh: "智慧工具", groupEn: "Intelligence" },
  "/documents": { zh: "文件與擷取", en: "Documents", groupZh: "研究工作台", groupEn: "Research" },
  "/verification": { zh: "人工資料驗證", en: "Human verification", groupZh: "研究工作台", groupEn: "Research" },
  "/evaluation": { zh: "研究分析", en: "Research analytics", groupZh: "研究工作台", groupEn: "Research" },
  "/tenders": { zh: "政府採購標案", en: "Public tenders", groupZh: "機會探索", groupEn: "Discover" },
  "/api": { zh: "API 與 MCP", en: "API & MCP", groupZh: "開發者", groupEn: "Developers" },
};

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <LanguageProvider>
      <ShellFrame>{children}</ShellFrame>
    </LanguageProvider>
  );
}

function ShellFrame({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { language, toggleLanguage } = useLanguage();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const page = pageMeta[pathname] || pageMeta["/"];
  const groups = Array.from(new Set(navigation.map((item) => {
    const meta = pageMeta[item.href];
    return language === "zh" ? meta.groupZh : meta.groupEn;
  })));

  useEffect(() => {
    let active = true;
    const checkApi = async () => {
      try {
        const response = await fetch(`${API_URL}/health`, { cache: "no-store" });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        if (active) setApiOnline(true);
      } catch {
        if (active) setApiOnline(false);
      }
    };
    void checkApi();
    const timer = window.setInterval(checkApi, 30_000);
    return () => { active = false; window.clearInterval(timer); };
  }, []);

  function submitSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    router.push(`/grants${search.trim() ? `?q=${encodeURIComponent(search.trim())}` : ""}`);
    setMobileOpen(false);
  }

  return (
    <div className="app-shell">
      {mobileOpen && <button className="mobile-scrim" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <Link href="/" className="brand-lockup" onClick={() => setMobileOpen(false)}>
          <span className="brand-mark"><Sparkles size={19} strokeWidth={2.2} /></span>
          <span className="brand-copy"><strong>GrantMind</strong><small>TAOYUAN · AI GRANTS</small></span>
        </Link>
        <div className="workspace-switch">
          <span className="workspace-avatar">T</span>
          <span className="workspace-name">{language === "zh" ? "桃園研究工作區" : "Taoyuan workspace"}<small>{language === "zh" ? "研究原型" : "Research prototype"}</small></span>
          <ChevronDown size={15} />
        </div>
        <nav className="primary-nav" aria-label={language === "zh" ? "主選單" : "Main navigation"}>
          {groups.map((group) => (
            <div className="nav-group" key={group}>
              <p className="nav-heading">{group}</p>
              {navigation.filter((item) => {
                const meta = pageMeta[item.href];
                return (language === "zh" ? meta.groupZh : meta.groupEn) === group;
              }).map(({ href, labelZh, labelEn, Icon }) => {
                const active = pathname === href;
                return (
                  <Link key={href} href={href} onClick={() => setMobileOpen(false)} className={`nav-link ${active ? "nav-link-active" : ""}`} aria-current={active ? "page" : undefined}>
                    <Icon size={17} strokeWidth={active ? 2.2 : 1.8} />
                    <span>{language === "zh" ? labelZh : labelEn}</span>
                    {active && <span className="nav-active-dot" />}
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="source-status"><span className="status-source" /><span>{language === "zh" ? "來源依紀錄標示" : "Source labeled per record"}</span></div>
          <div className="sidebar-user">
            <span className="user-avatar">R</span>
            <span className="user-copy"><strong>{language === "zh" ? "研究人員" : "Researcher"}</strong><small>{language === "zh" ? "本機工作階段" : "Local session"}</small></span>
            <ArrowUpRight size={15} />
          </div>
        </div>
      </aside>
      <div className="app-main">
        <header className="topbar">
          <button className="mobile-menu icon-button" aria-label="Open navigation" onClick={() => setMobileOpen(true)}><Menu size={19} /></button>
          <div className="breadcrumbs"><span>{language === "zh" ? "桃園 GrantMind" : "Taoyuan GrantMind"}</span><span className="crumb-slash">/</span><strong>{language === "zh" ? page.zh : page.en}</strong></div>
          <div className="topbar-actions">
            <form className="global-search" onSubmit={submitSearch}>
              <Search size={16} />
              <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder={language === "zh" ? "搜尋補助計畫..." : "Search grants..."} aria-label={language === "zh" ? "搜尋補助計畫" : "Search grants"} />
              <kbd>↵</kbd>
            </form>
            <button className="language-button" onClick={toggleLanguage} aria-label={language === "zh" ? "切換語言" : "Switch language"}><Globe2 size={16} /><span>{language === "zh" ? "繁中" : "EN"}</span></button>
          </div>
        </header>
        <main className="page-container">{children}</main>
        <footer className="app-footer"><span>GrantMind</span><span>{language === "zh" ? "研究原型 · 資訊需以官方公告為準" : "Research prototype · Verify details with official notices"}</span><span className={apiOnline === false ? "api-state-offline" : apiOnline === null ? "api-state-checking" : ""}>{apiOnline === false ? <CircleAlert size={13} /> : <Gauge size={13} />} {apiOnline === true ? (language === "zh" ? "API 已連線" : "API connected") : apiOnline === false ? (language === "zh" ? "API 未連線" : "API offline") : (language === "zh" ? "檢查 API..." : "Checking API...")}</span></footer>
      </div>
    </div>
  );
}

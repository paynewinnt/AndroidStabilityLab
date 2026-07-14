from __future__ import annotations

from html import escape
from typing import Mapping


class LayoutPageMixin:
    def _render_error(self, route: str, message: str) -> str:
        return self._layout(
            "页面渲染失败",
            "当前页面在读取服务层数据时发生错误。",
            self._notice(f"{escape(route)}: {escape(message)}", tone="danger"),
        )

    def _layout(
        self,
        page_title: str,
        subtitle: str,
        body_html: str,
        *,
        top_right_html: str | None = None,
        help_modal_sections: Mapping[str, str] | tuple[list[tuple[str, str]], Mapping[str, str]] | None = None,
        help_buttons: list[tuple[str, str]] | None = None,
    ) -> str:
        title = f"{page_title} | {self._title}"
        sidebar_nav = self._sidebar_nav(page_title)
        del subtitle, top_right_html, help_modal_sections, help_buttons
        return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <style>{_LAYOUT_CSS}</style>
</head>
<body>
  <div class="app-frame">
    <aside class="sidebar">
      <div class="sidebar-card">
        <div class="sidebar-title-row">
          <div class="sidebar-title"><span class="sidebar-title-text">Android<br>Stability Lab</span><span class="sidebar-title-mark">ASL</span></div>
          <button type="button" class="sidebar-toggle" data-sidebar-toggle aria-label="收起左侧菜单" aria-expanded="true" title="收起/展开菜单"><span class="sidebar-toggle-icon">‹</span></button>
        </div>
        <nav class="sidebar-nav">{sidebar_nav}</nav>
      </div>
    </aside>
    <main class="shell">
      <div class="content">
        {body_html}
      </div>
    </main>
	  </div>
	  {self._file_preview_modal()}
	  <script>{_LAYOUT_JS}</script>
	</body>
	</html>"""

    @staticmethod
    def _file_preview_modal() -> str:
        return (
            "<div id='file-preview-modal' class='file-preview-modal' aria-hidden='true'>"
            "<div class='file-preview-backdrop' data-file-preview-close='1'></div>"
            "<div class='file-preview-dialog' role='dialog' aria-modal='true' aria-labelledby='file-preview-title'>"
            "<div class='file-preview-header'>"
            "<div class='file-preview-heading'>"
            "<h3 id='file-preview-title'>文件预览</h3>"
            "<div id='file-preview-path' class='file-preview-path mono'></div>"
            "</div>"
            "<button type='button' class='file-preview-close' data-file-preview-close='1' aria-label='关闭文件预览'>x</button>"
            "</div>"
            "<iframe id='file-preview-frame' name='file-preview-frame' class='file-preview-frame' title='文件预览'></iframe>"
            "</div>"
            "</div>"
        )

    def _help_card(
        self,
        title: str,
        content_lines: list[str],
        *,
        code: list[str] | None = None,
        links: list[tuple[str, str]] | None = None,
        meta: str | None = None,
    ) -> str:
        rows = "".join(f"<div>{escape(str(line))}</div>" for line in content_lines)
        if links:
            rows += "".join(f"<div>{self._route_link(label, path)}</div>" for label, path in links)
        if code:
            rows += "<pre class='mono'>" + escape("\n".join(code)) + "</pre>"
        if meta:
            rows += f"<div class='meta'>{escape(meta)}</div>"
        return f"<article class='card stack'><h3>{escape(title)}</h3>{rows}</article>"

    def _help_default_sections(self, page_title: str) -> dict[str, str]:
        title = page_title.lower()
        if "performance" in title:
            return {}
        links = [("首页", "/"), ("任务大厅", "/tasks"), ("性能采样", "/performance")]
        link_text = [("问题中心", "/issues")]
        if "任务" in page_title and "任务大厅" in page_title:
            links = [("任务定义", "/tasks"), ("Run 列表", "/runs"), ("性能采样", "/performance")]
            link_text = [("问题定位", "/issues"), ("准入中心", "/admission")]
        elif "run" in title and "详情" in title:
            links = [("Run 列表", "/runs"), ("看 monitoring JSON", "/performance"), ("回首页", "/")]
            link_text = [("执行实例", "/tasks"), ("trace", "/performance")]
        elif "产物" in page_title:
            links = [("产物中心", "/artifacts"), ("Run 列表", "/runs"), ("性能采样", "/performance")]
            link_text = [("Run 详情", "/tasks")]
        elif "json api" in title or "接口" in page_title:
            links = [("首页 JSON", "/api/home"), ("性能 JSON", "/api/performance"), ("任务 JSON", "/api/tasks")]
            link_text = [("接口说明", "/json-api")]
        elif "问题" in page_title:
            links = [("未处理", "/issues"), ("按状态筛选", "/issues?state=processing"), ("问题详情", "/issues")]
            link_text = [("认领协作", "/issues")]
        elif "巡检" in page_title or "runner" in title:
            links = [("巡检总览", "/runner"), ("任务大厅", "/tasks"), ("首页", "/")]
            link_text = [("本地日志", "/runner")]
        elif "golden" in title:
            links = [("Golden Suite", "/goldens"), ("Diff", "/goldens/diff"), ("运行中任务", "/tasks")]
            link_text = [("样本定位", "/goldens")]
        elif "准入" in page_title:
            links = [("准入总览", "/admission"), ("准入详情", "/admission"), ("Run 详情", "/tasks")]
            link_text = [("latest audit", "/admission")]
        return {
            "help-quickstart": self._help_card(
                "1. 快速上手",
                ["先确认当前页面字段是否已加载出来。", "默认先看上方关键指标卡，确认本页有无异常状态。"],
                links=links,
                meta="先看结果面，再决定是否下钻。",
            ),
            "help-sampling": self._help_card(
                "2. 怎么采样",
                ["关注本页已展示的最新数据源、最新时间戳和关键计数。", "如需更细节，请使用左侧菜单切换到对应数据页再继续。"],
                links=link_text,
                meta="本页仅做入口与汇总，不替代任务内核。",
            ),
            "help-analysis": self._help_card(
                "3. 怎么分析",
                ["确认异常后，用页面上的 API 链接继续打开原始 JSON。", "必要时回到任务大厅/Run 详情对同一 run 做实例级检查。"],
            ),
        }


_LAYOUT_CSS = r"""
:root{--bg:#f4efe6;--paper:#fffdf8;--ink:#1f2a2e;--muted:#617177;--accent:#0f766e;--accent-2:#d97706;--line:#d8d0c3;--danger:#b42318;--shadow:0 20px 40px rgba(29,38,42,.08);--radius:20px;--mono:"SFMono-Regular",Menlo,monospace;--sans:"Avenir Next","PingFang SC","Microsoft YaHei",sans-serif}
*{box-sizing:border-box}body{margin:0;font-family:var(--sans);color:var(--ink);background:radial-gradient(circle at top left,rgba(15,118,110,.14),transparent 32%),radial-gradient(circle at top right,rgba(217,119,6,.12),transparent 30%),var(--bg)}a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.app-frame{--sidebar-width:144px;min-height:100vh}.sidebar{position:fixed;inset:0 auto 0 0;width:var(--sidebar-width);padding:8px;background:rgba(255,253,248,.84);border-right:1px solid rgba(216,208,195,.88);backdrop-filter:blur(14px);overflow-y:auto;z-index:20;transition:width .18s ease,padding .18s ease}.sidebar-card{background:rgba(255,253,248,.92);border:1px solid rgba(216,208,195,.9);border-radius:14px;box-shadow:var(--shadow);padding:8px;transition:padding .18s ease}.sidebar-title-row{display:flex;align-items:flex-start;justify-content:space-between;gap:6px;margin-bottom:10px}.sidebar-title{font-size:15px;font-weight:800;line-height:1.12;min-width:0}.sidebar-title-mark{display:none}.sidebar-toggle{width:30px;height:30px;min-width:30px;padding:0;border-radius:10px;background:rgba(31,42,46,.08);color:var(--ink);line-height:1}.sidebar-toggle-icon{display:block;font-size:20px;line-height:1;transition:transform .18s ease}.sidebar-nav{display:grid;gap:6px}.sidebar-nav a{display:flex;align-items:center;min-height:36px;padding:0 8px;border-radius:10px;background:rgba(31,42,46,.04);border:1px solid rgba(31,42,46,.08);font-size:13px;font-weight:700;color:var(--ink);text-decoration:none;overflow:hidden;white-space:nowrap}.sidebar-nav a:hover{background:rgba(15,118,110,.12);border-color:rgba(15,118,110,.24);transform:translateX(2px)}.sidebar-nav a.active{background:linear-gradient(135deg,rgba(15,118,110,.18),rgba(15,118,110,.08));border-color:rgba(15,118,110,.3);color:var(--accent)}body.sidebar-collapsed .app-frame{--sidebar-width:72px}body.sidebar-collapsed .sidebar{padding:10px}body.sidebar-collapsed .sidebar-card{padding:9px}body.sidebar-collapsed .sidebar-title-row{display:grid;justify-items:center;gap:8px}body.sidebar-collapsed .sidebar-title-text{display:none}body.sidebar-collapsed .sidebar-title-mark{display:block;font-size:13px;font-weight:900;color:#164d48}body.sidebar-collapsed .sidebar-toggle-icon{transform:rotate(180deg)}body.sidebar-collapsed .sidebar-nav a{justify-content:center;width:42px;margin:0 auto;padding:0;font-size:0}body.sidebar-collapsed .sidebar-nav a::before{content:attr(data-short);font-size:12px;font-weight:900;line-height:1}
.shell{margin-left:var(--sidebar-width);padding:12px;min-height:100vh;transition:margin-left .18s ease}.content{width:100%;max-width:none;margin:0}.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));margin:0 0 14px}.home-summary-grid{grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}.runner-home-grid{grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}.metric,.panel,.card{background:rgba(255,253,248,.92);border:1px solid rgba(216,208,195,.85);border-radius:var(--radius);box-shadow:var(--shadow)}.metric{padding:14px;min-width:0}.home-summary-grid .metric,.runner-home-grid .metric{padding:12px 14px}.metric-danger{border-color:rgba(180,35,24,.32);background:rgba(180,35,24,.08)}.metric-warning{border-color:rgba(217,119,6,.34);background:rgba(217,119,6,.1)}.metric-ok{border-color:rgba(15,118,110,.26);background:rgba(15,118,110,.08)}.metric .label,.meta{color:var(--muted);font-size:13px}.metric .value{font-size:30px;font-weight:800;line-height:1.08;max-width:100%}.metric .value.metric-text{font-size:18px;line-height:1.25;overflow-wrap:anywhere;word-break:break-word}.metric .value.metric-compact{font-size:16px;font-weight:760}.home-summary-grid .metric .value.metric-text,.runner-home-grid .metric .value.metric-text{font-size:15px;line-height:1.22}.home-summary-grid .metric .value.metric-compact,.runner-home-grid .metric .value.metric-compact{font-size:13px;font-weight:800;letter-spacing:-.01em}.panel{margin-top:12px;padding:16px}.panel h2{margin:0 0 12px;font-size:20px}.panel p,.panel li{color:var(--muted);line-height:1.65}
body.embedded-preview{background:var(--paper)}body.embedded-preview .app-frame{--sidebar-width:0px;min-height:auto}body.embedded-preview .sidebar{display:none}body.embedded-preview .shell{margin-left:0;padding:10px;min-height:auto}body.embedded-preview .content{width:100%;max-width:none;margin:0}
body.embedded-task-modal-open .content>:not(.task-modal){display:none}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}.card{padding:18px;min-width:0}.card h3{margin:0 0 8px}.stack{display:grid;gap:10px}.mono{font-family:var(--mono);font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere}.current-actor-compact{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center;padding:12px 14px}.current-actor-main{display:flex;gap:14px;align-items:center;min-width:0;flex-wrap:wrap}.current-actor-main strong{font-size:17px}.current-actor-main .meta{overflow-wrap:anywhere}.current-actor-details{min-width:180px}.current-actor-details summary{font-size:13px}.current-actor-switch{display:flex;gap:8px;align-items:end;margin:0}.current-actor-switch label{display:grid;gap:3px;min-width:180px}.current-actor-switch select{height:38px;padding:7px 10px}.current-actor-switch button{min-height:38px;padding:8px 14px;white-space:nowrap}.doctor-check-grid{align-items:start}.doctor-check-grid .card{align-self:start}.doctor-detail-pre{max-height:360px;overflow:auto;border:1px solid rgba(216,208,195,.72);border-radius:14px;background:rgba(31,42,46,.035);padding:12px}.notice{padding:14px 18px;border-radius:18px;border:1px solid rgba(217,119,6,.25);background:rgba(217,119,6,.12);color:#9a3412;line-height:1.55;overflow-wrap:anywhere}.notice.danger{border-color:rgba(180,35,24,.3);background:rgba(180,35,24,.1);color:var(--danger)}.notice.warning{border-color:rgba(217,119,6,.32);background:rgba(217,119,6,.14);color:#92400e}
table{width:100%;border-collapse:collapse}th,td{text-align:left;border-bottom:1px solid var(--line);padding:10px;vertical-align:top;overflow-wrap:anywhere}th{color:var(--muted);font-size:13px}input,select,textarea{width:100%;border:1px solid rgba(216,208,195,.95);border-radius:12px;background:#fffdf8;color:var(--ink);font:inherit;padding:10px 12px}textarea{min-height:86px}button,.button{border:0;border-radius:999px;background:var(--accent);color:#fff;font-weight:800;padding:10px 18px;cursor:pointer}.form-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}.form-actions{display:flex;justify-content:flex-end;gap:10px;margin-top:14px}.pill{display:inline-flex;align-items:center;gap:6px;border-radius:999px;background:rgba(15,118,110,.1);color:var(--accent);font-size:12px;font-weight:800;padding:4px 8px}.compact-details summary{cursor:pointer;color:var(--accent);font-weight:800}
.workflow-nav-bar{margin:14px 0 18px;padding:14px;border:1px solid rgba(15,118,110,.22);border-radius:22px;background:linear-gradient(135deg,rgba(15,118,110,.13),rgba(217,119,6,.09) 54%,rgba(255,253,248,.92));box-shadow:0 16px 34px rgba(31,42,46,.08)}.workflow-nav-title{font-size:13px;font-weight:900;letter-spacing:.04em;color:#0b625c;margin-bottom:10px}.workflow-nav-steps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.workflow-step{position:relative;display:block;min-height:78px;padding:12px 14px;border:1px solid rgba(15,118,110,.18);border-radius:18px;background:linear-gradient(180deg,rgba(255,253,248,.96),rgba(15,118,110,.055));color:var(--ink);text-decoration:none;box-shadow:0 8px 20px rgba(31,42,46,.045);overflow:hidden}.workflow-step:hover{text-decoration:none;border-color:rgba(15,118,110,.36);background:linear-gradient(180deg,rgba(255,253,248,1),rgba(15,118,110,.12));transform:translateY(-1px)}.workflow-step strong{display:block;font-size:16px;font-weight:900;color:#164d48}.workflow-step span{display:block;margin-top:5px;font-size:12px;line-height:1.35;color:var(--muted)}.workflow-step.active{border-color:rgba(217,119,6,.52);background:linear-gradient(135deg,rgba(217,119,6,.2),rgba(15,118,110,.16));box-shadow:0 14px 30px rgba(217,119,6,.12)}.workflow-step.active strong{color:#92400e}.workflow-step.active:before{content:"当前";position:absolute;right:10px;top:9px;padding:2px 7px;border-radius:999px;background:rgba(217,119,6,.16);color:#92400e;font-size:11px;font-weight:900}.workflow-step.muted{opacity:.66;cursor:not-allowed}.workflow-step[aria-disabled='true']{pointer-events:none}
.page-return-strip{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin:0 0 14px;padding:10px 12px;border:1px solid rgba(15,118,110,.18);border-radius:16px;background:rgba(255,253,248,.76);box-shadow:0 10px 22px rgba(31,42,46,.045)}.page-return-meta{color:#164d48;font-size:13px;font-weight:900;overflow-wrap:anywhere}.page-return-actions{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.admin-toolbar-actions,.admin-filter-actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.admin-summary-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;margin:0 0 12px}.admin-summary-item{display:grid;gap:2px;min-width:0;border:1px solid rgba(216,208,195,.86);border-radius:12px;background:rgba(255,253,248,.82);padding:9px 11px}.admin-summary-item small{color:var(--muted);font-size:11px;font-weight:900}.admin-summary-item strong{font-size:17px;line-height:1.15;overflow-wrap:anywhere}.admin-filter-bar{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:end;margin:0 0 10px;padding:10px;border:1px solid rgba(216,208,195,.82);border-radius:14px;background:rgba(255,253,248,.72)}.admin-filter-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px}.admin-filter-field{display:grid;gap:3px;min-width:0;color:var(--muted);font-size:12px;font-weight:900}.admin-filter-field-wide{grid-column:span 2;min-width:260px}.admin-filter-fields input,.admin-filter-fields select{height:36px;border-radius:10px;padding:7px 9px;font-size:13px}.admin-filter-actions button,.admin-filter-actions .button,.admin-toolbar button,.admin-toolbar .button{min-height:34px;padding:7px 12px;font-size:13px}.button.secondary,button.secondary{background:rgba(31,42,46,.08);color:var(--ink)}.admin-toolbar{display:flex;justify-content:space-between;gap:12px;align-items:center;margin:0 0 8px;padding:8px 10px;border:1px solid rgba(216,208,195,.76);border-radius:14px;background:rgba(255,253,248,.62)}.admin-toolbar-heading{display:grid;gap:2px;min-width:0}.admin-toolbar-heading strong{color:#164d48}.admin-toolbar-heading span{color:var(--muted);font-size:12px}.admin-column-settings{margin:-2px 0 8px;padding:10px;border:1px dashed rgba(15,118,110,.28);border-radius:14px;background:rgba(15,118,110,.045)}.admin-column-settings-head{display:flex;justify-content:space-between;gap:10px;align-items:center;margin-bottom:8px}.admin-column-settings-head span{color:var(--muted);font-size:12px}.admin-column-settings-grid{display:flex;gap:8px;flex-wrap:wrap}.admin-column-settings-grid label{display:inline-flex;gap:5px;align-items:center;border:1px solid rgba(216,208,195,.82);border-radius:999px;background:rgba(255,253,248,.82);padding:5px 8px;font-size:12px;font-weight:800}.admin-column-settings-grid input{width:auto;accent-color:var(--accent)}.admin-table-wrap{overflow:auto;border:1px solid rgba(216,208,195,.82);border-radius:14px;background:rgba(255,253,248,.88)}.admin-table{min-width:980px;border-collapse:separate;border-spacing:0}.admin-table th{position:sticky;top:0;z-index:1;background:#f8f4ec;color:#536266;font-size:12px;font-weight:900;white-space:nowrap;padding:8px 10px}.admin-table td{font-size:13px;line-height:1.35;padding:8px 10px;vertical-align:middle}.admin-table tbody tr:hover{background:rgba(15,118,110,.045)}.admin-table .mono{font-size:12px}.admin-table-actions{display:flex;gap:7px;align-items:center;flex-wrap:wrap}.admin-table-actions form{display:inline-flex;margin:0}.admin-table-actions button,.admin-table-actions .button,.admin-table-actions a{font-size:12px}.admin-empty-cell{text-align:center;color:var(--muted);padding:22px}.admin-status{display:inline-flex;align-items:center;border-radius:999px;font-size:12px;font-weight:900;line-height:1;padding:4px 8px;white-space:nowrap}.admin-status-ok{background:rgba(15,118,110,.1);color:var(--accent)}.admin-status-warning{background:rgba(217,119,6,.13);color:#92400e}.admin-status-danger{background:rgba(180,35,24,.1);color:var(--danger)}.admin-status-muted{background:rgba(31,42,46,.08);color:var(--muted)}.admin-pagination{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:10px;color:var(--muted);font-size:13px}.admin-page-links{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.admin-page-link{display:inline-flex;align-items:center;min-height:30px;border:1px solid rgba(216,208,195,.86);border-radius:999px;background:rgba(255,253,248,.82);padding:5px 10px;font-weight:800}.admin-page-link.active{background:var(--accent);border-color:var(--accent);color:#fff}.admin-page-link.disabled{opacity:.48}.admin-subtable-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:12px;margin-top:14px}.admin-subtable{min-width:0}.admin-subtable .admin-table{min-width:720px}.admin-drawer{position:fixed;inset:0;display:none;z-index:95}.admin-drawer.is-open{display:block}.admin-drawer-backdrop{position:absolute;inset:0;background:rgba(31,42,46,.34);backdrop-filter:blur(3px)}.admin-drawer-panel{position:absolute;inset:0 0 0 auto;width:min(1080px,94vw);display:grid;grid-template-rows:auto minmax(0,1fr) auto;background:var(--paper);border-left:1px solid var(--line);box-shadow:-22px 0 70px rgba(31,42,46,.18)}.admin-drawer-header{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:14px 18px;border-bottom:1px solid rgba(216,208,195,.82);background:rgba(255,253,248,.96)}.admin-drawer-header h3{margin:0;font-size:18px;line-height:1.25}.admin-drawer-close{width:32px;height:32px;padding:0;background:rgba(31,42,46,.08);color:var(--ink)}.admin-drawer-body{overflow:auto;padding:16px 18px}.admin-drawer-footer{padding:12px 18px;border-top:1px solid rgba(216,208,195,.82);background:rgba(255,253,248,.96)}.admin-detail-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px}.admin-detail-item{border:1px solid rgba(216,208,195,.72);border-radius:12px;background:rgba(31,42,46,.035);padding:8px}.admin-detail-item small{display:block;color:var(--muted);font-size:11px;font-weight:900}.admin-detail-item strong{display:block;margin-top:2px;overflow-wrap:anywhere}.admin-hidden-col{display:none!important}@media(max-width:760px){.admin-filter-bar{grid-template-columns:1fr}.admin-filter-field-wide{grid-column:1/-1;min-width:0}.admin-filter-actions{justify-content:flex-end}}
.task-operation-hub{display:grid;gap:12px}.task-operation-buttons{display:flex;gap:10px;flex-wrap:wrap;align-items:center}.task-operation-button{min-height:38px;padding:8px 16px;border-radius:999px;white-space:nowrap;box-shadow:0 8px 18px rgba(15,118,110,.10)}.task-operation-button strong{font-size:14px;line-height:1}.task-operation-note{color:var(--muted);font-size:13px;line-height:1.6}.heading-hint{display:inline-block;margin-left:8px;color:var(--muted);font-size:13px;font-weight:600;line-height:1.45}
.compact-filter-form{margin:0}.device-filter-row{display:grid;grid-template-columns:repeat(3,minmax(150px,1fr)) auto auto;gap:10px;align-items:end}.device-filter-row label{display:grid;gap:3px;color:var(--muted);font-size:12px;font-weight:800}.device-filter-row input{height:40px}.device-filter-row button{height:40px;padding:8px 16px}.device-filter-api-link{height:40px;align-items:center;justify-content:center;margin-top:0}.device-action-bar{display:grid;grid-template-columns:auto minmax(260px,1fr);gap:10px;align-items:end}.inline-action-form{display:flex;gap:10px;align-items:end;margin:0}.device-connect-inline-form{min-width:0}.device-connect-field{display:grid;grid-template-columns:auto minmax(180px,1fr);gap:8px;align-items:center;flex:1;min-width:0}.device-connect-field span{color:var(--muted);font-size:13px;font-weight:800;white-space:nowrap}.device-action-bar input{height:40px}.device-action-bar button{min-height:40px;padding:8px 16px}.wireless-pair-panel{margin-top:10px;border:1px solid rgba(216,208,195,.78);border-radius:16px;background:rgba(255,253,248,.6);padding:10px 12px}.wireless-pair-panel summary{cursor:pointer;color:var(--accent);font-weight:900}.wireless-pair-form{display:grid;gap:10px;margin-top:8px}.compact-form-actions{margin-top:4px}
.device-pool-card{gap:12px;align-self:start}.device-pool-section,.device-edit-section{display:block}.device-pool-section>summary,.device-edit-section>summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:6px;min-height:28px;padding:4px 10px;border-radius:999px;border:1px solid rgba(15,118,110,.22);background:rgba(15,118,110,.08);color:var(--accent);font-size:13px;font-weight:900;line-height:1;text-decoration:none}.device-pool-section>summary::-webkit-details-marker,.device-edit-section>summary::-webkit-details-marker{display:none}.device-pool-section>summary:before,.device-edit-section>summary:before{content:"+";display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;border-radius:999px;background:rgba(15,118,110,.12);font-size:12px;font-weight:900}.device-pool-section[open]>summary:before,.device-edit-section[open]>summary:before{content:"-"}.device-pool-section>summary:hover,.device-edit-section>summary:hover{background:rgba(15,118,110,.14);border-color:rgba(15,118,110,.32);text-decoration:none}.device-editor-list{display:grid;gap:10px;margin-top:10px}.device-editor-card{border:1px solid rgba(216,208,195,.86);border-radius:16px;background:rgba(255,253,248,.62);padding:12px}.device-editor-head{display:grid;gap:10px}.device-detail-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px;padding:10px;border-radius:14px;background:rgba(31,42,46,.035)}.device-detail-grid strong{display:block;overflow-wrap:anywhere}.device-edit-section{margin-top:8px}.device-inline-form{display:grid;gap:10px;margin-top:10px}.empty-state{color:var(--muted);font-size:13px;padding:8px 0}
.form-grid-three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.form-field-wide{grid-column:1/-1}.task-form-section{border:1px solid rgba(216,208,195,.82);border-radius:18px;background:rgba(255,253,248,.64);padding:14px;display:grid;gap:12px}.task-form-section-title{font-weight:900;color:#164d48}.task-create-layout,.unattended-device-grid,.long-run-monitoring-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px}.task-target-controls,.long-run-monitoring-controls{display:grid;gap:10px;align-content:start}.task-device-selector,.device-checkbox-field{display:grid;gap:8px}.task-device-card-list,.device-choice-grid{display:grid;gap:8px;max-height:230px;overflow:auto;padding-right:4px}.task-device-card,.device-choice-card,.task-param-builder-check{display:flex;gap:10px;align-items:flex-start;border:1px solid rgba(216,208,195,.9);border-radius:14px;background:rgba(255,253,248,.86);padding:10px}.task-device-card input,.device-choice-card input,.task-param-builder-check input{width:auto;margin-top:3px}.task-device-card strong,.device-choice-card strong{display:block;overflow-wrap:anywhere}.task-device-card small,.device-choice-card small,.task-param-builder-check small,.task-param-builder-input small{display:block;color:var(--muted);font-weight:500;line-height:1.35}.metric-choice-grid{grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}.metric-choice-card{min-height:72px}.device-choice-auto{background:rgba(15,118,110,.07);border-color:rgba(15,118,110,.22)}.task-param-builder,.json-field-with-help{display:grid;gap:10px}.json-field-header{display:flex;justify-content:space-between;gap:12px;align-items:center}.json-param-help summary{cursor:pointer;color:var(--accent);font-weight:800}.json-param-help-body{max-width:100%;overflow:auto;margin-top:8px}.json-param-help-body table{font-size:13px}.task-param-builder-section{display:grid;gap:8px}.task-param-builder-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}.task-param-builder-input{display:grid;gap:6px}.task-apk-manager{grid-column:1/-1;border:1px solid rgba(216,208,195,.9);border-radius:14px;background:rgba(15,118,110,.045);padding:12px}.task-apk-manager-head{display:flex;gap:8px;justify-content:space-between;align-items:center;flex-wrap:wrap}.task-apk-manager button.secondary{background:rgba(31,42,46,.08);color:var(--ink);padding:7px 12px}.task-apk-manager button.danger{color:var(--danger)}.task-params-grid textarea{min-height:104px}
.task-form-section-params{background:rgba(255,253,248,.72)}.task-form-section-params .task-params-grid{display:grid;grid-template-columns:1fr;gap:14px}.task-param-builder{border:1px solid rgba(216,208,195,.86);border-radius:16px;background:rgba(255,253,248,.72);padding:12px}.task-param-builder>.json-field-header{padding:0 2px 2px}.task-param-builder>.json-field-header>span:first-child{font-weight:900;color:#164d48}.task-param-builder>.json-field-header .meta{max-width:620px;text-align:right}.task-param-builder-drawer{display:block;border:1px solid rgba(216,208,195,.82);border-radius:14px;background:rgba(255,253,248,.76);overflow:hidden}.task-param-builder-drawer+ .task-param-builder-drawer{margin-top:8px}.task-param-builder-drawer>summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:44px;padding:10px 12px;background:rgba(31,42,46,.035)}.task-param-builder-drawer>summary::-webkit-details-marker{display:none}.task-param-builder-drawer>summary:before{content:"+";display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:999px;background:rgba(15,118,110,.12);color:var(--accent);font-weight:900;flex:0 0 auto}.task-param-builder-drawer[open]>summary:before{content:"-"}.task-param-builder-drawer>summary strong{color:#164d48;font-size:14px;line-height:1.25;flex:1;min-width:0;overflow-wrap:anywhere}.task-param-builder-drawer>summary span{color:var(--muted);font-size:12px;font-weight:800;white-space:nowrap}.task-param-builder-drawer>.task-param-builder-grid{padding:12px}.task-param-builder-grid{grid-template-columns:repeat(auto-fit,minmax(240px,1fr));align-items:stretch}.task-param-builder-input,.task-param-builder-check{min-width:0;min-height:76px;border:1px solid rgba(216,208,195,.82);border-radius:12px;background:rgba(255,253,248,.88);padding:10px 12px}.task-param-builder-input span,.task-param-builder-check span{min-width:0;overflow-wrap:anywhere;line-height:1.28}.task-param-builder-input input{height:42px;margin-top:auto}.task-param-builder-check{align-items:flex-start}.task-param-builder-check input{flex:0 0 auto;accent-color:var(--accent)}.task-param-builder-check small,.task-param-builder-input small{font-family:var(--mono);font-size:12px;overflow-wrap:anywhere;word-break:break-word}.task-modal-body .task-param-builder-grid{grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}.task-modal-body .task-form-section-params textarea{min-height:92px}
.task-list-split{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}.task-list-panel{border:1px solid rgba(216,208,195,.88);border-radius:22px;background:rgba(255,253,248,.64);padding:16px;min-width:0}.task-list-panel-head{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;margin-bottom:12px}.task-list-panel-head h3{margin:0;font-size:18px}.task-list-panel-head span{color:var(--muted);font-size:13px;line-height:1.45}.record-list-cards{display:grid;gap:12px}.record-list-card{border:1px solid rgba(216,208,195,.9);border-radius:18px;background:var(--paper);padding:14px;box-shadow:0 10px 24px rgba(31,42,46,.055);min-width:0}.record-list-card-head{display:flex;justify-content:space-between;gap:10px;align-items:flex-start;margin-bottom:10px}.record-list-card h4{margin:0;font-size:16px;line-height:1.3;overflow-wrap:anywhere}.record-list-meta-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;color:var(--muted);font-size:13px;line-height:1.45}.record-list-meta-grid b{display:block;color:var(--ink);font-size:12px;margin-bottom:2px}.record-list-wide{grid-column:1/-1}.record-run-id{margin:4px 0 10px;color:var(--muted)}.record-list-actions{margin-top:12px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}.inline-archive-form{display:inline}.link-button{border:0;background:transparent;color:var(--accent);padding:0;font:inherit;font-weight:800;cursor:pointer}.danger-link-button{color:var(--danger)}
.task-run-board{display:grid;gap:12px}.task-run-board-head{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}.task-run-board-head h3{margin:0;font-size:18px}.task-run-board-head span{display:block;margin-top:3px;color:var(--muted);font-size:13px;line-height:1.45}.task-run-list{display:grid;gap:10px}.task-run-row{display:grid;grid-template-columns:minmax(260px,1fr) minmax(250px,.85fr) auto;gap:14px;align-items:center;border:1px solid rgba(216,208,195,.9);border-radius:18px;background:rgba(255,253,248,.82);padding:14px;box-shadow:0 10px 24px rgba(31,42,46,.045);min-width:0}.task-run-main{min-width:0}.task-run-main h3{margin:0;font-size:16px;line-height:1.28;overflow-wrap:anywhere}.task-run-subline{display:flex;gap:8px;flex-wrap:wrap;margin:5px 0 0;color:var(--muted);font-size:13px;line-height:1.35}.task-run-subline>div{display:inline}.task-run-metrics{display:grid;grid-template-columns:repeat(3,minmax(72px,1fr));gap:8px;min-width:0}.task-run-metric{display:grid;gap:2px;border:1px solid rgba(216,208,195,.78);border-radius:12px;background:rgba(31,42,46,.035);padding:8px;min-width:0}.task-run-metric small{color:var(--muted);font-size:11px;font-weight:800}.task-run-metric strong{font-size:13px;line-height:1.2;overflow-wrap:anywhere}.task-row-actions{display:flex;gap:8px;justify-content:flex-end;align-items:center;flex-wrap:wrap;min-width:0}.task-run-primary-button{min-height:34px;padding:7px 14px}.task-run-modal-stack{display:grid;gap:16px}.task-run-modal-section{display:grid;gap:10px;border:1px solid rgba(216,208,195,.82);border-radius:16px;background:rgba(255,253,248,.62);padding:14px}.task-run-modal-section-head{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}.task-run-modal-section-head strong{color:#164d48}.task-run-modal-section-head span{color:var(--muted);font-size:13px;line-height:1.4}.task-run-create-form{display:grid;grid-template-columns:minmax(220px,.7fr) minmax(260px,1fr) auto;gap:10px;align-items:end}.task-run-create-form select[multiple]{min-height:112px}.task-run-create-form textarea{min-height:70px}.task-run-entry-list{display:grid;gap:10px}.task-run-entry{display:grid;gap:10px;border:1px solid rgba(216,208,195,.82);border-radius:14px;background:rgba(255,253,248,.82);padding:12px;min-width:0}.task-run-entry-head{display:flex;justify-content:space-between;gap:10px;align-items:center}.task-run-entry-head strong{min-width:0;overflow-wrap:anywhere}.task-run-entry-meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;color:var(--muted);font-size:12px;line-height:1.35}.task-run-entry-meta b{display:block;color:var(--ink);font-size:11px;margin-bottom:2px}.task-run-entry-wide{grid-column:1/-1}.task-run-entry-actions{display:flex;gap:8px;flex-wrap:wrap;align-items:end}.task-run-action-form{display:flex;gap:8px;align-items:end;flex-wrap:wrap;margin:0;padding:8px;border:1px solid rgba(216,208,195,.78);border-radius:12px;background:rgba(31,42,46,.035)}.task-run-action-form label{display:grid;gap:3px;width:112px;color:var(--muted);font-size:11px;font-weight:800}.task-run-action-form input,.task-run-action-form select{height:34px;padding:6px 8px;border-radius:10px}.task-run-action-form button{min-height:34px;padding:7px 12px}.task-run-stop-form{padding:0;border:0;background:transparent}.danger-inline-button{background:var(--danger)}
.home-today-list{display:grid;gap:8px;margin:0 0 14px}.home-today-list h3{margin:0 0 2px;font-size:15px;color:#164d48}.home-today-row{display:grid;grid-template-columns:minmax(220px,1fr) minmax(120px,.45fr) auto;gap:10px;align-items:center;border:1px solid rgba(216,208,195,.78);border-radius:14px;background:rgba(255,253,248,.72);padding:10px 12px;min-width:0}.home-today-row strong{font-size:14px;line-height:1.28;overflow-wrap:anywhere;word-break:break-word}.home-today-row span{min-width:0;color:var(--muted);font-size:12px;line-height:1.35;overflow-wrap:anywhere}.home-today-row .mono{font-size:12px}.home-today-pills{display:flex;gap:6px;justify-content:flex-end;flex-wrap:wrap;min-width:0}
.integration-release-stack{grid-template-columns:1fr}.integration-form-grid,.integration-compact-form{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;align-items:end}.integration-form-grid label,.integration-compact-form label{display:grid;gap:4px;color:var(--muted);font-size:12px;font-weight:800;min-width:0}.integration-form-grid input:not([type="checkbox"]),.integration-form-grid select,.integration-compact-form input:not([type="checkbox"]),.integration-compact-form select{height:38px;padding:7px 10px}.integration-form-grid input[type="checkbox"],.integration-compact-form input[type="checkbox"]{width:18px;height:18px;min-width:18px;flex:0 0 18px;padding:0;margin:2px 0 0;accent-color:var(--accent)}.integration-form-footer,.integration-form-actions{grid-column:1/-1;display:flex;gap:10px;justify-content:space-between;align-items:center;flex-wrap:wrap}.integration-form-actions{justify-content:flex-end}.integration-form-wide,.integration-compact-form .task-device-selector,.integration-compact-form .device-checkbox-field,.integration-compact-form .task-param-builder,.integration-compact-form .json-field-with-help{grid-column:1/-1}.integration-compact-form .task-device-card-list,.integration-compact-form .device-choice-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px;max-height:170px;overflow:auto;padding-right:4px}.integration-compact-form .task-device-card,.integration-compact-form .device-choice-card,.integration-compact-form .task-param-builder-check{align-items:flex-start;min-height:58px;padding:8px 10px}.integration-compact-form .task-device-card strong,.integration-compact-form .device-choice-card strong{font-size:13px;line-height:1.25}.integration-compact-form .task-device-card small,.integration-compact-form .device-choice-card small{font-size:12px}.integration-compact-form .json-field-with-help textarea{min-height:72px}.integration-compact-form button,.integration-form-footer button{min-height:38px;padding:8px 14px}.integration-two-column-form{gap:10px}
.integration-worker-list{display:grid;gap:8px}.integration-worker-row{display:grid;grid-template-columns:minmax(150px,220px) minmax(0,1fr);gap:10px;align-items:end;border:1px solid rgba(216,208,195,.84);border-radius:14px;background:rgba(255,253,248,.78);padding:10px;min-width:0}.integration-worker-info{display:grid;gap:4px;align-self:stretch;align-content:center;min-width:0}.integration-worker-info strong{color:#164d48;font-size:14px;line-height:1.25;overflow-wrap:anywhere}.integration-worker-info span{color:var(--muted);font-size:12px;line-height:1.35;overflow-wrap:anywhere}.integration-worker-controls{min-width:0}.integration-worker-controls .integration-compact-form{grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px}.integration-worker-controls .integration-compact-form label{font-size:11px}.integration-worker-controls .integration-worker-wide-field{grid-column:span 2;min-width:220px}.integration-worker-controls .integration-compact-form input:not([type="checkbox"]),.integration-worker-controls .integration-compact-form select{height:34px;border-radius:10px;padding:5px 8px;font-size:12px}.integration-worker-controls .integration-form-actions{grid-column:auto;justify-content:flex-end;align-self:end}.integration-worker-controls .integration-form-actions button{min-height:34px;padding:7px 12px;font-size:12px;white-space:nowrap}@media(max-width:900px){.integration-worker-row{grid-template-columns:1fr}.integration-worker-controls .integration-worker-wide-field,.integration-worker-controls .integration-form-actions{grid-column:1/-1;min-width:0}}
.golden-case-list{display:grid;gap:10px}.golden-case-row{display:grid;grid-template-columns:minmax(260px,1fr) minmax(190px,.55fr) minmax(240px,.7fr) auto;gap:12px;align-items:center;border:1px solid rgba(216,208,195,.86);border-radius:18px;background:rgba(255,253,248,.82);padding:14px;box-shadow:0 10px 24px rgba(31,42,46,.045);min-width:0}.golden-case-main{min-width:0}.golden-case-main h3{margin:0;font-size:16px;line-height:1.25;overflow-wrap:anywhere}.golden-case-main p{margin:5px 0 0;color:var(--muted);font-size:13px;line-height:1.45;overflow-wrap:anywhere}.golden-case-tags{display:flex;gap:6px;flex-wrap:wrap;min-width:0}.golden-case-meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(90px,1fr));gap:8px;min-width:0;color:var(--muted);font-size:12px}.golden-case-meta b{display:block;color:var(--ink);font-size:11px;margin-bottom:2px}.golden-case-meta span{min-width:0;overflow-wrap:anywhere}.golden-case-row .action-link{justify-self:end;white-space:nowrap}
.admission-case-list{display:grid;gap:10px}.admission-case-row{display:grid;grid-template-columns:minmax(240px,.85fr) minmax(160px,.55fr) minmax(360px,1.25fr) auto;gap:12px;align-items:center;border:1px solid rgba(216,208,195,.86);border-radius:18px;background:rgba(255,253,248,.82);padding:14px;box-shadow:0 10px 24px rgba(31,42,46,.045);min-width:0}.admission-case-main,.admission-case-pills,.admission-case-meta{min-width:0}.admission-case-main h3{margin:0;font-size:16px;line-height:1.25;overflow-wrap:anywhere}.admission-case-main p{margin:5px 0 0;color:var(--muted);font-size:13px;line-height:1.45;overflow-wrap:anywhere}.admission-case-pills{display:flex;gap:6px;flex-wrap:wrap}.admission-case-meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;color:var(--muted);font-size:12px;line-height:1.35}.admission-case-meta b{display:block;color:var(--ink);font-size:11px;margin-bottom:2px}.admission-case-meta span{min-width:0;overflow-wrap:anywhere}.admission-case-opinion,.admission-case-links,.admission-case-versions{grid-column:1/-1;color:var(--muted);font-size:13px}.admission-case-links .cards{margin:0;grid-template-columns:1fr}.admission-case-links .card{box-shadow:none;padding:10px 12px}.admission-case-actions{justify-self:end}.admission-case-actions .action-link{white-space:nowrap}
.action-links{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.action-link{display:inline-flex;align-items:center;min-height:30px;padding:5px 11px;border-radius:999px;background:rgba(15,118,110,.1);border:1px solid rgba(15,118,110,.2);font-size:12px;font-weight:900;text-decoration:none}.runner-summary-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}.runner-summary-chip{display:grid;gap:4px;min-width:0;border:1px solid rgba(216,208,195,.88);border-radius:16px;background:rgba(255,253,248,.78);padding:12px}.runner-summary-chip small{color:var(--muted);font-size:12px}.runner-summary-chip strong{font-size:20px;line-height:1.18;overflow-wrap:anywhere}.performance-compact-header{display:grid;gap:14px}.performance-compact-body{display:grid;gap:12px}.performance-risk-drawer{border:1px solid rgba(216,208,195,.78);border-radius:16px;padding:12px;background:rgba(255,253,248,.58)}.performance-task-list{display:grid;gap:14px}.performance-task-panel{border:1px solid rgba(216,208,195,.9);border-radius:20px;background:rgba(255,253,248,.82);box-shadow:0 12px 26px rgba(31,42,46,.055);overflow:hidden}.performance-task-panel>summary{cursor:pointer;display:flex;justify-content:space-between;gap:14px;align-items:flex-start;padding:16px 18px;list-style:none}.performance-task-panel>summary::-webkit-details-marker{display:none}.performance-task-panel>summary strong{display:block;font-size:17px;line-height:1.3;overflow-wrap:anywhere}.performance-task-panel>summary em{display:block;margin-top:4px;color:var(--muted);font-style:normal;font-size:13px;line-height:1.35}.performance-task-panel>summary b{color:var(--accent);font-size:13px;white-space:nowrap}.performance-task-body{display:grid;gap:14px;border-top:1px solid rgba(216,208,195,.76);padding:16px 18px}.performance-chart-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}.performance-chart-card{border:1px solid rgba(216,208,195,.88);border-radius:18px;background:rgba(255,253,248,.74);padding:14px;min-width:0}.performance-chart-head,.performance-chart-axis{display:flex;justify-content:space-between;gap:10px;align-items:center}.performance-chart-head span{color:var(--accent);font-weight:900}.performance-chart-axis{margin-top:6px;color:var(--muted);font-size:12px}.performance-line-chart{display:block;width:100%;height:112px;margin-top:10px;overflow:visible}.performance-line-area{opacity:.12}.performance-line-path{fill:none;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}.performance-line-points circle{stroke:var(--paper);stroke-width:2}.performance-bar-row{display:grid;grid-template-columns:minmax(90px,160px) minmax(120px,1fr) 48px;gap:10px;align-items:center;margin:10px 0}.performance-bar-label,.performance-bar-value{font-weight:800;overflow-wrap:anywhere}.performance-bar-value{text-align:right;color:var(--muted)}.performance-bar-track{height:12px;border-radius:999px;background:rgba(31,42,46,.08);overflow:hidden}.performance-bar-fill{height:100%;border-radius:999px;background:linear-gradient(90deg,var(--accent),#14b8a6)}.performance-mini-bars{display:grid;gap:8px;margin-top:8px}.performance-mini-bar{display:grid;grid-template-columns:80px minmax(100px,1fr) 64px;gap:8px;align-items:center;font-size:12px}.performance-mini-bar span{color:var(--muted);font-weight:800}.performance-mini-bar div{height:9px;border-radius:999px;background:rgba(31,42,46,.08);overflow:hidden}.performance-mini-bar i{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,var(--accent-2),var(--accent))}.performance-mini-bar b{text-align:right;overflow-wrap:anywhere}.performance-sample-drawer{border:1px solid rgba(216,208,195,.74);border-radius:16px;background:rgba(255,253,248,.55);padding:12px}.performance-sample-drawer summary{cursor:pointer;color:var(--accent);font-weight:900}.performance-entry-grid{grid-template-columns:repeat(auto-fit,minmax(280px,1fr));margin-top:12px}.performance-entry-card h3{overflow-wrap:anywhere}.compact-pre{max-height:320px;overflow:auto;border:1px solid rgba(216,208,195,.72);border-radius:14px;background:rgba(31,42,46,.035);padding:12px}
.file-preview-modal{position:fixed;inset:0;display:none;align-items:center;justify-content:center;z-index:115;padding:18px}.file-preview-modal.is-open{display:flex}.file-preview-backdrop{position:absolute;inset:0;background:rgba(31,42,46,.42);backdrop-filter:blur(3px)}.file-preview-dialog{position:relative;display:grid;grid-template-rows:auto minmax(0,1fr);width:min(1480px,96vw);height:min(92vh,980px);overflow:hidden;background:var(--paper);border:1px solid var(--line);border-radius:22px;box-shadow:0 30px 90px rgba(31,42,46,.28)}.file-preview-header{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;padding:14px 18px;border-bottom:1px solid rgba(216,208,195,.78);background:rgba(255,253,248,.96)}.file-preview-heading{min-width:0}.file-preview-heading h3{margin:0;font-size:18px}.file-preview-path{margin-top:4px;color:var(--muted);font-size:12px;max-height:38px;overflow:auto}.file-preview-close{width:34px;height:34px;padding:0;background:rgba(31,42,46,.08);color:var(--ink);line-height:1}.file-preview-frame{display:block;width:100%;height:100%;border:0;background:#fff}
.quick-adb-flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}.quick-adb-layer{position:relative;display:grid;gap:5px;min-height:86px;padding:13px 14px;border:1px solid rgba(15,118,110,.18);border-radius:16px;background:rgba(255,253,248,.82);color:var(--ink);text-decoration:none}.quick-adb-layer:hover{text-decoration:none;background:rgba(15,118,110,.08);border-color:rgba(15,118,110,.32)}.quick-adb-layer strong{font-size:15px;line-height:1.25;color:#164d48}.quick-adb-layer span{font-size:12px;line-height:1.35;color:var(--muted)}.quick-adb-layer.active{background:rgba(217,119,6,.13);border-color:rgba(217,119,6,.36)}.quick-adb-layer:after{content:"v";position:absolute;right:12px;bottom:8px;color:rgba(15,118,110,.45);font-weight:900}.quick-adb-target-panel{padding:0;overflow:hidden}.quick-adb-target-panel>summary{cursor:pointer;display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:10px;align-items:center;padding:18px 22px;list-style:none}.quick-adb-target-panel>summary::-webkit-details-marker{display:none}.quick-adb-target-panel>summary:before{content:"-";display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:999px;background:rgba(15,118,110,.12);color:var(--accent);font-weight:900}.quick-adb-target-panel:not([open])>summary:before{content:"+"}.quick-adb-target-panel>summary strong{font-size:22px;line-height:1.2;color:var(--ink)}.quick-adb-target-panel>summary span{color:var(--muted);font-size:13px;line-height:1.35}.quick-adb-target-panel>summary b{color:var(--accent);font-size:12px;white-space:nowrap}.quick-adb-target-body{border-top:1px solid rgba(216,208,195,.76);padding:18px 22px 22px}.quick-adb-target{display:grid;grid-template-columns:minmax(260px,1fr) minmax(220px,.7fr);gap:12px}.quick-adb-target label{display:grid;gap:6px;color:var(--muted);font-size:12px;font-weight:800}.quick-adb-target select{min-height:132px}.quick-adb-target textarea{min-height:132px}.quick-adb-target .meta{grid-column:1/-1}.quick-adb-groups{display:grid;gap:18px}.quick-adb-group h3{margin:0 0 10px;font-size:17px;color:#164d48}.quick-adb-command-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}.quick-adb-command-card{display:grid;gap:10px;align-content:start}.quick-adb-command-card p{margin:0;color:var(--muted);font-size:13px;line-height:1.5}.quick-adb-command-head{position:relative;display:flex;justify-content:space-between;gap:10px;align-items:flex-start}.quick-adb-command-head h4{margin:0;font-size:16px;line-height:1.3}.quick-adb-command-actions{display:flex;gap:6px;align-items:center;flex:0 0 auto}.quick-adb-package-help{position:relative}.quick-adb-package-help>summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:999px;border:1px solid rgba(15,118,110,.28);background:rgba(15,118,110,.08);color:var(--accent);font-size:13px;font-weight:900;line-height:1}.quick-adb-package-help>summary::-webkit-details-marker{display:none}.quick-adb-package-help[open]>summary{background:rgba(15,118,110,.16);border-color:rgba(15,118,110,.38)}.quick-adb-package-help-body{position:absolute;right:0;top:30px;z-index:5;width:min(260px,72vw);border:1px solid rgba(15,118,110,.22);border-radius:12px;background:var(--paper);box-shadow:0 14px 30px rgba(31,42,46,.12);color:var(--muted);font-size:12px;font-weight:700;line-height:1.45;padding:10px 12px}.quick-adb-form{display:grid;gap:8px}.quick-adb-form .form-grid{grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}.quick-adb-result-grid{grid-template-columns:1fr}.quick-adb-execution-list{display:grid;gap:8px}.quick-adb-execution-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 10px;align-items:center;border:1px solid rgba(216,208,195,.78);border-radius:12px;background:rgba(255,253,248,.66);padding:10px 12px}.quick-adb-execution-row strong{min-width:0;overflow-wrap:anywhere}.quick-adb-execution-row .pill{justify-self:end}.quick-adb-execution-row .meta{grid-column:1/-1;min-width:0;overflow-wrap:anywhere}
.quick-adb-package-panel{grid-column:1/-1;display:grid;gap:10px;border:1px solid rgba(15,118,110,.16);border-radius:16px;background:rgba(15,118,110,.045);padding:12px}.quick-adb-package-head{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;flex-wrap:wrap}.quick-adb-package-head strong{color:#164d48}.quick-adb-package-head span{color:var(--muted);font-size:13px;line-height:1.4}.quick-adb-package-controls{display:grid;grid-template-columns:minmax(130px,.45fr) minmax(220px,1fr) auto;gap:10px;align-items:end}.quick-adb-package-controls label{min-width:0}.quick-adb-package-controls button{min-height:42px;padding:9px 14px}.quick-adb-package-panel select{min-height:auto}.quick-adb-package-panel select[multiple]{min-height:170px}.quick-adb-package-panel textarea{min-height:70px}.quick-adb-selected-items{grid-column:1/-1;display:grid;gap:8px;border:1px solid rgba(15,118,110,.28);border-radius:14px;background:rgba(255,253,248,.78);padding:10px 12px}.quick-adb-selected-title{display:flex;justify-content:space-between;gap:10px;align-items:center}.quick-adb-selected-title strong{color:#164d48}.quick-adb-selected-title span{display:inline-flex;align-items:center;border-radius:999px;background:rgba(15,118,110,.12);color:var(--accent);font-size:12px;font-weight:900;padding:3px 8px}.quick-adb-selected-chip-list{display:flex;gap:7px;flex-wrap:wrap}.quick-adb-package-chip,.quick-adb-device-chip{display:inline-flex;max-width:100%;border:1px solid rgba(15,118,110,.24);border-radius:999px;background:rgba(15,118,110,.1);color:#164d48;font-family:var(--mono);font-size:12px;font-weight:800;line-height:1.25;padding:5px 9px;overflow-wrap:anywhere}.quick-adb-device-chip{border-color:rgba(217,119,6,.3);background:rgba(217,119,6,.1);color:#92400e}.quick-adb-selected-empty{color:var(--muted);font-size:13px;line-height:1.45}
.quick-adb-layer-panel{padding:10px 12px}.quick-adb-layer-panel>summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:12px;align-items:center;margin:0 0 10px}.quick-adb-layer-panel>summary::-webkit-details-marker{display:none}.quick-adb-layer-panel>summary strong{font-size:16px;color:#164d48}.quick-adb-layer-panel>summary span{color:var(--muted);font-size:12px}.quick-adb-layer-panel .quick-adb-flow{grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:8px}.quick-adb-layer-panel .quick-adb-layer{min-height:58px;padding:9px 10px;border-radius:12px}.quick-adb-layer-panel .quick-adb-layer strong{font-size:13px}.quick-adb-layer-panel .quick-adb-layer span{font-size:11px}.quick-adb-target-panel>summary{padding:10px 14px}.quick-adb-target-panel>summary strong{font-size:17px}.quick-adb-target-body{padding:10px 14px 14px}.quick-adb-target{grid-template-columns:minmax(240px,.8fr) minmax(220px,.6fr) minmax(320px,1fr);gap:8px;align-items:start}.quick-adb-target select{min-height:72px}.quick-adb-target textarea{min-height:72px}.quick-adb-target>.meta{grid-column:1/3;font-size:12px}.quick-adb-target>.quick-adb-selected-items{gap:4px;padding:7px 9px}.quick-adb-target>#quick-adb-selected-devices{grid-column:1/3}.quick-adb-target>#quick-adb-selected-packages{grid-column:3;grid-row:1}.quick-adb-target .quick-adb-package-chip,.quick-adb-target .quick-adb-device-chip{font-size:11px;padding:4px 7px}.quick-adb-package-panel{grid-column:3;grid-row:2/span 4;display:block;border:1px solid rgba(15,118,110,.16);border-radius:14px;background:rgba(15,118,110,.045);padding:0;overflow:hidden}.quick-adb-package-panel>summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:10px;align-items:center;min-height:38px;padding:8px 10px;color:#164d48;font-weight:900}.quick-adb-package-panel>summary::-webkit-details-marker{display:none}.quick-adb-package-panel>summary span{color:var(--muted);font-size:12px;font-weight:800}.quick-adb-package-body{display:grid;gap:8px;padding:10px;border-top:1px solid rgba(15,118,110,.14)}.quick-adb-package-head span{display:none}.quick-adb-package-controls{grid-template-columns:110px minmax(0,1fr) auto;gap:8px}.quick-adb-package-controls button{min-height:34px;padding:7px 11px}.quick-adb-package-controls select,.quick-adb-package-controls input{height:34px;padding:6px 8px}.quick-adb-package-panel select[multiple]{min-height:104px}.quick-adb-package-panel textarea{min-height:52px}.quick-adb-command-panel .admin-table{min-width:0;table-layout:fixed}.quick-adb-command-panel .admin-table th[data-admin-col='select'],.quick-adb-command-panel .admin-table td[data-admin-col='select']{width:34px}.quick-adb-command-panel .admin-table th[data-admin-col='command'],.quick-adb-command-panel .admin-table td[data-admin-col='command']{width:160px}.quick-adb-command-panel .admin-table th[data-admin-col='layer'],.quick-adb-command-panel .admin-table td[data-admin-col='layer']{width:92px}.quick-adb-command-panel .admin-table th[data-admin-col='group'],.quick-adb-command-panel .admin-table td[data-admin-col='group']{width:150px}.quick-adb-command-panel .admin-table th[data-admin-col='adb_command'],.quick-adb-command-panel .admin-table td[data-admin-col='adb_command']{width:320px}.quick-adb-command-panel .admin-table th[data-admin-col='params'],.quick-adb-command-panel .admin-table td[data-admin-col='params']{width:72px}.quick-adb-command-panel .admin-table th[data-admin-col='risk'],.quick-adb-command-panel .admin-table td[data-admin-col='risk']{width:72px}.quick-adb-command-panel .admin-table th[data-admin-col='timeout'],.quick-adb-command-panel .admin-table td[data-admin-col='timeout']{width:56px}.quick-adb-command-panel .admin-table th[data-admin-col='actions'],.quick-adb-command-panel .admin-table td[data-admin-col='actions']{width:150px}.quick-adb-command-text{display:-webkit-box;max-height:72px;overflow:hidden;white-space:normal;overflow-wrap:anywhere;word-break:break-word;-webkit-line-clamp:4;-webkit-box-orient:vertical}.quick-adb-table-actions{align-items:center}.quick-adb-command-actions{display:flex;gap:7px;align-items:end;flex-wrap:wrap}.quick-adb-command-actions label{display:grid;gap:2px;width:74px;color:var(--muted);font-size:11px;font-weight:900}.quick-adb-command-actions input{height:32px;border-radius:10px;padding:5px 7px;font-size:12px}.quick-adb-command-actions button{min-height:32px;padding:6px 11px;font-size:12px}.quick-adb-table-form{margin:0}.quick-adb-command-detail-form{display:grid;gap:10px}
.task-modal{position:fixed;inset:0;display:none;align-items:center;justify-content:center;z-index:90;padding:20px}.task-modal.is-open{display:flex}.task-modal-backdrop{position:absolute;inset:0;background:rgba(31,42,46,.36);backdrop-filter:blur(3px)}.task-modal-dialog{position:relative;width:min(1080px,94vw);max-height:88vh;overflow:auto;background:var(--paper);border-radius:26px;border:1px solid var(--line);box-shadow:0 30px 80px rgba(31,42,46,.25);padding:0}.task-modal-header{position:sticky;top:0;z-index:2;display:flex;justify-content:space-between;align-items:center;gap:12px;padding:18px 22px;background:rgba(255,253,248,.96);border-bottom:1px solid rgba(216,208,195,.78);backdrop-filter:blur(10px)}.task-modal-header h3{margin:0;font-size:20px}.task-modal-close{width:34px;height:34px;padding:0;background:rgba(31,42,46,.08);color:var(--ink);line-height:1}.task-modal-body{padding:20px 22px 22px}.task-modal-body>.card{box-shadow:none;background:transparent;border:0;border-radius:0;padding:0}.task-modal-body>.card>h3{display:none}.task-modal-body form{min-width:0}.task-modal-body label{min-width:0}.task-modal-body input,.task-modal-body select,.task-modal-body textarea{min-width:0}.task-modal-body .notice{font-size:13px}.task-modal-body .form-actions{position:sticky;bottom:0;margin:16px -22px -22px;padding:14px 22px;background:rgba(255,253,248,.96);border-top:1px solid rgba(216,208,195,.78);backdrop-filter:blur(10px)}
.task-modal-dialog{display:grid;grid-template-rows:auto minmax(0,1fr);width:min(1180px,94vw);height:min(88vh,920px);overflow:hidden}.task-modal-body{overflow:auto}.task-modal-body .task-form-section{border-radius:16px}.task-modal-body .form-grid-three{grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}.task-modal-body .long-run-task-create-form{gap:14px}.task-modal-body .form-actions{z-index:3}
body.embedded-preview .task-modal{position:static;inset:auto;padding:0;z-index:auto}body.embedded-preview .task-modal.is-open{display:block}body.embedded-preview .task-modal-backdrop,body.embedded-preview .task-modal-header{display:none}body.embedded-preview .task-modal-dialog{display:block;width:100%;height:auto;max-height:none;overflow:visible;background:transparent;border:0;border-radius:0;box-shadow:none}body.embedded-preview .task-modal-body{padding:0;overflow:visible}body.embedded-preview .task-modal-body .form-actions{margin:14px -10px -10px;padding:12px 10px}
@media(max-width:860px){.app-frame{--sidebar-width:0px}.sidebar{position:relative;width:auto;inset:auto;padding:10px}.shell{margin-left:0;padding:10px}body.sidebar-collapsed .sidebar{padding:10px}body.sidebar-collapsed .sidebar-card{padding:10px}body.sidebar-collapsed .sidebar-title-row{display:flex;justify-items:initial}body.sidebar-collapsed .sidebar-title-text{display:inline}body.sidebar-collapsed .sidebar-title-mark{display:none}body.sidebar-collapsed .sidebar-nav a{justify-content:flex-start;width:auto;margin:0;padding:0 12px;font-size:inherit}body.sidebar-collapsed .sidebar-nav a::before{content:none}.form-grid-three,.task-create-layout,.unattended-device-grid,.long-run-monitoring-grid,.task-list-split,.task-run-row,.task-run-create-form,.performance-bar-row,.performance-mini-bar,.device-action-bar,.device-connect-field,.device-filter-row,.current-actor-compact,.golden-case-row,.admission-case-row,.quick-adb-target,.quick-adb-package-controls{grid-template-columns:1fr}.quick-adb-target>.meta,.quick-adb-target>#quick-adb-selected-devices,.quick-adb-package-panel{grid-column:1}.quick-adb-package-panel{grid-row:auto}.task-run-board-head,.task-run-modal-section-head{display:grid}.task-row-actions{justify-content:flex-start}.task-run-metrics{grid-template-columns:repeat(3,minmax(0,1fr))}.golden-case-row .action-link,.admission-case-actions{justify-self:start}.current-actor-switch{align-items:stretch;flex-wrap:wrap}.current-actor-switch label{min-width:0;flex:1}.inline-action-form{align-items:stretch}.task-modal{padding:10px}.task-modal-dialog{width:96vw;max-height:90vh}.task-modal-body{padding:16px}.task-modal-body .form-actions{margin:14px -16px -16px;padding:12px 16px}.file-preview-modal{padding:10px}.file-preview-dialog{width:96vw;height:90vh}.file-preview-header{padding:12px 14px}.heading-hint{display:block;margin:4px 0 0}.performance-task-panel>summary{display:grid}.performance-task-panel>summary b{white-space:normal}.performance-bar-value,.performance-mini-bar b{text-align:left}}
"""


_LAYOUT_CSS += r"""
.quick-adb-command-panel .admin-table{width:100%;min-width:0;table-layout:fixed}.quick-adb-command-panel .admin-table th,.quick-adb-command-panel .admin-table td{overflow:hidden}.quick-adb-command-panel .admin-table th[data-admin-col='command'],.quick-adb-command-panel .admin-table td[data-admin-col='command']{width:140px}.quick-adb-command-panel .admin-table th[data-admin-col='layer'],.quick-adb-command-panel .admin-table td[data-admin-col='layer']{width:86px}.quick-adb-command-panel .admin-table th[data-admin-col='group'],.quick-adb-command-panel .admin-table td[data-admin-col='group']{width:128px}.quick-adb-command-panel .admin-table th[data-admin-col='adb_command'],.quick-adb-command-panel .admin-table td[data-admin-col='adb_command']{width:280px}.quick-adb-command-panel .admin-table th[data-admin-col='actions'],.quick-adb-command-panel .admin-table td[data-admin-col='actions']{width:112px}.quick-adb-command-panel .admin-table td[data-admin-col='command'] strong,.quick-adb-command-panel .admin-table td[data-admin-col='command'] .mono,.quick-adb-command-panel .admin-table td[data-admin-col='group']{display:block;min-width:0;overflow-wrap:anywhere;word-break:break-word}.quick-adb-command-text{max-height:76px;line-height:1.35;-webkit-line-clamp:4}.quick-adb-table-actions{display:flex;gap:6px;align-items:center;justify-content:flex-start;overflow:hidden}.quick-adb-table-form{display:inline-flex!important;min-width:0}.quick-adb-table-form .quick-adb-command-actions{display:flex;gap:0;flex-wrap:nowrap;min-width:0}.quick-adb-table-form .quick-adb-command-actions button{min-height:30px;padding:5px 10px;white-space:nowrap}
"""

_LAYOUT_CSS += r"""
label:has(input[required]:not([type="hidden"])),label:has(select[required]),label:has(textarea[required]),label[data-required-conditional],.device-checkbox-field[data-required-group='1']>.meta:first-child{position:relative;padding-right:46px}
label:has(input[required]:not([type="hidden"]))::after,label:has(select[required])::after,label:has(textarea[required])::after,.device-checkbox-field[data-required-group='1']>.meta:first-child::after{content:"必填";position:absolute;top:0;right:0;border-radius:999px;background:rgba(180,35,24,.1);color:var(--danger);font-size:11px;font-weight:900;line-height:1;padding:4px 7px}
label[data-required-conditional]::after{content:attr(data-required-label);position:absolute;top:0;right:0;border-radius:999px;background:rgba(217,119,6,.12);color:#92400e;font-size:11px;font-weight:900;line-height:1;padding:4px 7px}
.device-checkbox-field.is-invalid{border:1px solid rgba(180,35,24,.34);border-radius:14px;background:rgba(180,35,24,.045);padding:10px}
"""

_LAYOUT_CSS += r"""
/* Compact operations-console density. */
:root{--bg:#edf1ef;--paper:#fff;--line:#d7dfdc;--shadow:0 4px 14px rgba(29,38,42,.055);--radius:8px}
html{font-size:100%}
body{font-size:13px;line-height:1.35;letter-spacing:0;background:var(--bg)}
.app-frame{--sidebar-width:132px}
.sidebar{padding:6px;background:rgba(247,249,248,.96)}
.sidebar-card{padding:6px;border-radius:8px;background:#fff}
.sidebar-title-row{gap:5px;margin-bottom:6px}
.sidebar-title{font-size:14px;line-height:1.08}
.sidebar-toggle{width:28px;height:28px;min-width:28px;border-radius:7px}
.sidebar-toggle-icon{font-size:18px}
.sidebar-nav{gap:3px}
.sidebar-nav a{min-height:30px;padding:0 7px;border-radius:7px;font-size:13px}
body.sidebar-collapsed .sidebar{padding:6px}
body.sidebar-collapsed .sidebar-card{padding:6px}
body.sidebar-collapsed .sidebar-title-row{gap:5px}
body.sidebar-collapsed .sidebar-nav a{width:36px;min-height:30px}
.shell{padding:8px}
.grid{gap:7px;margin-bottom:8px}
.home-summary-grid,.runner-home-grid{gap:6px}
.metric,.panel,.card{border-radius:8px;box-shadow:var(--shadow)}
.metric:not(.metric-danger):not(.metric-warning):not(.metric-ok),.panel,.card{background:rgba(255,255,255,.96)}
.metric{padding:8px 10px}
.home-summary-grid .metric,.runner-home-grid .metric{padding:7px 9px}
.metric .label,.meta{font-size:11.5px}
.metric .value{font-size:20px;line-height:1.05}
.metric .value.metric-text{font-size:13.5px;line-height:1.2}
.metric .value.metric-compact{font-size:12.5px}
.home-summary-grid .metric .value.metric-text,.runner-home-grid .metric .value.metric-text{font-size:13px}
.home-summary-grid .metric .value.metric-compact,.runner-home-grid .metric .value.metric-compact{font-size:12px;letter-spacing:0}
.panel{margin-top:8px;padding:10px}
.panel h2{margin:0 0 7px;font-size:15px;line-height:1.2}
.panel p,.panel li{line-height:1.42}
.panel p{margin:5px 0}
.cards{grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}
.card{padding:10px;overflow-wrap:anywhere}
.card h3{margin:0 0 5px;font-size:14px;line-height:1.25}
.stack{grid-template-columns:minmax(0,1fr);gap:7px}
.mono{font-size:11.5px}
pre.mono{margin:6px 0;line-height:1.4}
.notice{padding:8px 10px;border-radius:8px;font-size:12.5px;line-height:1.4}
table{font-size:12px}
th,td{padding:6px 8px;line-height:1.3}
th{font-size:11.5px}
input,select,textarea{min-height:32px;border-radius:6px;padding:6px 8px;font-size:13px;line-height:1.25;letter-spacing:0}
textarea{min-height:64px}
input[type='checkbox'],input[type='radio']{width:auto;min-height:0;padding:0}
button,.button{display:inline-flex;align-items:center;justify-content:center;gap:5px;min-height:30px;border-radius:7px;padding:6px 10px;font-size:12px;line-height:1.2;letter-spacing:0}
.form-grid{grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px}
.form-actions{gap:6px;margin-top:8px}
.pill{gap:4px;padding:3px 6px;font-size:10.5px}
.compact-details summary{font-size:12.5px}
.current-actor-compact{gap:8px;padding:7px 9px}
.current-actor-main{gap:8px}
.current-actor-main strong{font-size:14px}
.current-actor-details{min-width:150px}
.current-actor-details summary{font-size:12px}
.current-actor-switch{gap:6px}
.current-actor-switch label{min-width:150px}
.current-actor-switch select{height:32px;padding:5px 8px}
.current-actor-switch button{min-height:32px;padding:6px 10px}
.doctor-detail-pre{max-height:280px;border-radius:7px;padding:8px}
.workflow-nav-bar{margin:8px 0;padding:8px;border-radius:8px;background:#f7faf9;box-shadow:var(--shadow)}
.workflow-nav-title{margin-bottom:6px;font-size:11.5px;letter-spacing:0}
.workflow-nav-steps{gap:6px}
.workflow-step{min-height:52px;padding:7px 9px;border-radius:7px;background:#fff;box-shadow:none}
.workflow-step:hover{background:#f2f8f6;transform:none}
.workflow-step strong{font-size:13.5px}
.workflow-step span{margin-top:2px;font-size:11px;line-height:1.25}
.workflow-step.active{background:#eef7f4;box-shadow:none}
.workflow-step.active:before{right:7px;top:6px;padding:2px 5px;font-size:9.5px}
.page-return-strip{gap:8px;margin-bottom:8px;padding:6px 8px;border-radius:8px;box-shadow:none}
.page-return-meta{font-size:12px}
.page-return-actions{gap:5px}
.admin-summary-strip{gap:6px;margin-bottom:8px}
.admin-summary-item{gap:1px;padding:6px 8px;border-radius:7px;background:#fff}
.admin-summary-item small{font-size:10.5px}
.admin-summary-item strong{font-size:14px;line-height:1.1}
.admin-filter-bar{gap:7px;margin-bottom:7px;padding:7px;border-radius:8px;background:rgba(255,255,255,.9)}
.admin-filter-fields{gap:6px}
.admin-filter-field{gap:2px;font-size:11px}
.admin-filter-fields input,.admin-filter-fields select{height:32px;border-radius:6px;padding:5px 7px;font-size:12px}
.admin-toolbar-actions,.admin-filter-actions{gap:5px}
.admin-filter-actions button,.admin-filter-actions .button,.admin-toolbar button,.admin-toolbar .button{min-height:30px;padding:5px 9px;font-size:11.5px}
.admin-toolbar{gap:8px;margin-bottom:6px;padding:6px 8px;border-radius:7px;background:rgba(255,255,255,.9)}
.admin-toolbar-heading{gap:1px}
.admin-toolbar-heading strong{font-size:13.5px}
.admin-toolbar-heading span{font-size:11px}
.admin-column-settings{margin:0 0 6px;padding:7px;border-radius:7px}
.admin-column-settings-head{gap:6px;margin-bottom:6px}
.admin-column-settings-head span{font-size:11px}
.admin-column-settings-grid{gap:5px}
.admin-column-settings-grid label{gap:4px;padding:3px 6px;font-size:10.5px}
.admin-table-wrap{border-radius:7px}
.admin-table th{padding:6px 7px;font-size:11px}
.admin-table td{padding:6px 7px;font-size:11.5px;line-height:1.28}
.admin-table .mono{font-size:10.5px}
.admin-table-actions{gap:5px}
.admin-table-actions button,.admin-table-actions .button,.admin-table-actions a{font-size:10.5px}
.admin-empty-cell{padding:14px}
.admin-status{padding:3px 6px;font-size:10.5px}
.admin-pagination{gap:8px;margin-top:7px;font-size:11.5px}
.admin-page-links{gap:4px}
.admin-page-link{min-height:26px;padding:4px 8px}
.admin-subtable-grid{gap:8px;margin-top:8px}
.admin-drawer-header{gap:8px;padding:9px 12px}
.admin-drawer-header h3{font-size:15px}
.admin-drawer-close{width:28px;height:28px;min-height:28px;padding:0}
.admin-drawer-body{padding:10px 12px}
.admin-drawer-footer{padding:8px 12px}
.admin-detail-grid{grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:6px}
.admin-detail-item{padding:6px;border-radius:7px}
.admin-detail-item small{font-size:10px}
.task-operation-hub{gap:8px}
.task-operation-buttons{gap:6px}
.task-operation-button{min-height:32px;padding:6px 10px;border-radius:7px;box-shadow:none}
.task-operation-button strong{font-size:12px}
.task-operation-note,.heading-hint{font-size:11.5px;line-height:1.4}
.device-filter-row{gap:6px}
.device-filter-row label{gap:2px;font-size:11px}
.device-filter-row input,.device-filter-row button,.device-filter-api-link{height:32px;min-height:32px}
.device-filter-row button{padding:5px 10px}
.device-action-bar{gap:6px}
.inline-action-form{gap:6px}
.device-connect-field{gap:6px}
.device-connect-field span{font-size:11.5px}
.device-action-bar input,.device-action-bar button{height:32px;min-height:32px}
.device-action-bar button{padding:5px 10px}
.wireless-pair-panel{margin-top:6px;padding:7px 8px;border-radius:8px}
.wireless-pair-form{gap:6px;margin-top:6px}
.device-pool-card{gap:8px}
.device-pool-section>summary,.device-edit-section>summary{min-height:24px;padding:3px 7px;font-size:11.5px}
.device-editor-list{gap:7px;margin-top:7px}
.device-editor-card{padding:8px;border-radius:8px}
.device-editor-head,.device-inline-form{gap:7px}
.device-detail-grid{gap:6px;padding:7px;border-radius:7px}
.form-grid-three{gap:8px}
.task-form-section{gap:8px;padding:10px;border-radius:8px}
.task-create-layout,.unattended-device-grid,.long-run-monitoring-grid{gap:8px}
.task-target-controls,.long-run-monitoring-controls{gap:7px}
.task-device-selector,.device-checkbox-field{gap:6px}
.task-device-card-list,.device-choice-grid{gap:6px;max-height:190px}
.task-device-card,.device-choice-card,.task-param-builder-check{gap:7px;padding:7px;border-radius:7px}
.metric-choice-card{min-height:54px}
.task-param-builder,.json-field-with-help{gap:7px}
.task-param-builder-section{gap:6px}
.task-param-builder-grid{gap:7px}
.task-apk-manager{padding:8px;border-radius:7px}
.task-params-grid textarea{min-height:76px}
.task-form-section-params .task-params-grid{gap:8px}
.task-param-builder{padding:8px;border-radius:8px}
.task-param-builder-drawer{border-radius:7px}
.task-param-builder-drawer+.task-param-builder-drawer{margin-top:6px}
.task-param-builder-drawer>summary{min-height:34px;padding:6px 8px}
.task-param-builder-drawer>summary strong{font-size:12.5px}
.task-param-builder-drawer>summary span{font-size:10.5px}
.task-param-builder-drawer>.task-param-builder-grid{padding:8px}
.task-param-builder-grid{grid-template-columns:repeat(auto-fit,minmax(210px,1fr))}
.task-param-builder-input,.task-param-builder-check{min-height:60px;padding:7px 8px;border-radius:7px}
.task-param-builder-input input{height:32px}
.task-param-builder-check small,.task-param-builder-input small{font-size:10.5px}
.task-list-split{gap:8px}
.task-list-panel{padding:10px;border-radius:8px}
.task-list-panel-head{gap:8px;margin-bottom:7px}
.task-list-panel-head h3{font-size:14px}
.task-list-panel-head span{font-size:11.5px;line-height:1.35}
.record-list-cards{gap:7px}
.record-list-card{padding:8px;border-radius:8px;box-shadow:none}
.record-list-card-head{gap:7px;margin-bottom:6px}
.record-list-card h4{font-size:13px}
.record-list-meta-grid{gap:6px;font-size:11.5px;line-height:1.35}
.record-list-meta-grid b{font-size:10.5px}
.record-run-id{margin:3px 0 6px}
.record-list-actions{gap:5px;margin-top:7px}
.task-run-board,.task-run-list{gap:7px}
.task-run-board-head{gap:8px}
.task-run-board-head h3{font-size:14px}
.task-run-board-head span{font-size:11.5px;line-height:1.35}
.task-run-row{grid-template-columns:minmax(220px,1fr) minmax(210px,.8fr) auto;gap:8px;padding:8px;border-radius:8px;box-shadow:none}
.task-run-main h3{font-size:13px}
.task-run-subline{gap:5px;margin-top:3px;font-size:11.5px}
.task-run-metrics{gap:5px}
.task-run-metric{padding:5px;border-radius:6px}
.task-run-metric small{font-size:9.5px}
.task-run-metric strong{font-size:11.5px}
.task-row-actions{gap:5px}
.task-run-primary-button{min-height:30px;padding:5px 9px}
.task-run-modal-stack,.task-run-entry-list{gap:8px}
.task-run-modal-section{gap:7px;padding:9px;border-radius:8px}
.task-run-modal-section-head span{font-size:11.5px}
.task-run-entry{gap:7px;padding:8px;border-radius:7px}
.task-run-entry-meta{gap:6px;font-size:11px}
.task-run-action-form{gap:5px;padding:6px;border-radius:7px}
.home-dashboard-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:8px;align-items:start}
.home-dashboard-column{display:grid;gap:8px;align-content:start;min-width:0}
.home-dashboard-column>.panel{min-width:0;margin-top:0}
.home-dashboard-wide{min-width:0}
.home-dashboard-wide>.panel{margin-top:8px}
.home-today-list{gap:6px;margin-bottom:8px}
.home-today-list h3{font-size:13px}
.home-today-row{gap:7px;padding:7px 8px;border-radius:7px}
.home-today-row strong{font-size:12px}
.home-today-row span,.home-today-row .mono{font-size:10.5px}
.home-today-pills{gap:4px}
.runner-summary-row{gap:6px}
.runner-summary-chip{gap:2px;padding:7px 8px;border-radius:7px}
.runner-summary-chip small{font-size:10.5px}
.runner-summary-chip strong{font-size:15px}
.admission-case-list{gap:6px}
.admission-case-row{grid-template-columns:minmax(0,.85fr) minmax(0,.55fr) minmax(0,1.25fr) max-content;gap:8px;align-items:start;padding:8px;border-radius:8px;box-shadow:none}
.admission-case-main h3{font-size:13px}
.admission-case-main p{margin-top:3px;font-size:11.5px;line-height:1.35}
.admission-case-pills{gap:4px}
.admission-case-meta{grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:5px;font-size:10.5px;line-height:1.3}
.admission-case-meta b{font-size:10px;margin-bottom:1px}
.admission-case-opinion,.admission-case-links,.admission-case-versions{font-size:11.5px}
.admission-case-actions{align-self:center;min-width:max-content}
.performance-compact-header{gap:8px}
.performance-compact-body{gap:8px}
.performance-risk-drawer,.performance-sample-drawer{padding:8px;border-radius:8px}
.performance-task-list{grid-template-columns:repeat(auto-fit,minmax(400px,1fr));gap:6px}
.performance-task-panel{border-radius:8px;box-shadow:none}
.performance-task-panel[open]{grid-column:1/-1}
.performance-task-panel>summary{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;min-height:46px;padding:7px 9px}
.performance-task-panel>summary strong{font-size:13px;line-height:1.25}
.performance-task-panel>summary em{margin-top:2px;font-size:10.5px;line-height:1.25}
.performance-task-panel>summary b{font-size:10.5px}
.performance-task-body{gap:8px;padding:9px}
.performance-chart-grid{gap:7px}
.performance-chart-card{padding:8px;border-radius:8px}
.performance-line-chart{height:88px;margin-top:6px}
.performance-bar-row{gap:7px;margin:6px 0}
.performance-bar-track{height:8px}
.performance-mini-bars{gap:5px;margin-top:5px}
.performance-mini-bar{gap:6px;font-size:10.5px}
.performance-mini-bar div{height:7px}
.performance-entry-grid{margin-top:8px}
.compact-pre{max-height:250px;padding:8px;border-radius:7px}
#performance-admin-table{min-width:1260px}
.quick-adb-layer-panel{padding:7px 8px}
.quick-adb-layer-panel>summary{gap:8px;margin-bottom:6px}
.quick-adb-layer-panel>summary strong{font-size:13.5px}
.quick-adb-layer-panel>summary span{font-size:10.5px}
.quick-adb-layer-panel .quick-adb-flow{gap:5px}
.quick-adb-layer-panel .quick-adb-layer{min-height:46px;padding:6px 8px;border-radius:7px}
.quick-adb-layer-panel .quick-adb-layer strong{font-size:12px}
.quick-adb-layer-panel .quick-adb-layer span{font-size:10px}
.quick-adb-target-panel>summary{gap:7px;padding:7px 9px}
.quick-adb-target-panel>summary:before{width:18px;height:18px}
.quick-adb-target-panel>summary strong{font-size:14px}
.quick-adb-target-panel>summary span,.quick-adb-target-panel>summary b{font-size:10.5px}
.quick-adb-target-body{padding:8px 9px}
.quick-adb-target{gap:6px}
.quick-adb-target label{gap:3px;font-size:10.5px}
.quick-adb-target select,.quick-adb-target textarea{min-height:58px}
.quick-adb-target>.meta{font-size:10.5px}
.quick-adb-target>.quick-adb-selected-items{padding:5px 7px}
.quick-adb-package-panel{border-radius:7px}
.quick-adb-package-panel>summary{min-height:32px;padding:6px 8px}
.quick-adb-package-body{gap:6px;padding:7px}
.quick-adb-package-controls{gap:6px}
.quick-adb-package-controls button{min-height:30px;padding:5px 8px}
.quick-adb-package-controls select,.quick-adb-package-controls input{height:30px;padding:5px 7px}
.quick-adb-selected-items{gap:5px;padding:6px 8px;border-radius:7px}
.quick-adb-selected-chip-list{gap:4px}
.quick-adb-package-chip,.quick-adb-device-chip{padding:3px 6px;font-size:10px}
.quick-adb-command-actions{gap:5px}
.quick-adb-command-actions input{height:28px;padding:4px 6px;font-size:10.5px}
.quick-adb-command-actions button{min-height:28px;padding:5px 8px;font-size:10.5px}
.task-modal{padding:10px}
.task-modal-dialog{border-radius:8px}
.task-modal-header{gap:8px;padding:9px 12px}
.task-modal-header h3{font-size:15px}
.task-modal-close{width:28px;height:28px;min-height:28px;padding:0}
.task-modal-body{padding:10px 12px 12px}
.task-modal-body .form-actions{margin:10px -12px -12px;padding:8px 12px}
.file-preview-modal{padding:10px}
.file-preview-dialog{border-radius:8px}
.file-preview-header{padding:9px 12px}
.file-preview-heading h3{font-size:15px}
.file-preview-close{width:28px;height:28px;min-height:28px;padding:0}
label:has(input[required]:not([type='hidden'])),label:has(select[required]),label:has(textarea[required]),label[data-required-conditional],.device-checkbox-field[data-required-group='1']>.meta:first-child{padding-right:39px}
label:has(input[required]:not([type='hidden']))::after,label:has(select[required])::after,label:has(textarea[required])::after,.device-checkbox-field[data-required-group='1']>.meta:first-child::after,label[data-required-conditional]::after{padding:3px 5px;font-size:9px}
.quick-adb-package-panel{grid-row:2;align-self:start}
.task-modal.task-modal-compact .task-modal-dialog{width:min(720px,94vw);height:auto;max-height:82vh}
.task-modal.task-modal-compact .task-modal-body{max-height:calc(82vh - 48px)}
.quick-adb-result-modal .task-modal-dialog{width:min(1360px,96vw);height:auto;max-height:90vh}
.quick-adb-result-modal .task-modal-body{display:grid;gap:8px;overflow:auto}
.quick-adb-result-modal .task-modal-body>.notice{padding:8px 10px;border-radius:7px;font-size:12px}
.quick-adb-result-shell{display:grid;gap:8px;min-width:0}
.quick-adb-result-summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:6px}
.quick-adb-result-metric{display:grid;gap:2px;min-width:0;padding:6px 8px;border:1px solid rgba(216,208,195,.82);border-radius:7px;background:rgba(255,253,248,.76)}
.quick-adb-result-metric small{color:var(--muted);font-size:9.5px;font-weight:900}
.quick-adb-result-metric strong{font-size:12.5px;line-height:1.2;overflow-wrap:anywhere}
.quick-adb-result-metric.is-ok{border-color:rgba(15,118,110,.28);background:rgba(15,118,110,.08)}
.quick-adb-result-metric.is-danger{border-color:rgba(180,35,24,.3);background:rgba(180,35,24,.08)}
.quick-adb-result-command{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px;align-items:start;padding:7px 9px;border:1px solid rgba(216,208,195,.82);border-radius:7px;background:rgba(31,42,46,.025)}
.quick-adb-result-command strong{font-size:11px;color:var(--muted)}
.quick-adb-result-command code{font-size:11.5px;line-height:1.4;white-space:pre-wrap;overflow-wrap:anywhere}
.quick-adb-result-section{display:grid;gap:6px;padding:8px;border:1px solid rgba(216,208,195,.82);border-radius:8px;background:rgba(255,253,248,.72)}
.quick-adb-result-section-head,.quick-adb-output-head{display:flex;justify-content:space-between;gap:8px;align-items:center}
.quick-adb-result-section-head h3,.quick-adb-output-head h3{margin:0;font-size:12.5px}
.quick-adb-result-section-head span,.quick-adb-output-head span{color:var(--muted);font-size:10.5px;font-weight:800}
.quick-adb-result-section .quick-adb-execution-list{grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:6px}
.quick-adb-result-section .quick-adb-execution-row{gap:3px 7px;padding:6px 8px;border-radius:7px}
.quick-adb-result-section .quick-adb-execution-row strong{font-size:11.5px}
.quick-adb-result-section .quick-adb-execution-row .meta{font-size:10px}
.quick-adb-output-grid{display:grid;grid-template-columns:1fr;gap:8px;min-width:0}
.quick-adb-output-grid.has-stderr{grid-template-columns:minmax(0,2fr) minmax(260px,1fr)}
.quick-adb-output-panel{min-width:0;overflow:hidden;border:1px solid rgba(216,208,195,.86);border-radius:8px;background:rgba(31,42,46,.025)}
.quick-adb-output-panel.is-danger{border-color:rgba(180,35,24,.28);background:rgba(180,35,24,.035)}
.quick-adb-output-head{padding:7px 9px;background:rgba(255,253,248,.78)}
.quick-adb-output-pre{margin:0;max-height:50vh;overflow:auto;padding:8px 10px;border-top:1px solid rgba(216,208,195,.72);background:rgba(255,253,248,.62);font-size:11.5px;line-height:1.4;white-space:pre;overflow-wrap:normal}
.quick-adb-result-technical{overflow:hidden;border:1px solid rgba(216,208,195,.78);border-radius:7px;background:rgba(255,253,248,.66)}
.quick-adb-result-technical>summary{cursor:pointer;display:flex;justify-content:space-between;gap:8px;align-items:center;padding:7px 9px;list-style:none}
.quick-adb-result-technical>summary::-webkit-details-marker{display:none}
.quick-adb-result-technical>summary strong{font-size:11.5px;color:#164d48}
.quick-adb-result-technical>summary span{color:var(--muted);font-size:10.5px}
.quick-adb-result-technical>summary:after{content:"+";color:var(--accent);font-weight:900}
.quick-adb-result-technical[open]>summary:after{content:"-"}
.quick-adb-result-technical>pre{margin:0;max-height:260px;border-top:1px solid rgba(216,208,195,.72);border-radius:0}
@media(min-width:1100px) and (max-width:1450px){
  .home-dashboard-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
  .home-dashboard-column:last-child{grid-column:1/-1;grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:1099px){
  .home-dashboard-grid{grid-template-columns:1fr}
}
@media(max-width:860px){
  .app-frame{--sidebar-width:0px}
  .sidebar,body.sidebar-collapsed .sidebar{position:sticky;top:0;width:auto;padding:4px;overflow:visible}
  .sidebar-card,body.sidebar-collapsed .sidebar-card{display:grid;grid-template-columns:auto minmax(0,1fr);gap:5px;align-items:center;padding:4px}
  .sidebar-title-row,body.sidebar-collapsed .sidebar-title-row{display:flex;align-items:center;gap:4px;margin:0}
  .sidebar-title-text,body.sidebar-collapsed .sidebar-title-text{display:none}
  .sidebar-title-mark,body.sidebar-collapsed .sidebar-title-mark{display:block;font-size:12px}
  .sidebar-nav{display:flex;gap:3px;overflow-x:auto;padding-bottom:1px}
  .sidebar-nav a,body.sidebar-collapsed .sidebar-nav a{flex:0 0 auto;justify-content:center;width:auto;min-height:28px;margin:0;padding:0 7px;font-size:11.5px}
  body.sidebar-collapsed .sidebar-nav a::before{content:none}
  .shell{margin-left:0;padding:6px}
  .home-dashboard-grid,.home-dashboard-column,.performance-task-list,.admission-case-row{grid-template-columns:1fr}
  .home-dashboard-column:last-child{grid-column:auto}
  .admission-case-actions{min-width:0}
  .quick-adb-result-command,.quick-adb-output-grid.has-stderr{grid-template-columns:1fr}
  .quick-adb-output-pre{max-height:46vh}
  .quick-adb-result-modal .task-modal-dialog,.task-modal.task-modal-compact .task-modal-dialog{width:96vw;max-height:90vh}
  .task-modal-body{padding:9px}
  .task-modal-body .form-actions{margin:9px -9px -9px;padding:8px 9px}
}
"""


__all__ = ["LayoutPageMixin"]


_LAYOUT_JS = r"""
(function(){
  if(window.self!==window.top)document.body.classList.add('embedded-preview');
	  const sidebarStateKey='asl.sidebar.collapsed.v1';
	  const sidebarCollapsed=()=>{try{return window.localStorage.getItem(sidebarStateKey)==='1'}catch(_err){return false}};
	  const applySidebarState=(collapsed)=>{document.body.classList.toggle('sidebar-collapsed',collapsed);const button=document.querySelector('[data-sidebar-toggle]');if(button){button.setAttribute('aria-expanded',collapsed?'false':'true');button.setAttribute('aria-label',collapsed?'展开左侧菜单':'收起左侧菜单');button.setAttribute('title',collapsed?'展开菜单':'收起菜单')}};
	  const toggleSidebar=()=>{const collapsed=!document.body.classList.contains('sidebar-collapsed');applySidebarState(collapsed);try{window.localStorage.setItem(sidebarStateKey,collapsed?'1':'0')}catch(_err){}};
	  const syncEmbeddedTaskModalState=()=>{if(window.self===window.top)return;document.body.classList.toggle('embedded-task-modal-open',!!document.querySelector('.task-modal.is-open'))};
	  const openTaskModal=(id)=>{let modal=document.getElementById(id);if(!modal&&id)modal=document.getElementById('task-modal-'+id);if(modal){modal.classList.add('is-open');modal.setAttribute('aria-hidden','false')}syncEmbeddedTaskModalState()};
	  const prepareTaskModal=(button,id)=>{if(id!=='delete-task-run')return;const taskId=button.getAttribute('data-task-archive-id')||'';if(!taskId)return;const modal=document.getElementById('task-modal-delete-task-run');const taskSelect=modal?modal.querySelector('select[name="task_id"]'):null;if(taskSelect)taskSelect.value=taskId};
	  const closeTaskModal=()=>{document.querySelectorAll('.task-modal.is-open').forEach((modal)=>modal.classList.remove('is-open'));syncEmbeddedTaskModalState()};
	  const openAdminDrawer=(id)=>{const drawer=document.getElementById(id);if(drawer){drawer.classList.add('is-open');drawer.setAttribute('aria-hidden','false')}};
	  const closeAdminDrawers=()=>document.querySelectorAll('.admin-drawer.is-open').forEach((drawer)=>{drawer.classList.remove('is-open');drawer.setAttribute('aria-hidden','true')});
	  const adminColumnKey=(tableId)=>'asl.adminTable.hiddenColumns.'+tableId;
	  const adminHiddenColumns=(tableId)=>{try{return new Set(JSON.parse(window.localStorage.getItem(adminColumnKey(tableId))||'[]'))}catch(_err){return new Set()}};
	  const applyAdminColumnVisibility=(tableId)=>{if(!tableId)return;const hidden=adminHiddenColumns(tableId);document.querySelectorAll('#'+CSS.escape(tableId)+' [data-admin-col]').forEach((node)=>{const col=node.getAttribute('data-admin-col')||'';node.classList.toggle('admin-hidden-col',hidden.has(col))});document.querySelectorAll('[data-admin-table-col-toggle="'+tableId+'"]').forEach((input)=>{const col=input.getAttribute('data-admin-col')||'';input.checked=!hidden.has(col)})};
	  const setAdminColumnVisibility=(tableId,col,visible)=>{const hidden=adminHiddenColumns(tableId);if(visible)hidden.delete(col);else hidden.add(col);try{window.localStorage.setItem(adminColumnKey(tableId),JSON.stringify(Array.from(hidden)))}catch(_err){}applyAdminColumnVisibility(tableId)};
	  const openFramePreview=(titleText,pathText,href)=>{const modal=document.getElementById('file-preview-modal');const frame=document.getElementById('file-preview-frame');const title=document.getElementById('file-preview-title');const path=document.getElementById('file-preview-path');if(!modal||!frame||!href)return;if(title)title.textContent=titleText||'页面预览';if(path)path.textContent=pathText||href;frame.setAttribute('name','file-preview-frame');frame.setAttribute('src',href);modal.classList.add('is-open');modal.setAttribute('aria-hidden','false')};
	  const openFilePreview=(link)=>{if(!link)return;const href=link.getAttribute('href')||'';if(!href)return;openFramePreview(link.getAttribute('data-file-preview-title')||link.textContent||'文件预览',link.getAttribute('data-file-preview-path')||href,href)};
	  const actionPreviewContainers='.admin-table-actions,.task-row-actions,.task-run-entry-actions,.record-list-actions';
	  const actionPreviewLinkSelector='[data-action-preview-link][href]';
	  const actionPreviewFormSelector='.admin-table-actions form,.task-row-actions form,.task-run-entry-actions form,.record-list-actions form';
	  const isInternalPreviewHref=(href)=>{try{const url=new URL(href,window.location.href);return url.origin===window.location.origin&&!href.startsWith('#')&&!href.startsWith('javascript:')&&!href.startsWith('mailto:')&&!href.startsWith('tel:')}catch(_err){return false}};
	  const actionPreviewLink=(target)=>{if(!target||!target.closest)return null;const link=target.closest(actionPreviewLinkSelector);if(!link||link.hasAttribute('download'))return null;const href=link.getAttribute('href')||'';if(!href||href==='#'||!isInternalPreviewHref(href))return null;return link};
	  const actionPreviewForm=(target)=>{if(!target||!target.closest)return null;const form=target.closest(actionPreviewFormSelector);if(!form)return null;const method=(form.getAttribute('method')||'get').toLowerCase();return method==='get'||method==='post'?form:null};
	  const openActionFormPreview=(form,submitter)=>{const action=form.getAttribute('action')||window.location.href;const label=(submitter&&submitter.textContent?submitter.textContent.trim():'')||'执行结果';openFramePreview(label,action,'about:blank');form.setAttribute('target','file-preview-frame')};
	  const closeFilePreview=()=>{const modal=document.getElementById('file-preview-modal');const frame=document.getElementById('file-preview-frame');if(!modal)return;modal.classList.remove('is-open');modal.setAttribute('aria-hidden','true');if(frame)frame.removeAttribute('src')};
	  document.querySelectorAll('[data-task-modal-target]').forEach((btn)=>btn.addEventListener('click',()=>{const id=btn.getAttribute('data-task-modal-target')||'';prepareTaskModal(btn,id);openTaskModal(id)}));
	  document.querySelectorAll('[data-task-auto-open]').forEach((node)=>openTaskModal(node.getAttribute('data-task-auto-open')||''));
	  document.addEventListener('click',(event)=>{if(!event.target||!event.target.closest)return;const sidebarButton=event.target.closest('[data-sidebar-toggle]');if(sidebarButton){event.preventDefault();toggleSidebar();return}const drawerButton=event.target.closest('[data-admin-drawer-target]');if(drawerButton){event.preventDefault();openAdminDrawer(drawerButton.getAttribute('data-admin-drawer-target')||'');return}const columnButton=event.target.closest('[data-admin-column-settings-target]');if(columnButton){event.preventDefault();const target=columnButton.getAttribute('data-admin-column-settings-target')||'';const panel=document.querySelector('[data-admin-column-settings-panel="'+target+'"]');if(panel)panel.hidden=!panel.hidden;return}const previewLink=event.target.closest('[data-file-preview-link]');if(previewLink){event.preventDefault();openFilePreview(previewLink);return}const previewActionLink=actionPreviewLink(event.target);if(previewActionLink){event.preventDefault();openFilePreview(previewActionLink);return}if(event.target.closest('[data-admin-drawer-close]'))closeAdminDrawers();if(event.target.closest('[data-file-preview-close]'))closeFilePreview();if(event.target.closest('[data-task-modal-close]'))closeTaskModal()});
	  document.addEventListener('keydown',(event)=>{if(event&&event.key==='Escape'){closeTaskModal();closeFilePreview();closeAdminDrawers()}});
  const scopeMatches=(scope,value)=>scope==='all'||scope.split(/\s+/).filter(Boolean).includes(value);
  const applyTemplateHelpFilter=()=>{document.querySelectorAll('form').forEach((form)=>{const select=form.querySelector('select[name="template_type"]');if(!select)return;form.querySelectorAll('[data-template-scope]').forEach((node)=>{const scope=node.getAttribute('data-template-scope')||'all';node.style.display=scopeMatches(scope,select.value)?'':'none'});form.querySelectorAll('[data-default-template-scope] input[name="metrics"]').forEach((input)=>{const card=input.closest('[data-default-template-scope]');const scope=card?card.getAttribute('data-default-template-scope')||'':'';input.checked=scopeMatches(scope,select.value)})})};
  const syncTaskParamsBuilder=(source)=>{const form=source&&source.closest?source.closest('form'):document;const payload={};form.querySelectorAll('[data-task-param-key]').forEach((input)=>{if(input.type==='checkbox'&&!input.checked)return;const key=input.getAttribute('data-task-param-key');if(key&&input.value!=='')payload[key]=input.type==='number'?Number(input.value):input.value});const target=form.querySelector('textarea[name="task_params"]');if(target&&Object.keys(payload).length)target.value=JSON.stringify(payload, null, 2)};
  const syncQuickAdbDevices=(form)=>{const select=document.getElementById('quick-adb-device-select');const custom=document.getElementById('quick-adb-custom-device-ids');const target=form&&form.querySelector?form.querySelector('[data-quick-adb-device-target]'):null;if(!target)return;const selected=select?Array.from(select.selectedOptions).map((option)=>option.value).filter(Boolean):[];const extra=custom&&custom.value?custom.value.split(/[,\s]+/).map((item)=>item.trim()).filter(Boolean):[];target.value=[...new Set(selected.concat(extra))].join(',')};
  const quickAdbSelectedDevices=()=>{const select=document.getElementById('quick-adb-device-select');const custom=document.getElementById('quick-adb-custom-device-ids');const selected=select?Array.from(select.selectedOptions).map((option)=>option.value).filter(Boolean):[];const extra=custom&&custom.value?custom.value.split(/[,\s]+/).map((item)=>item.trim()).filter(Boolean):[];return [...new Set(selected.concat(extra))]};
  const quickAdbEscapeHtml=(value)=>String(value).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;');
  const quickAdbPackageStorageKey='asl.quickAdb.selectedPackages.v1';
  const quickAdbStoredPackages=()=>{try{if(!window.localStorage)return[];const parsed=JSON.parse(window.localStorage.getItem(quickAdbPackageStorageKey)||'[]');return Array.isArray(parsed)?[...new Set(parsed.map((item)=>String(item||'').trim()).filter(Boolean))]:[]}catch(_err){return[]}};
  const persistQuickAdbPackages=(packages)=>{try{if(!window.localStorage)return;window.localStorage.setItem(quickAdbPackageStorageKey,JSON.stringify([...new Set((packages||[]).map((item)=>String(item||'').trim()).filter(Boolean))]))}catch(_err){}};
  const ensureQuickAdbPackageOptions=(packages)=>{const select=document.getElementById('quick-adb-package-select');if(!select)return;const selectedPackages=[...new Set((packages||[]).map((item)=>String(item||'').trim()).filter(Boolean))];if(!selectedPackages.length)return;if(Array.from(select.options).every((option)=>!option.value))select.innerHTML='';selectedPackages.slice().reverse().forEach((name)=>{let option=Array.from(select.options).find((item)=>item.value===name);if(!option){option=document.createElement('option');option.value=name;option.textContent=name+' [已选择]';select.insertBefore(option,select.firstChild)}option.selected=true})};
  const renderQuickAdbSelectedItems=(rootId,title,items,emptyText,chipClass)=>{const root=document.getElementById(rootId);if(!root)return;if(!items.length){root.innerHTML='<div class="quick-adb-selected-title"><strong>'+quickAdbEscapeHtml(title)+'</strong><span>0 个</span></div><div class="quick-adb-selected-empty">'+quickAdbEscapeHtml(emptyText)+'</div>';return}root.innerHTML='<div class="quick-adb-selected-title"><strong>'+quickAdbEscapeHtml(title)+'</strong><span>'+items.length+' 个</span></div><div class="quick-adb-selected-chip-list">'+items.map((item)=>'<span class="'+chipClass+'">'+quickAdbEscapeHtml(item)+'</span>').join('')+'</div>'};
  const renderQuickAdbSelectedDevices=()=>renderQuickAdbSelectedItems('quick-adb-selected-devices','当前已选设备',quickAdbSelectedDevices(),'尚未选择设备；勾选设备池设备或在临时设备里输入后会显示在这里。','quick-adb-device-chip');
  const quickAdbSelectedPackages=()=>{const select=document.getElementById('quick-adb-package-select');const manual=document.getElementById('quick-adb-manual-packages');const selected=select?Array.from(select.selectedOptions).map((option)=>option.value).filter(Boolean):[];const extra=manual&&manual.value?manual.value.split(/[,\s]+/).map((item)=>item.trim()).filter(Boolean):[];return [...new Set(selected.concat(extra))]};
  const renderQuickAdbSelectedPackages=()=>renderQuickAdbSelectedItems('quick-adb-selected-packages','当前已选包名',quickAdbSelectedPackages(),'尚未选择包名；勾选下拉包名或在下方手动输入后会显示在这里。','quick-adb-package-chip');
  const restoreQuickAdbPackages=()=>{const current=quickAdbSelectedPackages();if(current.length){persistQuickAdbPackages(current);return}const stored=quickAdbStoredPackages();ensureQuickAdbPackageOptions(stored)};
  const syncQuickAdbPackages=(form)=>{const select=document.getElementById('quick-adb-package-select');const manual=document.getElementById('quick-adb-manual-packages');const target=form&&form.querySelector?form.querySelector('[data-quick-adb-package-target]'):null;if(!target)return;const selected=select?Array.from(select.selectedOptions).map((option)=>option.value).filter(Boolean):[];const extra=manual&&manual.value?manual.value.split(/[,\s]+/).map((item)=>item.trim()).filter(Boolean):[];const packages=[...new Set(selected.concat(extra))];target.value=packages.join(',');persistQuickAdbPackages(packages)};
  const validateQuickAdbPackages=(form)=>{const target=form&&form.querySelector?form.querySelector('[data-quick-adb-package-target]'):null;if(!target)return true;syncQuickAdbPackages(form);if(target.value.trim())return true;setQuickAdbPackageStatus('Package 类命令需要先选择设备包名，或在“手动输入包名”里填写包名。');const panel=document.querySelector('.quick-adb-package-panel');if(panel&&panel.scrollIntoView)panel.scrollIntoView({behavior:'smooth',block:'center'});return false};
  const clearRequiredGroup=(group)=>{if(!group)return;group.classList.remove('is-invalid');group.querySelectorAll('input,select,textarea').forEach((input)=>input.setCustomValidity(''))};
  const validateRequiredGroups=(form)=>{if(!form||!form.querySelectorAll)return true;const groups=Array.from(form.querySelectorAll('[data-required-group="1"]'));for(const group of groups){const controls=Array.from(group.querySelectorAll('input[type="checkbox"],input[type="radio"]'));const valid=controls.some((input)=>input.checked&&String(input.value||'').trim());clearRequiredGroup(group);if(valid)continue;const message=group.getAttribute('data-required-message')||'请至少选择一项。';group.classList.add('is-invalid');if(group.scrollIntoView)group.scrollIntoView({behavior:'smooth',block:'center'});const first=controls[0];if(first){first.setCustomValidity(message);first.reportValidity();first.focus()}else{window.alert(message)}return false}return true};
  const isLocalWebhookHost=(host)=>{const h=String(host||'').trim().toLowerCase();return h==='localhost'||h==='.localhost'||h.endsWith('.localhost')||h==='127.0.0.1'||h.startsWith('127.')||h==='0.0.0.0'||h==='::1'||h==='[::1]'};
  const validateWebhookSecrets=(form)=>{if(!form||!form.querySelectorAll)return true;const urls=Array.from(form.querySelectorAll('[data-webhook-url]'));for(const urlInput of urls){urlInput.setCustomValidity('');const raw=String(urlInput.value||'').trim();if(!raw)continue;if(!/^[a-z][a-z0-9+.-]*:\/\//i.test(raw)){urlInput.setCustomValidity('Webhook URL 必须包含 http:// 或 https://。');urlInput.reportValidity();urlInput.focus();return false}let parsed=null;try{parsed=new URL(raw)}catch(_err){urlInput.setCustomValidity('Webhook URL 格式不正确。');urlInput.reportValidity();urlInput.focus();return false}const scheme=String(parsed.protocol||'').toLowerCase();if((scheme!=='http:'&&scheme!=='https:')||!parsed.hostname){urlInput.setCustomValidity('Webhook URL 必须使用 http 或 https，并包含 Host。');urlInput.reportValidity();urlInput.focus();return false}const secret=form.querySelector('[data-webhook-signing-secret]');if(secret)secret.setCustomValidity('');if(secret&&!isLocalWebhookHost(parsed.hostname)&&!String(secret.value||'').trim()){secret.setCustomValidity('外部 Webhook 需要填写 Signing Secret。');secret.reportValidity();secret.focus();return false}}return true};
  const setQuickAdbPackageStatus=(text)=>{const status=document.getElementById('quick-adb-package-status');if(status)status.textContent=text};
  const loadQuickAdbPackages=async()=>{const select=document.getElementById('quick-adb-package-select');if(!select)return;const preserved=new Set(quickAdbSelectedPackages().concat(quickAdbStoredPackages()));const devices=quickAdbSelectedDevices();const scope=document.getElementById('quick-adb-package-scope');const query=document.getElementById('quick-adb-package-query');const params=new URLSearchParams();if(devices[0])params.set('device_id',devices[0]);params.set('scope',scope&&scope.value?scope.value:'third_party');if(query&&query.value)params.set('q',query.value.trim());select.innerHTML='<option value="">正在加载包名...</option>';ensureQuickAdbPackageOptions(Array.from(preserved));renderQuickAdbSelectedPackages();setQuickAdbPackageStatus(devices[0]?'正在从 '+devices[0]+' 加载包名...':'未选择设备，将尝试使用 adb 默认设备加载包名...');try{const response=await fetch('/api/quick-adb/packages?'+params.toString(),{headers:{'Accept':'application/json'}});const payload=await response.json();const packages=Array.isArray(payload.packages)?payload.packages:[];const seen=new Set();const options=[];packages.forEach((item)=>{const name=String(item.package_name||'');if(!name)return;seen.add(name);const label=name+' ['+String(item.scope||'')+']';options.push('<option value="'+quickAdbEscapeHtml(name)+'"'+(preserved.has(name)?' selected':'')+'>'+quickAdbEscapeHtml(label)+'</option>')});preserved.forEach((name)=>{if(name&&!seen.has(name))options.unshift('<option value="'+quickAdbEscapeHtml(name)+'" selected>'+quickAdbEscapeHtml(name+' [已选择]')+'</option>')});if(!options.length){select.innerHTML='<option value="">没有匹配包名；可在下方手动输入。</option>';ensureQuickAdbPackageOptions(Array.from(preserved));renderQuickAdbSelectedPackages();persistQuickAdbPackages(quickAdbSelectedPackages());setQuickAdbPackageStatus((payload.errors&&payload.errors.length)?'加载失败或无权限，可手动输入包名。':'没有匹配包名，可手动输入包名。');return}select.innerHTML=options.join('');renderQuickAdbSelectedPackages();persistQuickAdbPackages(quickAdbSelectedPackages());setQuickAdbPackageStatus('已加载 '+packages.length+' 个包名；已选包名会在刷新后保留。')}catch(_err){const options=Array.from(preserved).filter(Boolean).map((name)=>'<option value="'+quickAdbEscapeHtml(name)+'" selected>'+quickAdbEscapeHtml(name+' [已选择]')+'</option>');select.innerHTML=options.length?options.join(''):'<option value="">加载失败；可在下方手动输入。</option>';renderQuickAdbSelectedPackages();persistQuickAdbPackages(quickAdbSelectedPackages());setQuickAdbPackageStatus('包名加载失败，已保留当前选择，可手动输入包名。')}};
  const managedApkStorageKey='asl.managedApks.v1';
  const setupApkManager=()=>managedApkStorageKey;
  let adminFilterSubmitTimer=0;
  const submitAdminFilter=(form)=>{if(!form||form.dataset.submitting==='1')return;form.dataset.submitting='1';if(form.requestSubmit)form.requestSubmit();else form.submit()};
  const scheduleAdminFilterSubmit=(form,delay=0)=>{if(!form)return;window.clearTimeout(adminFilterSubmitTimer);adminFilterSubmitTimer=window.setTimeout(()=>submitAdminFilter(form),delay)};
  document.addEventListener('submit',(event)=>{const form=event.target;if(!validateRequiredGroups(form)||!validateWebhookSecrets(form)){event.preventDefault();event.stopImmediatePropagation()}},true);
  document.addEventListener('change',(event)=>{const target=event.target;if(target&&target.closest){const group=target.closest('[data-required-group="1"]');if(group)clearRequiredGroup(group)}if(target&&target.matches&&target.matches('[data-webhook-url],[data-webhook-signing-secret]'))target.setCustomValidity('')},true);
  document.addEventListener('input',(event)=>{const target=event.target;if(target&&target.matches&&target.matches('[data-webhook-url],[data-webhook-signing-secret]'))target.setCustomValidity('')},true);
  applySidebarState(sidebarCollapsed());applyTemplateHelpFilter();setupApkManager();document.querySelectorAll('.admin-table[id]').forEach((table)=>applyAdminColumnVisibility(table.id));renderQuickAdbSelectedDevices();restoreQuickAdbPackages();renderQuickAdbSelectedPackages();document.addEventListener('change',(event)=>{if(event.target&&event.target.matches&&event.target.matches('[data-admin-table-col-toggle]'))setAdminColumnVisibility(event.target.getAttribute('data-admin-table-col-toggle')||'',event.target.getAttribute('data-admin-col')||'',event.target.checked);if(event.target&&event.target.matches&&event.target.matches('select[name="template_type"]'))applyTemplateHelpFilter();if(event.target&&event.target.matches&&event.target.matches('[data-task-param-key]'))syncTaskParamsBuilder(event.target);if(event.target&&event.target.matches&&event.target.matches('#quick-adb-device-select')){renderQuickAdbSelectedDevices();loadQuickAdbPackages()}if(event.target&&event.target.matches&&event.target.matches('#quick-adb-package-scope'))loadQuickAdbPackages();if(event.target&&event.target.matches&&event.target.matches('#quick-adb-package-select')){renderQuickAdbSelectedPackages();persistQuickAdbPackages(quickAdbSelectedPackages())}});document.addEventListener('input',(event)=>{if(event.target&&event.target.matches&&event.target.matches('#quick-adb-package-query'))window.clearTimeout(window.__quickAdbPackageTimer);if(event.target&&event.target.matches&&event.target.matches('#quick-adb-package-query'))window.__quickAdbPackageTimer=window.setTimeout(loadQuickAdbPackages,350);if(event.target&&event.target.matches&&event.target.matches('#quick-adb-custom-device-ids'))renderQuickAdbSelectedDevices();if(event.target&&event.target.matches&&event.target.matches('#quick-adb-manual-packages')){renderQuickAdbSelectedPackages();persistQuickAdbPackages(quickAdbSelectedPackages())}});document.addEventListener('click',(event)=>{if(event.target&&event.target.matches&&event.target.matches('#quick-adb-package-refresh'))loadQuickAdbPackages()});document.addEventListener('submit',(event)=>{if(event.target&&event.target.matches&&event.target.matches('.quick-adb-form')){syncQuickAdbDevices(event.target);if(!validateQuickAdbPackages(event.target)){event.preventDefault();return}syncQuickAdbPackages(event.target);event.target.removeAttribute('target');return}const previewForm=actionPreviewForm(event.target);if(previewForm){openActionFormPreview(previewForm,event.submitter);return}});
  document.addEventListener('change',(event)=>{const target=event.target;if(!target||!target.closest||!target.matches)return;const form=target.closest('.admin-filter-bar');if(!form)return;if(target.matches('select,input[type="checkbox"],input[type="radio"]'))scheduleAdminFilterSubmit(form,0)});
  document.addEventListener('input',(event)=>{const target=event.target;if(event.isComposing||!target||!target.closest||!target.matches)return;const form=target.closest('.admin-filter-bar');if(!form)return;const type=(target.getAttribute('type')||target.tagName||'').toLowerCase();if(['hidden','submit','button','reset','checkbox','radio'].includes(type))return;scheduleAdminFilterSubmit(form,280)});
})();
"""
